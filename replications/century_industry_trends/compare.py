"""Reconcile the RealTest run (rt/century.rts) with our Python on the same French data,
both without the 200% cap. Three layers, in order: indicators, trades, statistics.
Reads data/rt/century_out/ (scan.csv, trades.csv, stats.csv); writes nothing.

    C:\\Python311\\python.exe replications\\century_industry_trends\\compare.py
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest  # noqa: E402
import french  # noqa: E402
import rules  # noqa: E402
import run  # noqa: E402
import stats  # noqa: E402

RT_OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "century_out"
LIKE_FOR_LIKE = rules.Options(max_leverage=None)
SAMPLES = 5


def main():
    dates, names, ind, mkt, rf = french.load()
    price = run.prices_from_returns(ind)
    result = rules.run(price, ind, LIKE_FOR_LIKE)
    py_returns = run.strategy_returns(ind, rf, LIKE_FOR_LIKE)[0]
    day = {int(d): t for t, d in enumerate(dates)}
    col = {n: j for j, n in enumerate(names)}

    compare_indicators(price, ind, day, col)
    compare_entries(result, dates, names, day, col, price)
    compare_exits(result, day, col)
    # RealTest sizes a Percent quantity on the previous close's equity (measured: slope 0.98
    # of log(RT/Python exposure) on -log(1 + day's return)); mimic it to attribute the gap.
    sized_like_rt = result.weights / (1 + py_returns)[:, None]
    like_rt = backtest.portfolio_returns(sized_like_rt, ind, rf)
    compare_statistics(py_returns, like_rt, dates, mkt, rf, day)


def compare_indicators(price, ind, day, col):
    upper, lower = rules.bands(price)
    sigma = rules.rolling(ind, rules.VOL_DAYS, lambda w: w.std(axis=-1, ddof=1))
    worst = {"Upper": 0.0, "Lower": 0.0, "Vol14": 0.0}
    both_defined = Counter()
    only_one = Counter()
    for row in read_csv("scan.csv"):
        t, j = day.get(ymd(row["Date"])), col.get(row["Symbol"])
        if t is None or j is None:
            continue
        for name, ours in (("Upper", upper[t, j] * 1000), ("Lower", lower[t, j] * 1000), ("Vol14", sigma[t, j])):
            theirs = number(row[name])
            if np.isnan(theirs) != np.isnan(ours):
                only_one[name] += 1
            elif not np.isnan(ours):
                both_defined[name] += 1
                worst[name] = max(worst[name], abs(theirs / ours - 1))
    print("Indicators (RealTest scan vs Python, every industry-day):")
    for name in worst:
        print(f"  {name:<6} both defined {both_defined[name]:>9,}  worst relative gap {worst[name]:.2e}  "
              f"defined on one side only {only_one[name]:,}")


def compare_entries(result, dates, names, day, col, price):
    rt = {(col[r["Symbol"]], day[ymd(r["DateIn"])]) for r in read_csv("trades.csv") if r["Strategy"] == "signals"}
    py = {(e["j"], e["t"]) for e in result.state.entries}
    same = rt & py
    near = {(j, t) for j, t in rt - py if (j, t - 1) in py or (j, t + 1) in py}
    rt_only, py_only = rt - py - near, py - rt - {(j, t + d) for j, t in near for d in (-1, 1)}
    print(f"\nEntries: RealTest {len(rt):,}, Python {len(py):,}")
    print(f"  same industry and day {len(same):,}; one day apart {len(near):,}; "
          f"RealTest only {len(rt_only):,}; Python only {len(py_only):,}")
    for label, cases in (("Python only", py_only), ("RealTest only", rt_only)):
        print(f"  {label}, first {SAMPLES}:")
        for j, t in sorted(cases, key=lambda c: c[1])[:SAMPLES]:
            print(f"    {dates[t]} {names[j]:<6} close {price[t, j] * 1000:10.4f}  "
                  f"in trade on Python's side the day before: {bool(result.in_trade[t - 1, j])}")
    gaps = Counter(by_decade(dates[t]) for _, t in py_only)
    print("  Python-only entries by decade:", dict(sorted(gaps.items())))


def compare_exits(result, day, col):
    rt = {(col[r["Symbol"]], day[ymd(r["DateOut"])]) for r in read_csv("trades.csv")
          if r["Strategy"] == "signals" and r["Reason"] == "exit stop"}
    py = {(e["j"], e["t"]) for e in result.state.exits}
    print(f"\nStop exits: RealTest {len(rt):,}, Python {len(py):,}; same industry and day {len(rt & py):,}; "
          f"RealTest only {len(rt - py):,}; Python only {len(py - rt):,}")


def compare_statistics(py_returns, like_rt, dates, mkt, rf, day):
    growth = {}
    for row in read_csv("stats.csv"):
        if row["Strategy"] == "timing":
            growth[day[ymd(row["Date"])]] = float(row["Growth"])
    level = np.array([growth[t] for t in range(len(dates))])
    rt_returns = np.concatenate([[0.0], level[1:] / level[:-1] - 1])
    print("\nStatistics (all through stats.table, no cap):")
    py, mimic, rt = (stats.table(r, dates, mkt, rf) for r in (py_returns, like_rt, rt_returns))
    print(f"  {'':<11} {'Python':>8} {'Python sized':>13} {'RealTest':>9}")
    print(f"  {'':<11} {'':>8} {'like RealTest':>13}")
    for k in ("IRR", "Volatility", "Sharpe", "MDD", "Beta"):
        print(f"  {k:<11} {py[k]:8.4f} {mimic[k]:13.4f} {rt[k]:9.4f}")
    diff = rt_returns - like_rt
    print("  largest daily differences, Python sized like RealTest vs RealTest:")
    for t in np.argsort(-np.abs(diff))[:SAMPLES]:
        print(f"    {dates[t]}  {like_rt[t]:+.5f}  {rt_returns[t]:+.5f}")


def read_csv(name):
    with open(RT_OUT / name, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def ymd(text):
    return int(text.replace("-", ""))


def number(text):
    return np.nan if text.strip() in ("n/a", "") else float(text.replace(",", ""))


def by_decade(yyyymmdd):
    return f"{int(yyyymmdd) // 100000 * 10}s"


if __name__ == "__main__":
    main()
