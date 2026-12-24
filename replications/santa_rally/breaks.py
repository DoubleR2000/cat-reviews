"""I-063 Line 1, where it breaks: the worst trades and years (reported, not judged). Prints only.

    python breaks.py

Reads data/rt/santa_out/windows.csv (run.py --live). Net = the window's return after 0.10% round trip.
"""
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "santa_out"
COST = 0.001


def main():
    w = (pl.read_csv(need(OUT / "windows.csv"), try_parse_dates=True).filter(pl.col("line") == "equities")
         .with_columns(net=pl.col("ret") - COST))
    lose, win = w.filter(pl.col("net") < 0), w.filter(pl.col("net") > 0)
    print(f"Trades {w.height}: losers {lose.height}, summing {lose['net'].sum():+.2%}; winners {win.height}, "
          f"summing {win['net'].sum():+.2%}; losers give back {-lose['net'].sum() / win['net'].sum():.0%} of the winners")
    print("Six worst trades:")
    for r in w.sort("net").head(6).iter_rows(named=True):
        print(f"  {r['market']:<13} {r['entry']} -> {r['exit']}  {r['net']:+.2%}")
    y = (w.group_by("year").agg(edge=pl.col("edge").mean(), markets=pl.len()).filter(pl.col("markets") >= 5)
         .sort("edge"))
    neg = y.filter(pl.col("edge") < 0).sort("year")
    print(f"Years below an ordinary week (pooled edge < 0): {neg.height} of {y.height}: "
          + ", ".join(f"{r['year']} {r['edge']:+.2%}" for r in neg.iter_rows(named=True)))
    per = w.group_by("market").agg(n=pl.len(), first=pl.col("year").min(), edge=pl.col("edge").mean(),
                                   up=(pl.col("net") > 0).mean()).sort("edge")
    print("Per country (windows, first year, mean edge, share of trades up):")
    for r in per.iter_rows(named=True):
        print(f"  {r['market']:<13} {r['n']:>3} from {r['first']}  edge {r['edge']:+.2%}  up {r['up']:.0%}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
