"""Python vs RealTest for I-039, trade by trade: same entry months, same returns before and after costs, one bar held.

    python compare.py      # reads both trade files, writes nothing; exit 1 on any mismatch
"""
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402
from reader import STILL_OPEN  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "outside_month_out"
TOLERANCE = 0.0001                 # 0.01% per trade, before costs
NET_TOLERANCE = 0.0002             # after costs: RealTest rounds to 0.01% and charges half the cost on the exit price


def disagreements(py, rt):
    """Rows where the engines differ, by kind of difference. A trade RealTest closed only because the prices ended is no trade yet."""
    py = py.with_columns(month=pl.col("date").dt.strftime("%Y-%m"))
    rt = rt.filter(~pl.col("Reason").is_in(STILL_OPEN)).with_columns(month=pl.col("DateIn").dt.strftime("%Y-%m"), rt_ret=pl.col("PriceOut") / pl.col("PriceIn") - 1,
                         rt_net=pl.col("PctGain").str.strip_suffix("%").cast(pl.Float64) / 100)
    both = py.join(rt.select("month", "rt_ret", "rt_net", "Bars"), on="month", how="full", coalesce=True)
    apart = lambda a, b: (pl.col(a) - pl.col(b)).abs()
    return both, {"in one engine only": both.filter(pl.col("next_ret").is_null() | pl.col("rt_ret").is_null()),
                  "return before costs": both.filter(apart("next_ret", "rt_ret") > TOLERANCE),
                  "return after costs": both.filter(apart("net", "rt_net") > NET_TOLERANCE),
                  "not held one bar": both.filter(pl.col("Bars") != 1)}


def main():
    py = pl.read_csv(need(OUT / "python_trades.csv"), try_parse_dates=True)
    rt = pl.read_csv(need(OUT / "trades.csv"), try_parse_dates=True)
    both, found = disagreements(py, rt)
    print(f"Python {py.height} trades, RealTest {rt.height}; "
          + "; ".join(f"{kind}: {rows.height}" for kind, rows in found.items()))
    print(f"largest difference before costs {(both['next_ret'] - both['rt_ret']).abs().max():.6%}, "
          f"after costs {(both['net'] - both['rt_net']).abs().max():.4%}")
    for kind, rows in found.items():
        for row in rows.head(10).iter_rows(named=True):
            print(f"  {kind}:", row)
    sys.exit(1 if any(rows.height for rows in found.values()) else 0)


if __name__ == "__main__":
    main()
