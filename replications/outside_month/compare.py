"""Python vs RealTest for I-039, trade by trade: same entry months, same next-month returns.

    C:\\Python311\\python.exe compare.py      # reads both trade files, writes nothing; exit 1 on any mismatch
"""
import sys
from pathlib import Path

import polars as pl

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "outside_month_out"
TOLERANCE = 0.0001                 # 0.01 pp per trade


def main():
    py = pl.read_csv(OUT / "python_trades.csv", try_parse_dates=True)
    rt = pl.read_csv(OUT / "trades.csv", try_parse_dates=True)
    py = py.with_columns(month=pl.col("date").dt.strftime("%Y-%m"))
    rt = rt.with_columns(month=pl.col("DateIn").dt.strftime("%Y-%m"), rt_ret=pl.col("PriceOut") / pl.col("PriceIn") - 1)
    both = py.join(rt.select("month", "rt_ret", "PriceIn", "Bars"), on="month", how="full", coalesce=True)
    only_one = both.filter(pl.col("next_ret").is_null() | pl.col("rt_ret").is_null())
    off = both.drop_nulls(["next_ret", "rt_ret"]).filter((pl.col("next_ret") - pl.col("rt_ret")).abs() > TOLERANCE)
    print(f"Python {py.height} trades, RealTest {rt.height}; in one only: {only_one.height}; "
          f"return off by > {TOLERANCE:.2%}: {off.height}; RealTest trades held other than 1 bar: "
          f"{rt.filter(pl.col('Bars') != 1).height}")
    print(f"max difference {(both['next_ret'] - both['rt_ret']).abs().max():.6%}")
    for row in only_one.head(10).iter_rows(named=True):
        print("  only one engine:", row)
    sys.exit(1 if only_one.height or off.height else 0)


if __name__ == "__main__":
    main()
