"""I-065: RealTest's trades (weights chosen by the C library inside RealTest) against Python's, trade by trade.

    C:\\Python311\\python.exe compare_rt.py      # reads both engines' answers, writes nothing; exit 1 on a difference

A trade is one fund held from one monthly rebalance to the next. Its weight in RealTest is its money divided by
all the money put in that day (so RealTest sizing on the previous close's equity does not enter); its return is
exit price / entry price - 1. Python: rules.schedule at each month's last close, traded at the next close.
Weights under SMALL are left out on both sides (Python's iterative solver leaves crumbs the exact one sets to 0),
and counted. The trade still open on the last bar is left out.
"""
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "tools")]
import rules  # noqa: E402
import run  # noqa: E402
from data import wide  # noqa: E402

TRADES = HERE.parents[2] / "data" / "rt" / "aaa_out" / "rt_trades.csv"
STATS = TRADES.with_name("rt_stats.csv")
SMALL = 0.0005
RETURN_TOLERANCE = 0.0001          # RealTest rounds fills to the tick (0.0001)
WEIGHT_TOLERANCE = 0.0001          # whole shares on a large account
EQUITY_TOLERANCE = 0.0001        # whole shares; sizing on the previous close is replayed
KEY = ["symbol", "entry", "exit"]


def python_trades(closes):
    dates = closes["date"].to_list()
    targets = rules.schedule(closes, 5, 126, 60, "min_variance", dates=run.month_ends(closes))
    signals = sorted(targets)
    trade_days = [dates[dates.index(d) + 1] for d in signals]
    out, crumbs = [], 0
    for n, (entry, leave) in enumerate(zip(trade_days, trade_days[1:])):
        held = {a: w for a, w in targets[signals[n]].items() if w >= SMALL}
        crumbs += sum(0 < w < SMALL for w in targets[signals[n]].values())
        total = sum(held.values())
        for a, w in held.items():
            i, j = dates.index(entry), dates.index(leave)
            out.append({"symbol": a, "entry": entry, "exit": leave, "weight": w / total,
                        "ret": closes[a][j] / closes[a][i] - 1})
    return pl.DataFrame(out), crumbs


def realtest_trades(raw):
    t = raw.select(symbol="Symbol", entry=pl.col("DateIn").str.to_date(), exit=pl.col("DateOut").str.to_date(),
                   ret=pl.col("PriceOut") / pl.col("PriceIn") - 1, money=pl.col("QtyIn") * pl.col("PriceIn"))
    t = t.with_columns(weight=pl.col("money") / pl.col("money").sum().over("entry")).drop("money")
    small = t.filter(pl.col("weight") < SMALL).height
    return t.filter(pl.col("weight") >= SMALL).with_columns(
        weight=pl.col("weight") / pl.col("weight").sum().over("entry")), small


def main():
    closes = wide(pl.read_csv(HERE.parent / "markets.csv"))
    ours, crumbs = python_trades(closes)
    theirs, small = realtest_trades(pl.read_csv(TRADES))
    theirs = theirs.filter((pl.col("exit") <= ours["exit"].max()) & (pl.col("exit") > pl.col("entry")))
    both = ours.join(theirs, on=KEY, how="full", coalesce=True, suffix="_rt")
    only_py = both.filter(pl.col("ret_rt").is_null())
    only_rt = both.filter(pl.col("ret").is_null())
    matched = both.drop_nulls(["ret", "ret_rt"])
    ret_gap = (matched["ret"] - matched["ret_rt"]).abs()
    w_gap = (matched["weight"] - matched["weight_rt"]).abs()
    bad = matched.filter((ret_gap > RETURN_TOLERANCE) | (w_gap > WEIGHT_TOLERANCE))
    print(f"Python {ours.height} trades, RealTest {theirs.height}; matched {matched.height}; "
          f"only Python {only_py.height}, only RealTest {only_rt.height}")
    print(f"largest return gap {ret_gap.max():.2e}, largest weight gap {w_gap.max():.2e}; {bad.height} beyond tolerance")
    print(f"left out under {SMALL:.2%}: Python {crumbs} crumbs, RealTest {small} trades")
    for frame, label in ((only_py, "only Python"), (only_rt, "only RealTest"), (bad, "beyond tolerance")):
        if frame.height:
            print(label); print(frame.head(5).write_csv())
    equity_ok = compare_equity(closes)
    sys.exit(0 if not (only_py.height or only_rt.height or bad.height) and equity_ok else 1)


def compare_equity(closes):
    """RealTest's daily equity against Python's backtest (no costs, next close), growth from the first trade."""
    targets = rules.schedule(closes, 5, 126, 60, "min_variance", dates=run.month_ends(closes))
    py = rules.backtest(closes, targets, 0.0, 1).select("date", "ret")
    rt = pl.read_csv(STATS).select(date=pl.col("Date").str.to_date(),
                                   equity=pl.col("Equity").str.replace_all(r"[$,]", "").cast(pl.Float64))
    first = pl.read_csv(TRADES)["DateIn"].str.to_date().min()
    both = py.join(rt, on="date").filter((pl.col("date") >= first) & (pl.col("date") <= run.JUDGED[1]))
    py_growth = (1 + both["ret"].to_numpy()[1:]).cumprod()
    rt_growth = both["equity"].to_numpy()[1:] / both["equity"][0]
    gap = abs(py_growth / rt_growth - 1)
    worst = float(gap.max())
    years = (both["date"][-1] - both["date"][0]).days / 365.25
    print(f"equity, {both.height} days from {both['date'][0]}: Python grows {py_growth[-1]:.4f}x, RealTest "
          f"{rt_growth[-1]:.4f}x ({py_growth[-1] ** (1 / years) - 1:.3%} vs {rt_growth[-1] ** (1 / years) - 1:.3%} "
          f"a year); largest daily gap in growth {worst:.2e}")
    sized = growth_sized_on_previous_close(closes, targets, both["date"].to_list())
    worst_sized = float(abs(sized / rt_growth - 1).max())
    print(f"  the same with Python sizing each rebalance on the previous close's equity, as RealTest does: "
          f"{sized[-1]:.4f}x, largest daily gap {worst_sized:.2e}")
    return worst_sized <= EQUITY_TOLERANCE


def growth_sized_on_previous_close(closes, targets, days):
    """Python's growth when each rebalance buys weight x the PREVIOUS close's equity, at this close.

    RealTest fixes an order's size at the previous close (QtyType Percent), so on a rebalance day the money
    invested is target x E(previous close), not target x E(this close): exposure strays from 100% until the next
    rebalance. Returns the growth on `days[1:]`, from the first.
    """
    names = rules.assets(closes)
    dates = closes["date"].to_list()
    px = closes.select(names).to_numpy()
    trade = {dates.index(d) + 1: np.array([w.get(a, 0.0) for a in names]) for d, w in targets.items()}
    start = dates.index(days[0])
    shares, cash, prev_equity, out = np.zeros(len(names)), 1.0, 1.0, []
    for i in range(start, dates.index(days[-1]) + 1):
        equity = cash + np.nansum(shares * px[i])
        if i in trade:
            value = trade[i] * prev_equity
            cash = equity - value.sum()
            shares = np.where(value > 0, value / np.where(np.isnan(px[i]), 1, px[i]), 0.0)
        if i > start:
            out.append(equity)
        prev_equity = equity
    return np.array(out)


if __name__ == "__main__":
    main()
