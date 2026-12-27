"""What the I-041 page reports beside the verdict. None of it is judged.

    python checks.py          # prints everything, writes nothing (about a minute, on four processes)
    python checks.py --live   # also writes checks.json

- book: the books' rows on prices with and without dividends.
- spy: how close the verdict was (the close of 4 March 2020, the sell line), one unit against two, per dollar, the first unit
  alone, each trade against its own length, the smallest edge the test can see, the change since the book, the overnight gaps.
- markets: every market on SPY's lines, the big losses, the exit after ordinary entries, dips in calm and wild markets.
- cash: Sharpe ratios with cash at the T-bill rate, over the days the T-bill file covers.

Needs the prices run.py needs, and Kenneth French's daily factors file for `cash`.
"""
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from math import fsum
from pathlib import Path
from statistics import NormalDist

import numpy as np
import polars as pl

from rules import TRADEABLE_T, forward, judge, next_open, trades, welch_t, wilder_rsi, with_indicators, worst_fills
from run import COST, END, HERE, MARKETS, PERIODS, SPLIT, START, between, load

sys.path.insert(0, str(HERE.parents[1] / "tools"))
import perf  # noqa: E402
from bar import POWER_Z  # noqa: E402
from prices import need  # noqa: E402

FRENCH = HERE.parents[1] / "data" / "french" / "2026-10-27" / "F-F_Research_Data_Factors_daily_CSV.zip"
BOOK_ROWS = [("1993-2017, 30/25", 1993, 2017, 30, 25), ("1993-2017, 25/20", 1993, 2017, 25, 20),
             ("1993-2008, 25/20", 1993, 2008, 25, 20), ("2009-2017, 25/20", 2009, 2017, 25, 20)]
WORKERS = 4
SELL_LINES = (50, 52, 54, 55, 56, 57, 58, 60, 65)
CRASH_ENTRY, CRASH_EXIT = date(2020, 2, 24), date(2020, 3, 4)
US_INDEX = ("SPY", "MDY", "DIA", "QQQ", "IWM")
BIG_LOSS = -0.05


# ---- pieces, tested on made-up prices ----

def close_for_rsi(closes, level, n=4):
    """The last close at which RSI(n) would be exactly `level`, all earlier closes as they are."""
    before = list(closes[:-1])
    low, high = before[-1] * 0.5, before[-1] * 1.5
    for _ in range(100):
        mid = (low + high) / 2
        low, high = (mid, high) if wilder_rsi(before + [mid], n)[-1] < level else (low, mid)
    return high


def per_dollar(net, units, base):
    """The average return per dollar put in, and its t against the baseline sample. Two units are twice the money, so this is a
    ratio of two sums; its standard error is the usual one for a ratio (residuals from the ratio, over the mean size)."""
    net, units, base = np.asarray(net), np.asarray(units, dtype=float), np.asarray(base)
    mean = float((net * units).sum() / units.sum())
    se = np.sqrt(np.var(units * (net - mean), ddof=1) / len(net)) / units.mean()
    return {"mean": mean, "edge": float(mean - base.mean()), "t": float((mean - base.mean()) / np.sqrt(se ** 2 + base.var(ddof=1) / len(base)))}


def own_length(daily, t, since):
    """Each trade against the average uptrend hold of its own number of days, same years. One value a trade; t is of their mean."""
    usual = {h: forward(daily, h).filter(pl.col("uptrend") & (pl.col("date") >= since))["ret"].mean() for h in t["bars"].unique()}
    x = np.array([net - usual[h] for net, h in zip(t["net"], t["bars"])])
    return {"edge": float(x.mean()), "t": float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))}


def same_exit(daily, lo, hi, cost, exit_=55):
    """Buy every uptrend close in [lo, hi), sell at the first later close with RSI(4) above the exit line: net returns."""
    d = with_indicators(daily)
    close, sell, out, at = d["close"].to_numpy(), d["rsi"].to_numpy() > exit_, np.full(d.height, np.nan), None
    for i in range(d.height - 1, -1, -1):
        if at is not None:
            out[i] = close[at] / close[i] - 1 - 2 * cost
        if sell[i]:
            at = i
    return (d.select("date", "uptrend").with_columns(ret=pl.Series(out)).filter(pl.col("uptrend") & pl.col("date").is_between(lo, hi, closed="left"))
            .filter(pl.col("ret").is_not_nan())["ret"])


def first_unit_only(daily, t, cost):
    price = dict(zip(daily["date"], daily["close"]))
    return t.with_columns(net=pl.Series([price[r["exit"]] / price[r["entry"]] - 1 - 2 * cost for r in t.iter_rows(named=True)]))


def both_units_at_once(daily, t, cost):
    """The other reading of the second unit: when the first signal is already under 25, both units are bought at that close.
    The entries and exits stay the same, since the sale doesn't depend on the units held."""
    rsi = dict(with_indicators(daily).select("date", "rsi").iter_rows())
    one = first_unit_only(daily, t, cost)["net"]
    deep = pl.Series([rsi[x] < 25 for x in t["entry"]])
    both = pl.DataFrame({"deep": deep, "one": one, "ours": t["net"], "units": t["units"]})
    return t.with_columns(net=both.select(pl.when("deep").then("one").otherwise("ours")).to_series(),
                          units=both.select(pl.when("deep").then(2).otherwise("units")).to_series())


def per_dollar_own_length(daily, t, since):
    """Every unit once, each against the uptrend holds as long as its own; t from the scatter between trades, since a
    trade's two units end together."""
    at, usual = {d: i for i, d in enumerate(daily["date"])}, {}
    cost, extra, units = float((t["ret"] - t["net"])[0]), [], []
    close = daily["close"].to_list()
    for x in t.iter_rows(named=True):
        over = 0.0
        for bought in filter(None, (x["entry"], x["added"])):
            days = at[x["exit"]] - at[bought]
            if days not in usual:
                usual[days] = forward(daily, days).filter(pl.col("uptrend") & (pl.col("date") >= since))["ret"].mean()
            over += close[at[x["exit"]]] / close[at[bought]] - 1 - cost - usual[days]
        extra.append(over)
        units.append(x["units"])
    extra, units = np.array(extra), np.array(units)
    edge = extra.sum() / units.sum()
    spread = np.sqrt(((extra - edge * units) ** 2).sum() * len(units) / (len(units) - 1)) / units.sum()
    return {"edge": float(edge), "t": float(edge / spread)}


def t_with_overlap(sample, pool, hold):
    """Welch's t with the standard error of the pool's mean widened for holds of `hold` days that start one day apart
    (Newey and West, hold - 1 lags)."""
    pool, sample = np.asarray(pool), np.asarray(sample)
    x = pool - pool.mean()
    spread = (x @ x + 2 * sum((1 - k / hold) * (x[k:] @ x[:-k]) for k in range(1, hold))) / len(x) ** 2
    return float((sample.mean() - pool.mean()) / np.sqrt(sample.var(ddof=1) / len(sample) + spread))


def spacing_kept_p(chosen, returns):
    """Share of all shifts of the signal days along the uptrend days, their spacing kept, whose mean is at least theirs."""
    at, x = np.flatnonzero(np.asarray(chosen)), np.asarray(returns)
    return float(np.mean([x[(at + k) % len(x)].mean() >= x[at].mean() - 1e-12 for k in range(len(x))]))


def mixed_fill(daily, t, cost, buy, sell):
    """The trades with the buys and the sale each at that `close` or at the next `open`."""
    d = daily.sort("date")
    price = {"close": dict(zip(d["date"], d["close"])), "open": dict(zip(d["date"], d["open"].shift(-1)))}
    nets = [np.mean([price[sell][r["exit"]] / price[buy][b] - 1 for b in (r["entry"], r["added"]) if b]) - 2 * cost
            for r in t.iter_rows(named=True) if price[sell][r["exit"]] is not None]
    return float(np.mean(nets))


def over_bills(daily_returns, bills):
    """The days both cover, with the part not invested earning the bill rate; `excess` is what is left over bills."""
    d = daily_returns.join(bills, on="date", how="inner")
    return d.with_columns(with_cash=pl.col("ret") + (1 - pl.col("invested")) * pl.col("rf"), excess=pl.col("ret") - pl.col("invested") * pl.col("rf"))


def sharpe(x):
    return float(x.mean() / x.std() * np.sqrt(perf.DAYS))


def fifths(values, nets):
    """Mean net in five equal groups by `values`, lowest first."""
    order = np.argsort(np.asarray(values), kind="stable")
    return [float(np.asarray(nets)[part].mean()) for part in np.array_split(order, 5)]


def t_bills():
    raw = zipfile.ZipFile(need(FRENCH))
    lines = raw.read(raw.namelist()[0]).decode("latin-1").splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith(","))
    rows = [line.split(",") for line in lines[first + 1:] if line.strip()[:8].isdigit()]
    return pl.DataFrame({"date": [r[0].strip() for r in rows], "rf": [float(r[4]) / 100 for r in rows]}).with_columns(
        pl.col("date").str.to_date("%Y%m%d"))


# ---- the page's figures ----

def book(raw, tr):
    out = {}
    for name, first, last, entry, add in BOOK_ROWS:
        for basis, d in (("with dividends", tr), ("as traded", raw)):
            t = between(trades(d, entry, add), date(first, 1, 1), date(last + 1, 1, 1))
            out[f"{name}, {basis}"] = {"trades": t.height, "won": float((t["ret"] > 0).mean()), "units_added": float(t["unit_sum"].mean()),
                                       "per_cash": float(t["ret"].mean()), "days": float(t["bars"].mean())}
    return out


def short(v, t):
    return {"edge": v["edge"], "t": v["welch_t"], "verdict": v["verdict"], "trades": v["trades"], "mean": v["trade_mean"], "worst": float(t["net"].min())}


def how_close(tr, cost):
    """The close that ended SPY's trade of 24 February 2020, and the verdict had it been just too low to sell."""
    at = tr.filter(pl.col("date") <= CRASH_EXIT)["close"].to_list()
    limit = close_for_rsi(at, 55)
    lower = tr.with_columns(close=pl.when(pl.col("date") == CRASH_EXIT).then(limit * 0.99999).otherwise(pl.col("close")))
    t = between(trades(lower, cost_side=cost), SPLIT, END)
    real, missed = (between(x, CRASH_ENTRY, date(2020, 2, 25)).row(0, named=True) for x in (trades(tr, cost_side=cost), t))
    if real["exit"] != CRASH_EXIT:
        raise ValueError(f"the trade of {CRASH_ENTRY} ended on {real['exit']}, not {CRASH_EXIT}")
    return {"rsi": float(wilder_rsi(at)[-1]), "room": 1 - limit / at[-1], "net": real["net"], "missed_net": missed["net"],
            "missed_exit": str(missed["exit"]), "missed": short(judge(lower, t, SPLIT), t)}


def spy(tr, cost):
    every = trades(tr, cost_side=cost)
    t, before = between(every, SPLIT, END), between(every, START, SPLIT)
    v = judge(tr, t, SPLIT)
    base = {h: forward(tr, h).filter(pl.col("uptrend") & (pl.col("date") >= SPLIT))["ret"] for h in (4, 5, 6, 7, 8)}
    se = v["edge"] / v["welch_t"]
    d = with_indicators(tr).with_columns(gap=pl.col("open").shift(-1) / pl.col("close") - 1).filter(pl.col("date") >= SPLIT)
    gap = lambda days: float(d.filter(pl.col("date").is_in(list(days)))["gap"].mean())  # noqa: E731
    first = first_unit_only(tr, t, cost)
    lower = between(trades(tr, 25, 20, cost_side=cost), SPLIT, END)
    twice, twice_book = both_units_at_once(tr, t, cost), both_units_at_once(tr, between(trades(tr), START, SPLIT), 0.0)
    after = {}
    for h in (1, 5, 10):
        u = forward(tr, h).filter(pl.col("uptrend") & (pl.col("date") >= SPLIT))
        signal = u["date"].is_in(t["entry"].to_list())
        after[str(h)] = {"signal_sd": float(u.filter(signal)["ret"].std()), "uptrend_sd": float(u["ret"].std()), "spacing_kept_p": spacing_kept_p(signal, u["ret"])}
    sized = {}
    for name, n in (("one unit", 1), ("two units", 2)):
        p = t.filter(pl.col("units") == n)
        usual = base[int(round(p["bars"].mean()))].mean() if n == 2 else None
        sized[name] = {"trades": p.height, "won": float((p["net"] > 0).mean()), "mean": float(p["net"].mean()), "days": float(p["bars"].mean()),
                       "usual_hold_as_long": usual}
    held = perf.between(perf.strategy_returns(tr, every, cost), SPLIT, END)["invested"]
    held_before = perf.between(perf.strategy_returns(tr, every, cost), START, SPLIT)["invested"]
    since_2009 = between(every, date(2009, 1, 1), SPLIT)
    rsi_at_entry = d.filter(pl.col("date").is_in(t["entry"].to_list()))["rsi"]
    sweep = {}
    for line in SELL_LINES:
        s = between(trades(tr, exit_=line, cost_side=cost), SPLIT, END)
        sweep[str(line)] = short(judge(tr, s, SPLIT), s)
    lengths = {}
    for n in (3, 5, 6):
        s = between(trades(tr, cost_side=cost, n=n), SPLIT, END)
        lengths[str(n)] = short(judge(tr, s, SPLIT), s)
    net, overnight = t["net"].to_numpy(), dict(d.select("date", "gap").iter_rows())
    jump = pl.Series([np.mean([overnight[x] for x in (a, b) if x]) for a, b in t.select("entry", "added").iter_rows()])
    up = d.filter(pl.col("uptrend") & pl.col("gap").is_not_null())["gap"]
    return {"crash": how_close(tr, cost), "sell_line": sweep, "rsi_length": lengths,
            "per_dollar_own_length": per_dollar_own_length(tr, t, SPLIT), "next_trade_correlation": float(np.corrcoef(net[1:], net[:-1])[0, 1]),
            "jump_after_a_buy": {"per trade": float(jump.mean()), "one unit": float(jump.filter(t["units"] == 1).mean())},
            "sale_gap_t": float(welch_t(pl.Series([overnight[x] for x in t["exit"]]), up)), "by_units": sized,
            "per_dollar": per_dollar(t["net"], t["units"], base[v["hold_bars"]]), "on_account": float((t["net"] * t["units"] / 2).mean()),
            "first_unit_only": short(judge(tr, first, SPLIT), first), "entries_under_25": int((rsi_at_entry < 25).sum()),
            "levels_25_20": short(judge(tr, lower, SPLIT), lower) | {"won": float((lower["net"] > 0).mean())},
            "both_at_once": short(judge(tr, twice, SPLIT), twice)
            | {"book_won": float((twice_book["net"] > 0).mean()), "book_units_added": float((twice_book["net"] * twice_book["units"]).mean())},
            "t_with_overlap": t_with_overlap(t["net"], base[v["hold_bars"]], v["hold_bars"]),
            "after_signal": after, "chance_to_clear": {str(e): 1 - NormalDist().cdf(TRADEABLE_T - e / se) for e in (0.002, 0.004)},
            "smallest_edge": (TRADEABLE_T + POWER_Z) * se, "edge_low": v["edge"] - 1.96 * se, "edge_high": v["edge"] + 1.96 * se,
            "own_length": own_length(tr, t, SPLIT), "mean_days": float(t["bars"].mean()),
            "since_the_book_t": float(welch_t(before["net"], t["net"])),
            "from_2009": {"trades": since_2009.height, "mean": float(since_2009["net"].mean()), "won": float((since_2009["net"] > 0).mean())},
            "days_in_a_trade": {"to 2017": float((held_before > 0).mean()), "2018 on": float((held > 0).mean())},
            "gap": {"first buys": gap(t["entry"]), "all buys": gap([*t["entry"], *t["added"].drop_nulls()]), "sales": gap(t["exit"]),
                    "uptrend days": float(d.filter("uptrend")["gap"].mean())}}


def next_open_test(tr, t):
    """The trades filled at the next open, against uptrend holds from open to open."""
    d = with_indicators(tr).with_columns(first=pl.col("open").shift(-1))
    h = int(round(t["bars"].median()))
    base = d.with_columns(ret=pl.col("open").shift(-1 - h) / pl.col("first") - 1).filter(pl.col("uptrend") & (pl.col("date") >= SPLIT))["ret"].drop_nulls()
    return lambda net: {"mean": float(net.mean()), "edge": float(net.mean() - base.mean()), "t": float(welch_t(net, base))}


def one_market(row, tr, cost):
    every = trades(tr, cost_side=cost)
    t = between(every, SPLIT, END)
    entries = with_indicators(tr).with_columns(vol=(pl.col("close") / pl.col("close").shift(1) - 1).rolling_std(20)).select(pl.col("date").alias("entry"), "vol")
    days = {x: i for i, x in enumerate(tr["date"])}
    usual = same_exit(tr, SPLIT, END, cost)
    every = every.join(entries, on="entry", how="left").with_columns(market=pl.lit(row["ticker"]),
                                                                    wait=pl.Series([days[a] - days[e] if a else None for e, a in zip(every["entry"], every["added"])], dtype=pl.Int64))
    v = judge(tr, t, SPLIT)
    return every, {"group": row["group"], "edge": v["edge"], "t": v["welch_t"], "verdict": v["verdict"],
                   "signal_over_any_entry_t": float(welch_t(t["net"], usual)), "any_entry_same_exit": float(usual.mean()),
                   "break_even_side": float(t["net"].mean() / 2), "worst": float(t["net"].min()), "next_open": next_open_test(tr, t)(next_open(tr, t, cost)["net"]),
                   "fills": {f"{b} to {s}": mixed_fill(tr, t, cost, b, s) for b in ("close", "open") for s in ("close", "open")}
                   | {"high to low": float(worst_fills(tr, t, cost)["net"].mean())}}


def together(every, each):
    """The 55 markets pooled."""
    since = every.filter(pl.col("entry") >= SPLIT)
    big = since.filter(pl.col("net") <= BIG_LOSS)
    groups = {name: fifths(x["vol"], x["net"]) for name, x in (("all years", every), ("2018 on", since))}
    ends = [fifths(x["vol"], x["net"]) for _, x in every.group_by("market", maintain_order=True)]
    equity = MARKETS.filter(pl.col("group").is_in(["US broad", "US sectors", "Countries and regions (US-listed)"]))["ticker"].implode()
    his = every.filter(pl.col("market").is_in(equity))
    won = lambda x: {"trades": x.height, "won": float((x["ret"] > 0).mean())}  # noqa: E731
    beats = [k for k, m in each.items() if m["signal_over_any_entry_t"] >= 2]
    return {"verdicts": {v: sum(m["verdict"] == v for m in each.values()) for v in ("Tradeable", "Marginal", "Avoid")},
            "pass": [k for k, m in each.items() if m["verdict"] == "Tradeable"], "trades": since.height,
            "big_losses": {"trades": big.height, "sum": fsum(big["net"]), "the_rest": fsum(since.filter(pl.col("net") > BIG_LOSS)["net"]),
                           "two_units": int((big["units"] == 2).sum())}, "two_units": float((since["units"] == 2).mean()),
            "second_unit_next_day": float((since["wait"].drop_nulls() == 1).mean()),
            "volatility_fifths": groups, "markets_where_the_volatile_end_won": sum(e[-1] > e[0] for e in ends),
            "signal_beats_any_entry": {g: sum(each[k]["group"] == g for k in beats) for g in MARKETS["group"].unique(maintain_order=True)},
            "his_equity_etfs": {"all": won(his), "to 2017": won(his.filter(pl.col("entry") < SPLIT)), "2018 on": won(his.filter(pl.col("entry") >= SPLIT))},
            "next_open_positive": sum(m["next_open"]["mean"] > 0 for m in each.values()),
            "median_break_even_side": float(np.median([m["break_even_side"] for m in each.values()]))}


def cash(bars, bills):
    """Since 2018, to the last day of the T-bill file: Sharpe over bills, beside Sharpe at zero on the same days."""
    out, ahead = {}, {"over_bills": 0, "at_zero": 0}
    for row in MARKETS.filter(pl.col("currency") == "USD").iter_rows(named=True):
        tr = bars[row["ticker"]]
        ours = over_bills(perf.between(perf.strategy_returns(tr, trades(tr, cost_side=COST["USD"]), COST["USD"]), SPLIT, END), bills)
        hold = over_bills(perf.between(perf.buy_and_hold_returns(tr), SPLIT, END), bills)
        s = {"strategy": {"over_bills": sharpe(ours["excess"]), "at_zero": sharpe(ours["ret"])}, "hold": {"over_bills": sharpe(hold["excess"]), "at_zero": sharpe(hold["ret"])}}
        for k in ahead:
            ahead[k] += s["strategy"][k] > s["hold"][k]
        if row["ticker"] == "SPY":
            years = (ours["date"][-1] - ours["date"][0]).days / 365.25
            grow = lambda x: float((1 + x).product() ** (1 / years) - 1)  # noqa: E731
            out = s | {"last_day": str(ours["date"][-1]), "bills_a_year": grow(ours["rf"]), "strategy_cagr_with_bills": grow(ours["with_cash"]), "strategy_cagr": grow(ours["ret"]),
                       "same_capital_with_bills": grow(ours["invested"].mean() * hold["ret"] + (1 - ours["invested"].mean()) * hold["rf"])}
    return out | {"us_funds": MARKETS.filter(pl.col("currency") == "USD").height, "strategy_ahead": ahead}


def show(name, value, indent=""):
    if isinstance(value, dict):
        flat = all(not isinstance(v, (dict, list)) for v in value.values())
        print(f"{indent}{name}: " + (", ".join(f"{k} {v:.4f}" if isinstance(v, float) else f"{k} {v}" for k, v in value.items()) if flat else ""))
        for k, v in ({} if flat else value).items():
            show(k, v, indent + "  ")
    else:
        print(f"{indent}{name}: {value:.4f}" if isinstance(value, float) else f"{indent}{name}: {value}")


def loaded_market(row):
    as_traded, tr = load(row)
    return as_traded, tr, *one_market(row, tr, COST[row["currency"]])


def main(argv):
    with ProcessPoolExecutor(WORKERS) as pool:
        done = dict(zip(MARKETS["ticker"], pool.map(loaded_market, MARKETS.to_dicts())))
    raw, bars = done["SPY"][0], {k: d[1] for k, d in done.items()}
    every, each = [d[2] for d in done.values()], {k: d[3] for k, d in done.items()}
    result = {"book": book(raw, bars["SPY"]), "spy": spy(bars["SPY"], COST["USD"]), "markets": together(pl.concat(every), each),
              "cash": cash(bars, t_bills()), "each": each}
    show("I-041 checks", {k: v for k, v in result.items() if k != "each"} | {"US index ETFs": {k: each[k] for k in (*US_INDEX, "L100")}})
    if "--live" in argv:
        (HERE / "checks.json").write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
        print("Wrote checks.json.")
    else:
        print("Would write checks.json. Add --live.")


if __name__ == "__main__":
    main(sys.argv[1:])
