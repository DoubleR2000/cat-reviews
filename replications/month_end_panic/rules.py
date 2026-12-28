"""Altucher's "The End of the Month Panic": buy the close of a month's last trading day after a fall of 1% or more that day, sell at
the next open.

Two readings of the fall. `from_close`: from the close of the day before. `from_open`: from that same day's open.
"""
import polars as pl

FROM_CLOSE, FROM_OPEN = "from_close", "from_open"
READINGS = (FROM_CLOSE, FROM_OPEN)
FALL = 0.01
ROUNDING = 1e-6                                  # a fall of exactly 1%, say 99.00 to 98.01, can come out a hair short of it


def fell(reading, fall=FALL):
    """Did the day fall at least this much, on this reading?"""
    return pl.col(f"move_{reading}") <= -fall + ROUNDING


def moves(daily):
    """The daily bars, oldest first, with each day's move on both readings, and whether the next bar is in another month. The file's
    last day has no next bar, so it is never taken for a month's last day."""
    month = pl.col("date").dt.truncate("1mo")
    return daily.sort("date").with_columns(move_from_close=pl.col("close") / pl.col("close").shift(1) - 1, move_from_open=pl.col("close") / pl.col("open") - 1,
                                           month_end=(month != month.shift(-1)).fill_null(False))


def signals(daily, fall=FALL):
    """The daily bars with one true/false column for each reading."""
    return moves(daily).with_columns([(pl.col("month_end") & fell(r, fall)).fill_null(False).alias(r) for r in READINGS])


def every_night(daily, fall=FALL):
    """Every close held to the next open, with both readings' signals beside it: the trades and their baseline."""
    return signals(daily, fall).with_columns(entry="date", exit=pl.col("date").shift(-1), ret=pl.col("open").shift(-1) / pl.col("close") - 1
                                             ).filter(pl.col("ret").is_not_null())


def trades(daily, reading):
    """The reading's finished trades."""
    return every_night(daily).filter(reading).select("entry", "exit", "ret")
