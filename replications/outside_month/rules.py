"""Altucher, Trade Like a Hedge Fund (2004), T12 "The Outside Month" (ideas register I-039).

An outside month has a high strictly above the prior month's high and a low strictly below its low.
The trade buys at that month's close and sells at the next month's close.
"""
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from calendar_days import weekdays_left_in_month  # noqa: E402

LATEST_FIRST_DAY = 4               # a month can open this late (1 January on a Friday); later, its start is missing


def whole_months(daily):
    """The daily bars without a first month whose start is missing, or a last month still in progress."""
    month, first, last = pl.col("date").dt.truncate("1mo"), daily["date"].min(), daily["date"].max()
    if first.day > LATEST_FIRST_DAY:
        daily = daily.filter(month > first.replace(day=1))
    if weekdays_left_in_month(last):
        daily = daily.filter(month < last.replace(day=1))
    return daily


def months(daily):
    """Calendar-month bars from daily date/open/high/low/close, with the outside flag and next month's return."""
    return (daily.sort("date")
            .group_by_dynamic("date", every="1mo")
            .agg(pl.col("open").first(), pl.col("high").max(), pl.col("low").min(), pl.col("close").last())
            .with_columns(outside=((pl.col("high") > pl.col("high").shift(1))
                                   & (pl.col("low") < pl.col("low").shift(1))).fill_null(False),
                          next_ret=pl.col("close").shift(-1) / pl.col("close") - 1))


def cases(month_bars, cost):
    """One row per outside month that has a next month; `net` is its next-month return less the round-trip cost."""
    return (month_bars.filter(pl.col("outside") & pl.col("next_ret").is_not_null())
            .with_columns(net=pl.col("next_ret") - cost))
