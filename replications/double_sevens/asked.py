"""I-073 Double 7's: seven questions asked after the judged run. Reported, not judged: the verdicts are run.py's.

    python asked.py          # prints the numbers, writes nothing
    python asked.py --live   # writes asked.json

1 does the length of the average matter · 2 above it or below it · 3 the mirror, a short position · 4 the weeks of Federal Reserve
meetings · 5 other currencies · 6 before 1993, the market or old prices · 7 deciding just before the close.

Every edge is after costs and against stretches of each trade's own length, begun on days in the same state (page, step 3). Every t
counts by month (step 6). Next-open fills from 2008 unless a line says otherwise.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

import classes
import data
import engine as eng

HERE = Path(__file__).resolve().parent
ASKED = HERE.parents[1] / "data" / "rt" / "d7_asked_2026-12-28"
FED = HERE / "fed_meetings.csv"                                     # the last day of each scheduled meeting, from federalreserve.gov
AFTER, BOOK, TODAY = np.datetime64("2008-01-01"), np.datetime64("1993-01-01"), np.datetime64("2100-01-01")
LENGTHS = (0, 20, 50, 100, 150, 200, 250, 300)                      # 0: no average at all
COST = 0.0005                                                       # a side, SPY and the index


# ---------------------------------------------------------------- the rule on either side of an average, long or short
def side_of(close, n, above=True):
    """Days on that side of the n-day average. All lengths start on day 200, so they are compared over the same days."""
    ready = np.arange(len(close)) >= 199
    if n == 0:
        return ready
    average = eng.sma(close, n)
    return ready & ((close > average) if above else (close < average))


def positions(close, state, short=False):
    """Long: in at a 7-day low, out at a 7-day high. Short: the two swapped. New positions only on `state` days."""
    low, high = eng.at_low(close), eng.at_high(close)
    into, out = (high, low) if short else (low, high)
    return eng.run(into & state, lambda i: eng.first_after(out, i))


def against_stretches(t, price, days, sign=1, cost=COST):
    """(net returns, net returns less the average stretch of the same length) of trades (i, j), bought at price[i], sold at price[j]."""
    usual = {}
    for h in {j - i for i, j in t}:
        begin = days[days + h < len(price)]
        usual[h] = float(np.nanmean(sign * (price[begin + h] / price[begin] - 1)))
    net = np.array([sign * (price[j] / price[i] - 1) - 2 * cost for i, j in t])
    return net, net - np.array([usual[j - i] for i, j in t])


def summary(net, edge, entered):
    return {"n": len(net), "mean": float(np.mean(net)), "win": float(np.mean(np.array(net) > 0)), "worst": float(np.min(net)),
            "edge": float(np.mean(edge)), "t": eng.overlap_t(edge, np.array(entered))}


def next_open(opens):
    """price[k] is what an order given at bar k's close pays: the next bar's open."""
    return np.append(opens[1:], np.nan)


def basket(cls, n=200, above=True, short=False, lo=AFTER, hi=TODAY):
    net, edge, entered, held = [], [], [], []
    for ticker in classes.members(cls):
        f = classes.fund(ticker)
        price = next_open(f["open"])
        state = side_of(f["close"], n, above)
        span = (f["date"] >= lo) & (f["date"] < hi) & (True if cls == "SPY" else classes.listed(ticker, cls))
        t = [(i, j) for i, j in positions(f["close"], state, short) if span[i] and j + 1 < len(price)]
        if not t:
            continue
        a, b = against_stretches(t, price, np.flatnonzero(state & span), -1 if short else 1, classes.COSTS[cls])
        net, edge = np.append(net, a), np.append(edge, b)
        entered += [f["date"][i] for i, _ in t]
        held += [j - i for i, j in t]
    return summary(net, edge, entered) | {"held": float(np.mean(held))}


def averages():
    rows = lambda cls, *span: {str(n): {side: basket(cls, n, side == "above", False, *span) for side in (("above", "below") if n else ("above",))}
                               for n in LENGTHS}
    return {"SPY": rows("SPY"), "Equity": rows("Equity"), "SPY to 2007": rows("SPY", BOOK, AFTER)}


def mirror():
    return {cls: {side: basket(cls, 200, side == "above", True) for side in ("below", "above")}
            for cls in ("SPY", "Equity", "Bond", "Commodity", "Europe")}


# ---------------------------------------------------------------- the weeks of Federal Reserve meetings
def weeks(days):
    return np.array([f"{y}-{w:02d}" for y, w, _ in (d.isocalendar() for d in np.asarray(days, "datetime64[D]").astype(object))])


def open_days(t, opens, days, meetings):
    """Each trade's days one by one, from open to next open: the returns with a decision in them, the others, and how long the trades
    that met a decision lasted against those that didn't."""
    decision, other, met, missed = [], [], [], []
    for i, j in t:
        k = np.arange(i + 1, j + 1)
        moves, on_day = opens[k + 1] / opens[k] - 1, np.isin(days[k], meetings)
        decision += list(moves[on_day])
        other += list(moves[~on_day])
        (met if on_day.any() else missed).append(j - i)
    return decision, other, met, missed


def fed_weeks():
    meetings = pl.read_csv(FED)["decision"].str.to_date().to_numpy().astype("datetime64[D]")
    out = {"meetings": len(meetings)}
    for cls in ("SPY", "Equity"):
        rows = []
        for ticker in classes.members(cls):
            f = classes.fund(ticker)
            on = (f["date"] >= AFTER) & (True if cls == "SPY" else classes.listed(ticker, cls))
            t = [(i, j) for i, j in f["trades"] if on[i]]
            if t:
                net, edge = against_stretches(t, next_open(f["open"]), np.flatnonzero(f["up"] & on), 1, classes.COSTS[cls])
                rows += [(a, b, f["date"][i]) for a, b, (i, _) in zip(net, edge, t)]
        net, edge, entered = (np.array(x) for x in zip(*rows))
        fed = np.isin(weeks(entered), weeks(meetings))
        out[cls] = {name: summary(net[k], edge[k], entered[k]) for name, k in (("fed week", fed), ("other week", ~fed))}
        a, b = edge[fed], edge[~fed]
        out[cls]["difference_t"] = eng.welch_t(a, b)
    f = classes.fund("SPY")
    decision, other, met, missed = open_days([(i, j) for i, j in f["trades"] if f["date"][i] >= AFTER], f["open"], f["date"], meetings)
    out["SPY while open"] = {"days": len(decision), "decision_day": float(np.mean(decision)), "other_day": float(np.mean(other)),
                             "t": eng.welch_t(decision, other), "held_with": float(np.mean(met)), "held_without": float(np.mean(missed))}
    return out


# ---------------------------------------------------------------- other currencies
def rate(fx, pair, days):
    """Dollars' worth in the other currency at each day's close (the last rate known then)."""
    known = pl.DataFrame({"date": days.astype("datetime64[D]")}).with_columns(pl.col("date").cast(pl.Date))
    r = known.join_asof(fx.select("date", pair).drop_nulls().sort("date"), on="date")[pair].to_numpy()
    return 1 / r if pair.endswith("USD") else r


def currencies():
    f, fx = classes.fund("SPY"), pl.read_csv(data.need(ASKED / "fx.csv"), try_parse_dates=True)
    on = f["date"] >= AFTER
    t = [(i, j) for i, j in f["trades"] if on[i]]
    out = {}
    for name, pair in (("US dollar", None), ("Euro", "EURUSD"), ("Pound", "GBPUSD"), ("Yen", "USDJPY"), ("Swiss franc", "USDCHF"),
                       ("Australian dollar", "AUDUSD"), ("Canadian dollar", "USDCAD")):
        price = next_open(f["open"]) * (rate(fx, pair, f["date"]) if pair else 1)
        out[name] = summary(*against_stretches(t, price, np.flatnonzero(f["up"] & on)), [f["date"][i] for i, _ in t])
    return out


# ---------------------------------------------------------------- before 1993: the market, or old prices?
def at_the_close(close, days, state, lo, hi, signals=None):
    """The rule filled at the signal's close, and one close later; `signals` reads the 7-day lows and highs on another series."""
    span = (days >= np.datetime64(lo)) & (days < np.datetime64(hi))
    found = [(i, j) for i, j in positions(close if signals is None else signals, state) if span[i]]
    out = {}
    for wait in (0, 1):
        price = close[wait:]
        t = [(i, j) for i, j in found if j < len(price)]
        out[f"wait {wait}"] = summary(*against_stretches(t, price, np.flatnonzero(state & span)), [days[i] for i, _ in t])
    r = (close[1:] / close[:-1] - 1)[span[1:]]
    return out | {"carry": float(np.corrcoef(r[1:], r[:-1])[0, 1])}


def equal_mix(shares):
    """(days, level) of the average share's daily moves. A day without a trade in a share counts as no price for it."""
    r = shares.sort("ticker", "date").with_columns(r=pl.when(pl.col("volume") > 0).then(pl.col("close") / pl.col("close").shift(1).over("ticker") - 1))
    m = r.group_by("date").agg(pl.col("r").mean()).sort("date").with_columns(pl.col("r").fill_null(0.0))
    return m["date"].to_numpy().astype("datetime64[D]"), np.cumprod(1 + m["r"].to_numpy())


def before_1993():
    index = data.arrays(data.sp500())
    index_days, close = index["date"].astype("datetime64[D]"), index["close"]
    up = side_of(close, 200)
    shares = pl.read_csv(data.need(ASKED / "big_shares.csv"), try_parse_dates=True)
    days, mix = equal_mix(shares)
    fut = pl.read_csv(data.need(ASKED / "sp_futures.csv"), try_parse_dates=True)
    fut_days = fut["date"].to_numpy().astype("datetime64[D]")
    both = np.intersect1d(index_days, fut_days)
    in_index = np.isin(index_days, both)
    future = np.cumprod(1 + fut["ret"].to_numpy())[np.isin(fut_days, both)]
    spans = {"1963 to 1992": ("1963-01-01", "1993-01-01"), "1963 to 1977": ("1963-01-01", "1978-01-01"), "1978 to 1992": ("1978-01-01", "1993-01-01")}
    futures_years = ("1982-05-01", "1993-01-01")
    return {"shares": sorted(shares["ticker"].unique()), "no_trade": float((shares["volume"] <= 0).mean()),
            "index": {k: at_the_close(close, index_days, up, *v) for k, v in spans.items()},
            "big shares": {k: at_the_close(mix, days, side_of(mix, 200), *v) for k, v in spans.items()},
            "1982 to 1992": {"index": at_the_close(close[in_index], both, up[in_index], *futures_years),
                             "same trades on the future": at_the_close(future, both, up[in_index], *futures_years, signals=close[in_index])}}


# ---------------------------------------------------------------- deciding just before the close
def decided_early(close, early):
    """(entry days, exit days) when the day's close is guessed from `early`, a price seen shortly before it. Earlier closes are known."""
    n, known = len(close), np.concatenate([[0.0], np.cumsum(close)])
    low, high, last_199 = (np.full(n, np.nan) for _ in range(3))
    low[6:] = eng.rolling_min(close, 6)[5:-1]
    high[6:] = eng.rolling_max(close, 6)[5:-1]
    last_199[199:] = known[199:n] - known[:n - 199]
    up = early > (last_199 + early) / 200
    return up & (early <= low * (1 + eng.TIE)), early >= high * (1 - eng.TIE), up


def before_the_close():
    f, near = classes.fund("SPY"), pl.read_csv(data.need(ASKED / "near_close.csv"), try_parse_dates=True)
    close, opens, days = f["close"], f["open"], f["date"]
    seen = pl.DataFrame({"date": days}).with_columns(pl.col("date").cast(pl.Date)).join(near, on="date", how="left")
    lo = near["date"].min()
    on = days >= np.datetime64(lo)
    page = [(i, j) for i, j in f["trades"] if on[i]]
    row = lambda r: {"n": len(r), "mean": float(np.mean(r)), "win": float(np.mean(np.array(r) > 0))}
    trade = lambda buy, sell, t: row([sell[j] / buy[i] - 1 - 2 * COST for i, j in t])
    out = {"from": str(lo), "days": int(on.sum()), "days_without": int(on.sum() - seen.filter(pl.col("at_close").is_not_null())["date"].is_between(lo, date(2100, 1, 1)).sum()),
           "next open": trade(next_open(opens), next_open(opens), page), "exact close": trade(close, close, page)}
    for name in ("min30", "min10", "min5"):
        moved = (seen[name] / seen["at_close"]).fill_null(1.0).fill_nan(1.0).to_numpy()      # SPY is taken to move as the future did
        early = close * moved
        into, leave, _ = decided_early(close, early)
        t = [(i, j) for i, j in eng.run(into, lambda i: eng.first_after(leave, i)) if on[i] and j + 1 < len(close)]
        buys, sells = (np.array([early[k] / close[k] - 1 for k in ks]) for ks in zip(*t))
        out[name] = {"then": trade(early, early, t), "at the close": trade(close, close, t),
                     "same_day": len({i for i, _ in t} & {i for i, _ in page}), "of": len(page),
                     "typical_gap": float(np.mean(np.abs(np.append(buys, sells))))}
    return out


def main(live):
    found = {"averages": averages(), "mirror": mirror(), "fed": fed_weeks(), "currencies": currencies(), "before_1993": before_1993(),
             "close": before_the_close()}
    print(json.dumps(found, indent=1))
    if live:
        (HERE / "asked.json").write_text(json.dumps(found, indent=1) + "\n")
        print("wrote asked.json")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
