"""Donnelly's autumn window: short from the last close before 16 September to the last close on or before 9 October.

A window counts once it is whole: prices in the 7 days before it starts, prices in its last 7 days, and no trading day
left in it. A file that starts or stops inside a window, or has a hole at either end of it, gives no trade for that year.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from calendar_days import weekday_between  # noqa: E402

AUTUMN = ((9, 16), (10, 9))
YEAR_END = ((10, 10), (12, 31))
NEAR = 7                          # calendar days: the first and last price of a window lie this close to its ends


def window_trades(daily, start, end):
    """Per year: entry = last close before start (month, day), exit = last close on or before end; `ret` is a holder's."""
    d = daily.sort("date").with_row_index("bar")
    dates, closes, rows = d["date"].to_list(), d["close"].to_list(), []
    for year in d["date"].dt.year().unique().sort():
        first, last = date(year, *start), date(year, *end)
        entry, exit_ = _last_before(d, first), _last_before(d, last + timedelta(days=1))
        if entry is None or dates[entry] < first - timedelta(days=NEAR) or dates[exit_] <= last - timedelta(days=NEAR):
            continue
        if weekday_between(dates[-1], last):
            continue
        rows.append({"year": year, "entry": dates[entry], "exit": dates[exit_], "ret": closes[exit_] / closes[entry] - 1,
                     "bars": exit_ - entry})
    return pl.DataFrame(rows, schema={"year": pl.Int32, "entry": pl.Date, "exit": pl.Date, "ret": pl.Float64, "bars": pl.Int64})


def _last_before(d, day):
    """The row of the last price before `day`; None when the file starts later."""
    n = int((d["date"] < day).sum())
    return n - 1 if n else None


def rolling(daily, n):
    """Close n bars later / close - 1, for every start day that has one."""
    return daily.sort("date").select("date", ret=pl.col("close").shift(-n) / pl.col("close") - 1).drop_nulls()


def ordinary_windows(daily, trades):
    """A holder's return over every stretch as long as the median trade, but for the trades' own; and that length."""
    n = int(trades["bars"].median())
    return rolling(daily, n).filter(~pl.col("date").is_in(trades["entry"].to_list())), n
