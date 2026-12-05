"""Python vs RealTest for I-041, trade by trade: same entry, add and exit dates, same trade returns.

    C:\\Python311\\python.exe compare.py      # reads both engines' trade files, writes nothing; exit 1 on any mismatch

RealTest runs each unit as its own strategy (u1 = first unit, u2 = second); a Python trade is rebuilt from
them: u1 on its entry date, u2 on its add date, both out on the exit date, return = the units' average.
"""
import sys
from datetime import timedelta
from pathlib import Path

import polars as pl

from rules import with_indicators
from run import MARKETS

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "rsi_out"
BARS = Path(__file__).resolve().parents[2] / "data" / "rt" / "rsi_2026-12-05" / "rt"
TOLERANCE = 0.0001                 # 0.01 pp per trade (RealTest prints prices to 4 decimals)
TIE = 0.001                        # RSI(4) this close to the exit line on Python's exit day: the engines' rounding decides
RULES = {"30_25": "30", "25_20": "25"}


def realtest(rt, rule, unit):
    return (rt.filter(pl.col("Strategy") == f"u{unit}_{RULES[rule]}")
            .select("Symbol", "DateIn", "DateOut", ret=pl.col("PriceOut") / pl.col("PriceIn") - 1))


def check(rt, ticker, rule):
    py = pl.read_csv(OUT / f"python_{ticker}_{rule}.csv", try_parse_dates=True).with_columns(Symbol=pl.lit(ticker))
    bars = with_indicators(pl.read_csv(BARS / f"{ticker}.csv", try_parse_dates=True))
    last = bars["date"][-1]
    tie_days = bars.filter((pl.col("rsi") - 55).abs() < TIE)["date"].to_list()
    tied = py.filter(pl.col("exit").is_in(tie_days))       # set aside on both sides, and counted
    skip1, skip2 = tied["entry"].to_list(), tied["added"].drop_nulls().to_list()
    py = py.filter(~pl.col("exit").is_in(tie_days))
    # A trade RealTest still holds on the last bar: Python leaves open trades out by rule. A real sale on the
    # last bar (Python has it) stays in.
    if py.filter(pl.col("exit") == last).height:
        last = last + timedelta(days=1)
    u1 = realtest(rt, rule, 1).filter((pl.col("Symbol") == ticker) & (pl.col("DateOut") < last)
                                      & ~pl.col("DateIn").is_in(skip1))
    u2 = realtest(rt, rule, 2).filter((pl.col("Symbol") == ticker) & (pl.col("DateOut") < last)
                                      & ~pl.col("DateIn").is_in(skip2))
    one = py.join(u1, left_on=["Symbol", "entry"], right_on=["Symbol", "DateIn"], how="full", coalesce=True)
    one = one.filter(pl.col("DateOut").is_null() | pl.col("exit").is_null() | (pl.col("DateOut") <= pl.col("exit")))
    missing = one.filter(pl.col("ret").is_null() | pl.col("ret_right").is_null())
    two = py.filter(pl.col("added").is_not_null()).join(
        u2.rename({"ret": "ret2", "DateOut": "out2"}), left_on=["Symbol", "added"], right_on=["Symbol", "DateIn"],
        how="full", coalesce=True)
    missing2 = two.filter(pl.col("ret").is_null() | pl.col("ret2").is_null())
    both = (py.join(u1.rename({"ret": "r1", "DateOut": "out1"}), left_on=["Symbol", "entry"],
                    right_on=["Symbol", "DateIn"], how="inner")
            .join(u2.rename({"ret": "r2", "DateOut": "out2"}), left_on=["Symbol", "added"],
                  right_on=["Symbol", "DateIn"], how="left")
            .with_columns(rt_ret=pl.when(pl.col("r2").is_null()).then(pl.col("r1"))
                          .otherwise((pl.col("r1") + pl.col("r2")) / 2)))
    exits = both.filter((pl.col("out1") != pl.col("exit")) | (pl.col("out2").is_not_null() & (pl.col("out2") != pl.col("exit"))))
    off = both.filter((pl.col("ret") - pl.col("rt_ret")).abs() > TOLERANCE)
    bad = missing.height + missing2.height + exits.height + off.height
    print(f"{ticker:5} {rule}  RSI ties set aside {tied.height}  Python {py.height:4}  RealTest u1 {u1.height:4} u2 {u2.height:4}  "
          f"entry in one only {missing.height}  add in one only {missing2.height}  exit off {exits.height}  "
          f"return off {off.height}")
    for row in pl.concat([missing.select("entry"), missing2.select(pl.col("added").alias("entry")),
                          exits.select("entry"), off.select("entry")]).head(6).iter_rows():
        print("   ", row)
    return bad


def main():
    rt = pl.read_csv(OUT / "trades.csv", try_parse_dates=True, infer_schema_length=10000)
    bad = sum(check(rt, ticker, rule) for ticker in MARKETS["ticker"] for rule in RULES)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
