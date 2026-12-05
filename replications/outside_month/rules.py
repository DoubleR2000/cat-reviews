"""Altucher, Trade Like a Hedge Fund (2004), T12 "The Outside Month" (ideas register I-039).

An outside month has a high strictly above the prior month's high and a low strictly below its low.
The trade buys at that month's close and sells at the next month's close.
"""
import polars as pl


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
