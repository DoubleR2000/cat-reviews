"""Python vs RealTest for I-073, trade by trade: same entry and exit dates, same prices (next-open fills).

    python compare.py --live             # writes RealTest's input CSVs to data/rt/d7_rt/ (derived, rebuildable)
    RealTest.exe -define us_funds -import -test "<full path>/rt/double_sevens.rts"   (README.md has the whole line)
    python compare.py                    # compares, writes nothing

Funds: SPY, the 47 US ETFs of markets.csv and the 24 of sectors.csv, every trade from the 200-day average's start.
With --classes, the same for the 170 funds of the asset-class test (data/rt/d7_rt_classes/, -define class_funds).
Prints every trade the two engines don't share. They part in three places: when a close is both the 7-day low and
the 7-day high (a price unchanged for a week), RealTest sells and buys back at the same open and engine.run waits; on days when
a fund didn't trade (volume 0, four equal prices), where RealTest, filling at the open, waits for the next one (AllowNoVolume); and on one trade in SHY, on two closes 0.00004 apart, which we can't explain.
"""
import sys
from pathlib import Path

import numpy as np
import polars as pl

import data
import engine as eng
from run import dates, trend_on

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "data" / "rt"
CLASSES = "--classes" in sys.argv
IN = ROOT / ("d7_rt_classes" if CLASSES else "d7_rt")
OUT = HERE / "rt" / f"double_sevens_trades_{'classes' if CLASSES else 'us'}.csv"
STILL_OPEN = ("end of test", "end of data", "open position")            # Python leaves these trades out
NO_LIST = "RealTest writes it: import and test rt/double_sevens.rts there first, with the -define switch in README.md."


def tickers():
    if CLASSES:
        return [t for t in data.class_lists()[1] if t != "SHV"]          # a bill fund, never traded
    return data.MARKETS.filter(pl.col("currency") == "USD")["ticker"].to_list() + data.SECTORS["ticker"].to_list()


def frame(tk):
    return data.class_frame(data.class_lists()[1][tk]) if CLASSES else data.frame(tk)


def write_inputs():
    names = tickers()
    IN.mkdir(parents=True, exist_ok=True)
    for tk in names:
        d = frame(tk)
        d.select(pl.col("date").dt.strftime("%Y-%m-%d").alias("Date"), Open="open", High="high", Low="low",
                 Close="close", Volume="volume").write_csv(IN / f"{tk}.csv")
    print(f"wrote {len(names)} CSVs to {IN}")


def python_trades(a, start=None):
    """Every closed trade on these bars: fill dates, gross return, and the two fill prices. With `start`, the first day a trade
    can be entered, as in our RealTest runs: nothing open before it, and the evening before's signal acted on."""
    ds = dates(a).astype(str)
    trend = trend_on(a) if start is None else trend_on(a) & np.r_[ds[1:] >= str(start), False]
    t = [(i, j) for i, j in eng.trades(a["close"], trend) if j + 1 < len(a["open"])]
    return pl.DataFrame({"DateIn": [ds[i + 1] for i, _ in t], "DateOut": [ds[j + 1] for _, j in t],
                         "py": [a["open"][j + 1] / a["open"][i + 1] - 1 for i, j in t],
                         "pin": [a["open"][i + 1] for i, _ in t], "pout": [a["open"][j + 1] for _, j in t]},
                        schema={"DateIn": pl.String, "DateOut": pl.String, "py": pl.Float64, "pin": pl.Float64, "pout": pl.Float64})


def realtest_trades(path):
    """The rule's closed trades in RealTest's list (dates as yyyy-MM-dd, as the script asks for)."""
    return (pl.read_csv(path, infer_schema_length=0)
            .filter((pl.col("Strategy") == "double_sevens") & ~pl.col("Reason").is_in(STILL_OPEN)))


def side_by_side(py, rt, symbol):
    return py.join(rt.filter(pl.col("Symbol") == symbol).drop("Symbol"), on=["DateIn", "DateOut"], how="full", coalesce=True)


def _same(py, printed):
    """Python's price equals RealTest's printed one to the decimals RealTest printed (half a last digit, plus one part in a million)."""
    s = pl.col(printed)
    decimals = s.str.split(".").list.get(1, null_on_oob=True).str.len_chars().fill_null(0)
    half = pl.lit(0.5) * pl.lit(10.0).pow(-decimals.cast(pl.Float64))
    return (py - s.cast(pl.Float64)).abs() <= half + py.abs() * 1e-6


def _input_arrays(tk):
    d = pl.read_csv(IN / f"{tk}.csv")
    return {"date": d["Date"].str.to_date().to_numpy(), **{c.lower(): d[c].to_numpy() for c in ("Open", "High", "Low", "Close")}}


def unshared(j):
    """The first trades only one engine has, one plain line each (a table's borders can't be written to every Windows file)."""
    alone = j.filter(pl.col("py").is_null() | pl.col("PriceIn").is_null()).head(4)
    return [f"    {'only RealTest' if r['py'] is None else 'only Python'}: in {r['DateIn']}, out {r['DateOut']}" for r in alone.to_dicts()]


def compare():
    rt = realtest_trades(data.need(OUT, NO_LIST)).select("Symbol", "DateIn", "DateOut", "PriceIn", "PriceOut")
    total = only_py = only_rt = apart = 0
    for tk in tickers():
        j = side_by_side(python_trades(_input_arrays(tk)), rt, tk)
        both = j.filter(pl.col("py").is_not_null() & pl.col("PriceIn").is_not_null())
        diff = both.filter(~(_same(pl.col("pin"), "PriceIn") & _same(pl.col("pout"), "PriceOut")))
        op, orr = j["PriceIn"].null_count(), j["py"].null_count()
        total, only_py, only_rt, apart = total + both.height, only_py + op, only_rt + orr, apart + diff.height
        if op or orr or diff.height:
            print(f"  {tk}: {both.height} matched, {op} only in Python, {orr} only in RealTest, {diff.height} prices apart")
            for line in unshared(j):
                print(line)
    print(f"matched {total} trades; only Python {only_py}; only RealTest {only_rt}; prices apart {apart}")


if __name__ == "__main__":
    write_inputs() if "--live" in sys.argv else compare()
