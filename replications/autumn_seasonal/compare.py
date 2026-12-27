"""Python vs RealTest for I-037, trade by trade: same entry and exit days, same returns before and after costs.

    python compare.py      # reads both engines' trade files, writes nothing; exit 1 on any mismatch
"""
import sys
from pathlib import Path

import polars as pl

from run import saved

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from reader import STILL_OPEN  # noqa: E402

TOLERANCE = 0.0001                 # 0.01% per trade, before costs
NET_TOLERANCE = 0.0002             # after costs: RealTest rounds to 0.01% and charges half the cost on the exit price
STRATEGIES = {"autumn_short": ("python_autumn.csv", -1), "year_end_long": ("python_year_end.csv", 1)}


def disagreements(py, rt, side):
    """Rows where the engines differ, by kind. A trade RealTest closed only because the prices ended is no trade yet."""
    rt = rt.filter(~pl.col("Reason").is_in(STILL_OPEN)).select(
        entry="DateIn", rt_exit="DateOut", rt_ret=pl.col("PriceOut") / pl.col("PriceIn") - 1,
        rt_net=pl.col("PctGain").str.strip_suffix("%").cast(pl.Float64) / 100, side=pl.col("Side"))
    both = py.join(rt, on="entry", how="full", coalesce=True)
    apart = lambda a, b: (pl.col(a) - pl.col(b)).abs()  # noqa: E731
    return both, {"in one engine only": both.filter(pl.col("ret").is_null() | pl.col("rt_ret").is_null()),
                  "exit day": both.filter(pl.col("exit") != pl.col("rt_exit")),
                  "side": both.filter(pl.col("side") != ("Short" if side < 0 else "Long")),
                  "return before costs": both.filter(apart("ret", "rt_ret") > TOLERANCE),
                  "return after costs": both.filter(apart("net", "rt_net") > NET_TOLERANCE)}


def main():
    rt, bad = saved("trades.csv"), 0
    for strategy, (name, side) in STRATEGIES.items():
        py = saved(name)
        both, found = disagreements(py, rt.filter(pl.col("Strategy") == strategy), side)
        print(f"{strategy}: Python {py.height} trades; " + "; ".join(f"{kind}: {rows.height}" for kind, rows in found.items()))
        print(f"  largest difference before costs {(both['ret'] - both['rt_ret']).abs().max():.6%}, "
              f"after costs {(both['net'] - both['rt_net']).abs().max():.4%}")
        for kind, rows in found.items():
            for row in rows.head(10).iter_rows(named=True):
                print(f"  {kind}:", row)
        bad += sum(rows.height for rows in found.values())
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
