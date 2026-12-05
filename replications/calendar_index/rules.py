"""Three index trades from the ideas register, on daily date/open/close bars sorted by date.

I-029 (Altucher T12b): buy at the close of a month's last trading day if it fell at least 1%; sell at the next open.
I-033 (Altucher T17): buy at the close of the 4th straight down close (not the 5th); sell at the next close.
I-037 (Donnelly ch. 12): the window from the last close before 16 Sep to the last close on or before 9 Oct.
"""
from datetime import date

import polars as pl

_RET = pl.col("close") / pl.col("close").shift(1) - 1


def month_end_panic(daily, drop, cost):
    """Last trading day of each month closing `drop` or worse; `ret` = next open / close - 1."""
    d = daily.with_columns(day_ret=_RET, ret=pl.col("open").shift(-1) / pl.col("close") - 1,
                           last_day=pl.col("date").dt.month() != pl.col("date").shift(-1).dt.month())
    return (d.filter(pl.col("last_day") & (pl.col("day_ret") <= drop) & pl.col("ret").is_not_null())
            .select("date", "day_ret", "ret", net=pl.col("ret") - cost))


def overnight(daily):
    """Every close -> next open."""
    return daily.select("date", ret=pl.col("open").shift(-1) / pl.col("close") - 1).drop_nulls()


def fourth_down(daily, cost):
    """The exact 4th straight down close; `ret` = next close / close - 1."""
    down = (_RET < 0).fill_null(False)
    signal = down & down.shift(1) & down.shift(2) & down.shift(3) & ~down.shift(4).fill_null(False)
    d = daily.with_columns(signal=signal.fill_null(False), ret=pl.col("close").shift(-1) / pl.col("close") - 1)
    return d.filter(pl.col("signal") & pl.col("ret").is_not_null()).select("date", "ret", net=pl.col("ret") - cost)


def rolling(daily, n):
    """Close n bars later / close - 1, for every start day."""
    return daily.select("date", ret=pl.col("close").shift(-n) / pl.col("close") - 1)


def window_trades(daily, start, end):
    """Per year: entry = last close before start (month, day); exit = last close on or before end."""
    rows = []
    d = daily.with_row_index("bar")
    for year in d["date"].dt.year().unique().sort():
        before = d.filter(pl.col("date") < date(year, *start))
        upto = d.filter(pl.col("date") <= date(year, *end))
        if before.is_empty() or upto["date"].max() < date(year, *start):
            continue
        entry, exit_ = before.row(-1, named=True), upto.row(-1, named=True)
        rows.append({"year": year, "entry": entry["date"], "exit": exit_["date"],
                     "ret": exit_["close"] / entry["close"] - 1, "bars": exit_["bar"] - entry["bar"]})
    return pl.DataFrame(rows)
