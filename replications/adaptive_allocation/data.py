"""I-065 data: the dated copy of the 10 ETFs, as total-return closes in one wide frame (date, then one column each).

Dividends are added back here (tools/prices.py); the copied files are never changed. Each series starts at its
clean start; the frame keeps only the days every fund traded.
"""
import os
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import prices  # noqa: E402

DATA = HERE.parents[1] / "data" / "rt" / "aaa_2026-12-09"


def load(row, cut=None, folder=DATA):
    """Total-return daily bars of one fund, up to `cut` (a date) if given."""
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    d = pl.read_csv(folder / f"{row['ticker']}_{row['isin']}.csv", try_parse_dates=True).sort("date")
    divs = (pl.read_csv(folder / "dividends" / f"{row['isin']}.csv",
                        schema_overrides={"ex_date": pl.Date, "value": pl.Float64, "currency": pl.String})
            .rename({"ex_date": "date"}))
    if cut is not None:
        d, divs = d.filter(pl.col("date") <= cut), divs.filter(pl.col("date") <= cut)
    d = d.filter(pl.col("date") >= prices.clean_start(d))
    return prices.total_return(d, prices.dividends_in_price_units(divs, row["currency"]))


def wide(markets, cut=None, folder=DATA, field="close"):
    """Total-return closes (or opens, highs, lows) of every fund in `markets`, on the days all of them traded."""
    frames = [load(r, cut, folder).select("date", pl.col(field).alias(r["ticker"]))
              for r in markets.iter_rows(named=True)]
    out = frames[0]
    for f in frames[1:]:
        out = out.join(f, on="date", how="inner")
    return out.sort("date")


def monthly(daily):
    """Monthly returns from a frame of daily returns (date, ret)."""
    return (daily.group_by(month=pl.col("date").dt.truncate("1mo"))
            .agg(r=(1 + pl.col("ret")).product() - 1).sort("month"))
