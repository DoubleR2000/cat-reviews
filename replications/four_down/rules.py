"""Altucher's "All Good Things Come in Fours": buy a close after four straight down closes, sell at the next close.

Two readings of it. `fourth_only`: the 4th down close and no later one of the same run. `four_or_more`: the 4th and every
further down close of the run. A close equal to the one before is not a down close, so it ends a run.
"""
import polars as pl

FOURTH_ONLY, FOUR_OR_MORE = "fourth_only", "four_or_more"
READINGS = (FOURTH_ONLY, FOUR_OR_MORE)


def signals(daily):
    """The daily bars, oldest first, with one true/false column for each reading. `fourth_only` needs to see the run begin, so a
    file that opens in the middle of one gives no such signal there."""
    down = pl.col("close") < pl.col("close").shift(1)
    four = pl.all_horizontal([down.shift(k) for k in range(4)])
    began = pl.col("close").shift(4) >= pl.col("close").shift(5)
    return daily.sort("date").with_columns((four & began).fill_null(False).alias(FOURTH_ONLY), four.fill_null(False).alias(FOUR_OR_MORE))


def every_day(daily):
    """Every close held to the next one, with both readings' signals beside it: the trades and their baseline."""
    return signals(daily).with_columns(entry="date", exit=pl.col("date").shift(-1), ret=pl.col("close").shift(-1) / pl.col("close") - 1
                                       ).filter(pl.col("ret").is_not_null())


def trades(daily, reading):
    """The reading's finished trades. A signal on the last day of the file has no next close yet, so it is left out."""
    return every_day(daily).filter(reading).select("entry", "exit", "ret")
