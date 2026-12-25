"""A reader's own daily price files, read for any study: one CSV per market, named after it, one row per trading day.

Needs Date, Open, High, Low and Close columns, in any order. Where there is an "Adj Close" or "Adjusted Close" column (Yahoo's
have one), all four prices are scaled by it, so dividends count. Other columns are ignored. The files are never changed.
"""
import re
from datetime import date
from pathlib import Path

import polars as pl

DATE_FORMATS = {"YMD": ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"), "DMY": ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"),
                "MDY": ("%m/%d/%Y", "%m-%d-%Y", "%m.%d.%Y")}
PRICES = ("open", "high", "low", "close")
ADJUSTED = ("adjclose", "adjustedclose")
FIRST_DAY = date(1800, 1, 1)                          # 30/11/26 would otherwise be read as the year 26
EMPTY = ("", "null", "nan")


class BadPrices(Exception):
    """A price file that can't be used, with what to change."""


def price_files(folder):
    """The CSV files of a folder, in name order."""
    folder = Path(folder)
    files = sorted(folder.glob("*.csv")) if folder.is_dir() else []
    if not files:
        raise BadPrices(f"no .csv file in {folder.resolve()}. Put one file per market there, named after it: SPY.csv")
    return files


def _columns(path):
    """The file's own column names under plain ones: 'Adj. Close' and 'adj_close' are both adjclose."""
    header = path.read_text(encoding="utf-8-sig", errors="replace").split("\n", 1)[0]
    separator = ";" if ";" in header else ","
    raw = pl.read_csv(path, separator=separator, infer_schema_length=0, encoding="utf8-lossy", truncate_ragged_lines=True)
    names = {re.sub("[^a-z]", "", c.lower()): c for c in raw.columns}
    return raw, names, next((names[c] for c in ADJUSTED if c in names), None)


def adds_dividends(path):
    """Whether the file has an adjusted close; without one, dividends count only if its prices already include them."""
    return _columns(Path(path))[2] is not None


def read_prices(path, order="YMD"):
    """date, open, high, low, close of one file, oldest first, with dividends in when the file has an adjusted close."""
    path = Path(path)
    raw, names, adjusted = _columns(path)
    missing = [c for c in ("date", *PRICES) if c not in names]
    if missing:
        raise BadPrices(f"{path.name}: no {' or '.join(missing)} column. Its columns are: {', '.join(raw.columns)}")
    wanted = {c: names[c] for c in PRICES} | ({"adjusted": adjusted} if adjusted else {})
    text = raw.select(date=pl.col(names["date"]).str.strip_chars().str.slice(0, 10),
                      **{c: pl.col(column).str.strip_chars() for c, column in wanted.items()})
    text = text.filter(pl.col("date").is_not_null() & ~pl.col("close").fill_null("").str.to_lowercase().is_in(EMPTY))
    d = text.select(date=pl.coalesce([pl.col("date").str.to_date(f, strict=False) for f in DATE_FORMATS[order]]),
                    **{c: pl.col(c).cast(pl.Float64, strict=False) for c in wanted})
    d = d.with_columns(pl.when(pl.col("date") >= FIRST_DAY).then("date"),
                       *[pl.when(pl.col(c).is_finite()).then(c) for c in wanted])
    _refuse_unusable(path.name, text, d, order)
    if adjusted:
        d = d.with_columns([pl.col(c) * pl.col("adjusted") / pl.col("close") for c in PRICES]).drop("adjusted")
    return d.sort("date")


def _refuse_unusable(name, text, d, order):
    if d.is_empty():
        raise BadPrices(f"{name}: no rows with a date and a close")
    for column in d.columns:
        bad = text.filter(d[column].is_null())
        if bad.height:
            hint = f" as {order}, with the year in four digits; for other orders use --dates DMY or --dates MDY" if column == "date" else " as a number"
            raise BadPrices(f"{name}: can't read the {column} {bad[column][0]!r}{hint}")
        if column != "date" and (d[column] <= 0).any():
            raise BadPrices(f"{name}: {column} is zero or less on {d.filter(pl.col(column) <= 0)['date'][0]}")
    if d["date"].is_duplicated().any():
        raise BadPrices(f"{name}: {d.filter(pl.col('date').is_duplicated())['date'][0]} appears twice")
