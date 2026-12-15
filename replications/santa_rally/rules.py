"""I-063 Santa Claus rally: the windows, the closed-day rule and the span-matched baseline, on daily bars.

Bars are a polars frame with `date` and `close` (and `open` where held), one row per trading day, sorted by date.
Hirsch's window (Stock Trader's Almanac, 1972): close of the 6th-last trading day of the year -> close of the
2nd trading day of January. Trading days are the market's own rows.
"""
import re
from datetime import date, timedelta

import polars as pl

WINDOW_BARS = 7
MONTH_CODES = "FGHJKMNQUVXZ"
FIRST_DATA_YEAR = 1959              # Barchart's oldest bars: a 2-digit year 59-99 is the 1900s, 00-58 the 2000s
CLEAR_DAYS = 25                     # delivery month must begin this many days after the window's exit


def drop_closed_days(daily):
    """Remove rows whose close equals the previous close exactly: the market was shut (index vendors print a value)."""
    d = daily.sort("date")
    return d.filter((pl.col("close") != pl.col("close").shift(1)).fill_null(True))


def _row(d, entry, exit_):
    e, x = d.row(entry, named=True), d.row(exit_, named=True)
    return {"entry": e["date"], "exit": x["date"], "ret": x["close"] / e["close"] - 1,
            "bars": exit_ - entry, "span": (x["date"] - e["date"]).days,
            "entry_i": entry, "exit_i": exit_}


def hirsch_windows(daily):
    """One row per year Y that has both its year-end and the 2nd trading day of Y+1."""
    d = daily.sort("date").with_row_index("i")
    years = d["date"].dt.year()
    rows = []
    for y in years.unique().sort().to_list():
        this, nxt = d.filter(years == y), d.filter(years == y + 1)
        if this.height < WINDOW_BARS - 1 or nxt.height < 2:
            continue
        rows.append({"year": y, **_row(d, this["i"][-6], nxt["i"][1])})
    return pl.DataFrame(rows) if rows else pl.DataFrame()


def dated_windows(daily, start=(12, 24), end=(1, 5)):
    """Entry on the first row dated on or after `start` in year Y; exit on the first row on or after `end` in Y+1."""
    d = daily.sort("date").with_row_index("i")
    rows = []
    for y in d["date"].dt.year().unique().sort().to_list():
        a = d.filter(pl.col("date") >= date(y, *start))
        b = d.filter(pl.col("date") >= date(y + 1, *end))
        if a.is_empty() or b.is_empty() or a["date"][0].year != y or b["date"][0].year != y + 1:
            continue
        rows.append({"year": y, **_row(d, a["i"][0], b["i"][0])})
    return pl.DataFrame(rows) if rows else pl.DataFrame()


def per_calendar_day(daily, bars=WINDOW_BARS):
    """Mean return of every `bars`-row window divided by the mean calendar span of those windows."""
    d = daily.sort("date")
    r = d["close"].shift(-bars) / d["close"] - 1
    span = (d["date"].shift(-bars) - d["date"]).dt.total_days()
    keep = r.is_not_null()
    return r.filter(keep).mean() / span.filter(keep).mean()


def yearly_edges(windows, min_markets=5):
    """Mean edge per year over the markets with a window that year; years with fewer markets are dropped."""
    return (windows.group_by("year").agg(pl.col("edge").mean(), markets=pl.len())
            .filter(pl.col("markets") >= min_markets).sort("year"))


def delivery_month(file_name):
    """First day of the delivery month in a Barchart contract file name (root + month code + 2-digit year)."""
    m = re.fullmatch(r"[A-Z0-9]+?([FGHJKMNQUVXZ])(\d\d)\.csv", file_name)
    if not m:
        return None
    yy = int(m.group(2))
    year = yy + (1900 if yy >= FIRST_DATA_YEAR % 100 else 2000)
    return date(year, MONTH_CODES.index(m.group(1)) + 1, 1)


def contract_for(exit_date, delivery_months, clear_days=CLEAR_DAYS):
    """The nearest contract whose delivery month begins at least `clear_days` after the exit (clear of notice and expiry)."""
    ok = [m for m in delivery_months if m >= exit_date + timedelta(days=clear_days)]
    return min(ok) if ok else None


def turn_windows(daily, month, day):
    """Hirsch's window around any year-turn: close of the 6th-last row on or before (Y, month, day) -> close of the
    2nd row after it. turn_windows(d, 12, 31) is hirsch_windows(d); (4, 5) is the UK tax year, (6, 30) Australia's."""
    d = daily.sort("date").with_row_index("i")
    rows = []
    for y in d["date"].dt.year().unique().sort().to_list():
        turn = date(y, month, day)
        before = d.filter((pl.col("date") <= turn) & (pl.col("date") > date(y - 1, month, day)))
        after = d.filter((pl.col("date") > turn) & (pl.col("date") <= date(y + 1, month, day)))
        if before.height < WINDOW_BARS - 1 or after.height < 2 or before["date"][-1] < turn - timedelta(days=10):
            continue
        rows.append({"year": y, **_row(d, before["i"][-6], after["i"][1])})
    return pl.DataFrame(rows) if rows else pl.DataFrame()
