"""I-041 RSI(4) PowerZones (Connors, Buy the Fear, Sell the Greed), on daily bars sorted by date.

Above its 200-day SMA, buy on the close when RSI(4) closes under `entry`; while in the trade, buy a second,
equal unit on the close the first time RSI(4) closes under `add` on a later bar; sell all on the close when
RSI(4) closes above `exit_`. A trade still open on the last bar is left out unless asked for.
"""
import numpy as np
import polars as pl

HORIZONS = (1, 2, 3, 5, 10)


def wilder_rsi(close, n=4):
    """Wilder's RSI, seeded with the plain average of the first n changes; NaN before that."""
    c = np.asarray(close, dtype=float)
    change = np.diff(c)
    gain, loss = np.clip(change, 0, None), np.clip(-change, 0, None)
    out = np.full(len(c), np.nan)
    if len(change) < n:
        return out
    avg_gain, avg_loss = gain[:n].mean(), loss[:n].mean()
    for i in range(n, len(c)):
        if i > n:
            avg_gain = (avg_gain * (n - 1) + gain[i - 1]) / n
            avg_loss = (avg_loss * (n - 1) + loss[i - 1]) / n
        out[i] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    return out


def with_indicators(daily, sma=200, n=4):
    """Adds rsi and uptrend (close above its `sma`-day simple average; False until it exists)."""
    return daily.with_columns(rsi=pl.Series(wilder_rsi(daily["close"], n)),
                              uptrend=(pl.col("close") > pl.col("close").rolling_mean(sma)).fill_null(False))


def _trade(dates, close, start, end, added, buys, cost_side):
    units = [close[end] / b - 1 for b in buys]
    return {"entry": dates[start], "added": added, "exit": dates[end], "bars": end - start, "units": len(buys),
            "ret": float(np.mean(units)), "unit_sum": float(np.sum(units)), "net": float(np.mean(units)) - 2 * cost_side}


def trades(daily, entry=30, add=25, exit_=55, cost_side=0.0, still_open=False, n=4):
    """One row per closed trade: entry, second-unit (or null) and exit dates, bars held, units, return, net.

    ret = the average of the units' returns (per cash invested); unit_sum = their sum (per unit of size).
    still_open: also the trade open on the last bar, valued at its close, with no exit date. n: the RSI's length.
    """
    d = with_indicators(daily, n=n)
    dates, close, rsi, up = d["date"].to_list(), d["close"].to_numpy(), d["rsi"].to_numpy(), d["uptrend"].to_numpy()
    rows, buys, start = [], [], None
    for i in range(len(close)):
        if np.isnan(rsi[i]):
            continue
        if not buys:
            if up[i] and rsi[i] < entry:
                buys, start, added = [close[i]], i, None
        elif len(buys) == 1 and rsi[i] < add:
            buys.append(close[i])
            added = dates[i]
        elif rsi[i] > exit_:
            rows.append(_trade(dates, close, start, i, added, buys, cost_side))
            buys = []
    if buys and still_open:
        rows.append(_trade(dates, close, start, len(close) - 1, added, buys, cost_side) | {"exit": None})
    schema = {"entry": pl.Date, "added": pl.Date, "exit": pl.Date, "bars": pl.Int64, "units": pl.Int64,
              "ret": pl.Float64, "unit_sum": pl.Float64, "net": pl.Float64}
    return pl.DataFrame(rows, schema=schema)


def forward(daily, h):
    """Close h bars later / close - 1, with the day's uptrend flag."""
    d = with_indicators(daily)
    return d.select("date", "uptrend", ret=pl.col("close").shift(-h) / pl.col("close") - 1).drop_nulls("ret")


def welch_t(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def permutation_p(sample, pool, draws=10_000, seed=41):
    """Share of `draws` random sets of len(sample) days from `pool` whose mean is at least the sample's."""
    sample, pool = np.asarray(sample), np.asarray(pool)
    rng = np.random.default_rng(seed)
    means = np.array([rng.choice(pool, len(sample), replace=False).mean() for _ in range(draws)])
    return float(((means >= sample.mean()).sum() + 1) / (draws + 1))


def signal_stats(sig, pool, draws=10_000):
    """His table for one horizon: the signals' returns against every uptrend day's."""
    sig, pool = np.asarray(sig), np.asarray(pool)
    wins, losses = sig[sig > 0], sig[sig <= 0]
    avg_win = float(wins.mean()) if len(wins) else float("nan")
    avg_loss = float(losses.mean()) if len(losses) else float("nan")
    return {"n": len(sig), "win_rate": float((sig > 0).mean()), "avg_win": avg_win, "avg_loss": avg_loss,
            "win_loss": avg_win / abs(avg_loss) if len(losses) and avg_loss else float("nan"),
            "mean": float(sig.mean()), "std": float(sig.std(ddof=1)), "base_mean": float(np.mean(pool)),
            "welch_t": float(welch_t(sig, pool)), "perm_p": permutation_p(sig, pool, draws)}


def forward_table(daily, entries, lo, hi, draws=10_000):
    """{h: signal_stats} for signals dated in [lo, hi], against uptrend days in [lo, hi]."""
    out = {}
    for h in HORIZONS:
        f = forward(daily, h).filter(pl.col("date").is_between(lo, hi))
        sig = f.filter(pl.col("date").is_in(list(entries)))["ret"]
        pool = f.filter(pl.col("uptrend"))["ret"]
        if len(sig) >= 2:
            out[h] = signal_stats(sig, pool, draws)
    return out


TRADEABLE_EDGE, TRADEABLE_T, MIN_TRADES = 0.002, 2.39, 30      # PLAN.md; t from tools/bar.py 6 (the 6th idea)


def verdict(edge, tstat, n):
    """The verdict lines in PLAN.md."""
    if n < MIN_TRADES:
        return "too few trades"
    if edge >= TRADEABLE_EDGE and tstat >= TRADEABLE_T:
        return "Tradeable"
    return "Marginal" if edge > 0 else "Avoid"


def judge(daily, t, since):
    """Net trade returns against every uptrend day's return over the trades' median holding length, from `since`."""
    h = int(round(t["bars"].median()))
    base = forward(daily, h).filter(pl.col("uptrend") & (pl.col("date") >= since))["ret"]
    edge = float(t["net"].mean() - base.mean())
    tstat = float(welch_t(t["net"], base))
    return {"hold_bars": h, "baseline_mean": float(base.mean()), "trade_mean": float(t["net"].mean()),
            "edge": edge, "welch_t": tstat, "trades": t.height, "verdict": verdict(edge, tstat, t.height)}


BEST_TRADES, DROPPED = (3, 5, 10), 5


def concentration(daily, t, since):
    """Where the profit comes from (REVIEW_STANDARD step 17, reported, not judged): the share of the trades' summed
    log returns made by the best 3, 5 and 10 trades, and `judge` on the trades left once the best 5 are removed.
    Raises ValueError when the trades made no profit, since a share of a loss means nothing."""
    ranked = t.sort("net", descending=True)
    logs = np.log1p(ranked["net"].to_numpy())
    if logs.sum() <= 0:
        raise ValueError(f"no profit to share out: summed log return {logs.sum():+.4f} on {t.height} trades")
    return {"best_share": {str(k): float(logs[:k].sum() / logs.sum()) for k in BEST_TRADES},
            f"without_best_{DROPPED}": judge(daily, ranked.slice(DROPPED), since)}


def next_open(daily, trades_, cost_side):
    """The same trades filled at the next bar's open, on both sides: one net return per trade (units averaged).

    A trade whose exit is the last bar has no next open and is left out.
    """
    d = daily.sort("date")
    ix = {x: i for i, x in enumerate(d["date"].to_list())}
    o = d["open"].to_numpy()
    out = []
    for r in trades_.iter_rows(named=True):
        sell = ix[r["exit"]] + 1
        if sell >= len(o):
            continue
        buys = [o[ix[r["entry"]] + 1]] + ([o[ix[r["added"]] + 1]] if r["added"] else [])
        out.append({"entry": r["entry"], "net": float(np.mean([o[sell] / b - 1 for b in buys])) - 2 * cost_side})
    return pl.DataFrame(out, schema={"entry": pl.Date, "net": pl.Float64})


def worst_fills(daily, trades_, cost_side):
    """The maximum-slippage test: every unit bought at its signal bar's high, all sold at the exit bar's low.

    No trader gets these fills every time; if the edge survives them, slippage cannot remove it.
    """
    d = daily.sort("date")
    ix = {x: i for i, x in enumerate(d["date"].to_list())}
    hi, lo = d["high"].to_numpy(), d["low"].to_numpy()
    out = []
    for r in trades_.iter_rows(named=True):
        buys = [hi[ix[r["entry"]]]] + ([hi[ix[r["added"]]]] if r["added"] else [])
        out.append({"entry": r["entry"], "net": float(np.mean([lo[ix[r["exit"]]] / b - 1 for b in buys])) - 2 * cost_side})
    return pl.DataFrame(out, schema={"entry": pl.Date, "net": pl.Float64})
