"""I-065, before the verdict lines: what the book's years we share (2007-06 -> 2014-12) say about the spread.

    C:\\Python311\\python.exe insample.py      # prints only; writes nothing

Everything after 2014-12-31 is cut away BEFORE anything is computed, so the judged years (2015 on) stay unseen.
It measures (1) the volatility ratio that scales the equal-weight baseline to the strategy, and (2) the spread of
the monthly return difference, for the power line in PLAN.md. It also lists each fund's largest daily moves, which
the standard asks to be explained before the run.
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import perf  # noqa: E402
import rules  # noqa: E402
from data import monthly, wide  # noqa: E402

CUT = date(2014, 12, 31)
START = date(2007, 6, 1)
COST = 0.001                               # as PLAN.md had it when the 0.6159 scale was set


def main():
    markets = pl.read_csv(HERE / "markets.csv")
    closes = wide(markets, cut=CUT)
    print(f"Common history {closes['date'][0]} -> {closes['date'][-1]} ({closes.height} days)")
    for t in rules.assets(closes):
        r = closes[t].pct_change().drop_nulls().abs()
        print(f"  {t}: largest daily moves {', '.join(f'{x:.1%}' for x in r.sort(descending=True).head(3))}")
    aaa = rules.backtest(closes, rules.schedule(closes, 5, 126, 60, "min_variance"), COST)
    ew = rules.backtest(closes, {d: {a: 0.1 for a in rules.assets(closes)} for d in rules.signal_dates(closes["date"])},
                        COST)
    a, e = (perf.between(x, START, date(2015, 1, 1)) for x in (aaa, ew))
    sa, se = perf.stats(a), perf.stats(e)
    for name, s in (("AAA (35.7)", sa), ("Equal weight", se)):
        print(f"{name:13} CAGR {s['cagr']:.1%}  vol {s['vol']:.1%}  Sharpe {s['sharpe']:.2f}  max DD {s['max_dd']:.1%}")
    ratio = sa["vol"] / se["vol"]
    diff = monthly(a)["r"].to_numpy() - ratio * monthly(e)["r"].to_numpy()
    print(f"Volatility ratio AAA / EW: {ratio:.4f}")
    print(f"Monthly difference: {len(diff)} months, mean {diff.mean():.4%}, sd {diff.std(ddof=1):.4%}, "
          f"t {diff.mean() / diff.std(ddof=1) * np.sqrt(len(diff)):.2f}")


if __name__ == "__main__":
    main()
