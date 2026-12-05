"""Python vs RealTest for I-029, I-033 and I-037, trade by trade: same entry (and exit) dates, same price returns.

    C:\\Python311\\python.exe compare.py      # reads both engines' trade files, writes nothing; exit 1 on any mismatch
"""
import sys
from pathlib import Path

import polars as pl

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "calendar_index_out"
TOLERANCE = 0.0001                 # 0.01 pp per trade
# RealTest strategy -> (Python files, symbol per file or None, Python entry-date column, exit-date column)
PAIRS = {
    "I029_month_end_panic": ({"QQQ": "python_I-029_QQQ.csv", "SPY": "python_I-029_SPY.csv"}, "date", None),
    "I033_fourth_down": ({"QQQ": "python_I-033_QQQ.csv", "SPY": "python_I-033_SPY.csv"}, "date", None),
    "I037_autumn_short": ({"SPX": "python_I-037_autumn.csv"}, "entry", "exit"),
    "I037_year_end_long": ({"SPX": "python_I-037_year_end.csv"}, "entry", "exit"),
}


def python_trades(files, entry_col, exit_col):
    frames = []
    for symbol, name in files.items():
        t = pl.read_csv(OUT / name, try_parse_dates=True)
        frames.append(t.select(pl.lit(symbol).alias("Symbol"), pl.col(entry_col).alias("DateIn"),
                               (pl.col(exit_col) if exit_col else pl.lit(None, pl.Date)).alias("py_out"),
                               pl.col("ret").alias("py_ret")))
    return pl.concat(frames)


def check(strategy, rt, files, entry_col, exit_col):
    r = rt.filter(pl.col("Strategy") == strategy).select(
        "Symbol", "DateIn", "DateOut", rt_ret=pl.col("PriceOut") / pl.col("PriceIn") - 1)
    p = python_trades(files, entry_col, exit_col)
    both = p.join(r, on=["Symbol", "DateIn"], how="full", coalesce=True)
    missing = both.filter(pl.col("py_ret").is_null() | pl.col("rt_ret").is_null())
    off = both.drop_nulls(["py_ret", "rt_ret"]).filter((pl.col("py_ret") - pl.col("rt_ret")).abs() > TOLERANCE)
    exits = both.drop_nulls(["py_out", "DateOut"]).filter(pl.col("py_out") != pl.col("DateOut")) if exit_col else both.clear()
    print(f"{strategy:22} Python {p.height:4}  RealTest {r.height:4}  in one only {missing.height}  "
          f"return off {off.height}  exit date off {exits.height}")
    for row in pl.concat([missing.select("Symbol", "DateIn"), off.select("Symbol", "DateIn"),
                          exits.select("Symbol", "DateIn")]).head(8).iter_rows():
        print("   ", row)
    return missing.height + off.height + exits.height


def main():
    rt = pl.read_csv(OUT / "trades.csv", try_parse_dates=True, infer_schema_length=10000)
    bad = sum(check(s, rt, *spec) for s, spec in PAIRS.items())
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
