"""I-063 Line 1, Python vs RealTest, trade by trade: same entry and exit dates, same price return. Exit 0 = agree.

    python compare.py

Reads data/rt/santa_out/windows.csv (run.py --live) and rt_trades.csv (RealTest -import -test rt/santa.rts).
A "no" prints the unmatched trades and exits 1.
"""
import os
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "santa_out"
RETURN_TOLERANCE = 1e-4                          # RealTest prints prices to 4 decimals


def main():
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    py = (pl.read_csv(need(OUT / "windows.csv"), try_parse_dates=True).filter(pl.col("line") == "equities")
          .select(symbol=pl.col("market").str.replace_all(" ", "_"), entry="entry", exit="exit", py_ret="ret"))
    rt = (pl.read_csv(need(OUT / "rt_trades.csv"), try_parse_dates=True)
          .select(symbol="Symbol", entry="DateIn", exit_rt="DateOut", rt_ret=pl.col("PriceOut") / pl.col("PriceIn") - 1))
    both = py.join(rt, on=["symbol", "entry"], how="full", coalesce=True)
    only = both.filter(pl.col("py_ret").is_null() | pl.col("rt_ret").is_null())
    exit_diff = both.filter(pl.col("exit").is_not_null() & pl.col("exit_rt").is_not_null() & (pl.col("exit") != pl.col("exit_rt")))
    ret_diff = both.filter((pl.col("py_ret") - pl.col("rt_ret")).abs() > RETURN_TOLERANCE)
    print(f"Python {py.height} trades, RealTest {rt.height}; in one only {only.height}; exit date differs "
          f"{exit_diff.height}; return differs by more than {RETURN_TOLERANCE} {ret_diff.height}")
    for name, frame in (("in one only", only), ("exit differs", exit_diff), ("return differs", ret_diff)):
        for r in frame.head(20).iter_rows(named=True):
            print(f"  {name}: {r}")
    ok = only.height == exit_diff.height == ret_diff.height == 0
    print("AGREE" if ok else "DISAGREE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
