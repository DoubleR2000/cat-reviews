"""I-073's data: one market's bars as numpy arrays, read only from the dated copies data/rt/d7_2026-12-15/
and data/rt/d7_classes_2026-12-19/ (the asset-class test).

Funds: total-return OHLC (dividends added back in the run by tools/prices.total_return, the stored files never
changed), from the series' clean start (prices.clean_start). `as_traded` and `split_adjusted` give the book's bases.
"""
import importlib.util
import json
import os
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
COPY = HERE.parents[1] / "data" / "rt" / "d7_2026-12-15"
CLASSES = HERE.parents[1] / "data" / "rt" / "d7_classes_2026-12-19"
BILLS = HERE.parents[1] / "data" / "rt" / "d7_bills_2026-12-23" / "DGS3MO.csv"
RSI = HERE.parent / "rsi_powerzones"


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prices = _load_module("tools_prices", HERE.parents[1] / "tools" / "prices.py")
MARKETS = pl.read_csv(RSI / "markets.csv")
SECTORS = pl.read_csv(HERE / "sectors.csv")
COST = {"USD": 0.0005, "EUR": 0.0010, "GBX": 0.0010}       # a side (PLAN.md)
LAST = date(2026, 12, 1)                                   # the last day of every price series on the page
EU_UK = ["L100", "MIDD", "DBXD", "DX2G", "EXW1", "TDT", "LYXIB", "DBXI"]


def _guard():
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")


NO_PRICES = ("Prices are not included. README.md lists every file this study reads. "
             "To run the rule on your own prices: python your_prices.py")


def need(path, what_to_do=NO_PRICES):
    """The path if it is there; otherwise stop with what is missing and what to do."""
    if path.exists():
        return path
    raise SystemExit(f"Missing file: {path}\n{what_to_do}")


def _read(path):
    return (pl.read_csv(need(path), infer_schema_length=0)
            .with_columns(pl.col("date").str.to_date(),
                          *[pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close", "volume", "RealClose")])
            .sort("date"))


def where(ticker):
    """(folder, isin, currency) of a fund in markets.csv or sectors.csv."""
    m = MARKETS.filter(pl.col("ticker") == ticker)
    if m.height:
        return COPY / "rsi", m["isin"][0], m["currency"][0]
    path = next((COPY / "sectors").glob(f"{ticker}_*.csv"), None) or need(COPY / "sectors" / f"{ticker}_<ISIN>.csv")
    return COPY / "sectors", path.stem.split("_", 1)[1], "USD"


def frame(ticker, basis="total_return", clean=True):
    """Daily bars of a fund, from its clean start unless clean=False (the book used every bar from inception).
    basis: total_return | split_adjusted | as_traded."""
    _guard()
    folder, isin, ccy = where(ticker)
    d = _read(folder / f"{ticker}_{isin}.csv")
    if clean:
        d = d.filter(pl.col("date") >= prices.clean_start(d))
    if basis == "split_adjusted":
        return d
    if basis == "as_traded":
        k = pl.col("RealClose") / pl.col("close")
        return d.with_columns([pl.col(c) * k for c in ("open", "high", "low")], close=pl.col("RealClose"))
    return _with_dividends(d, folder / "dividends" / f"{isin}.csv", ccy)


COPY_DAYS = 25               # a dividend is paid at most monthly, so the same amount sooner than this is one payment twice


def on_bars(divs, daily):
    """Each dividend on a day that has a bar. One dated on a day without a bar (a weekend, a holiday, a missing day) moves to
    the next bar, unless the file has the same amount on a bar within COPY_DAYS: then it is a second copy, and is left out."""
    bars = daily.select("date", bar="date").sort("date")
    placed = divs.sort("date").join_asof(bars, on="date", strategy="forward").drop_nulls("bar")
    own = placed.filter(pl.col("date") == pl.col("bar"))
    moved = placed.filter(pl.col("date") != pl.col("bar"))
    copies = (moved.join(own, on="div").filter((pl.col("date_right") - pl.col("date")).dt.total_days().abs() < COPY_DAYS))
    moved = moved.join(copies, on=["date", "div"], how="anti")
    return pl.concat([own, moved]).select("bar", "div").rename({"bar": "date"}).sort("date")


def _with_dividends(daily, path, ccy):
    divs = pl.DataFrame(schema={"date": pl.Date, "div": pl.Float64})
    if path.exists():
        raw = (pl.read_csv(path, schema_overrides={"ex_date": pl.Date, "value": pl.Float64, "currency": pl.String,
                                                     "pay_date": pl.String})
               .filter(pl.col("type") == "div").rename({"ex_date": "date"}))
        if raw.height:
            divs = on_bars(prices.dividends_in_price_units(raw, ccy), daily)
    return prices.total_return(daily, divs)


def class_lists():
    """({class: {year: [tickers]}}, {ticker: fund}) of the asset-class test (copy_classes.py)."""
    found = json.loads((HERE / "fund_lists.json").read_text(encoding="utf-8"))
    return {c: {int(y): names for y, names in by.items()} for c, by in found["lists"].items()}, found["funds"]


def class_frame(fund):
    """Total-return bars of one fund of the asset-class test, from its clean start to the last day of the judged lines."""
    _guard()
    d = _read(CLASSES / f"{fund['ticker']}_{fund['isin']}.csv").filter(pl.col("date") <= LAST)
    d = d.filter(pl.col("date") >= prices.clean_start(d))
    return _with_dividends(d, CLASSES / "dividends" / f"{fund['isin']}.csv", "USD")


def sp500():
    """The S&P 500 price index, daily from 1928 (the file's earlier rows are monthly)."""
    _guard()
    d = (pl.read_csv(need(COPY / "sp500" / "SP500.csv"), infer_schema_length=0)
         .with_columns(pl.col("date").str.to_date(), *[pl.col(c).cast(pl.Float64) for c in ("open", "high", "low", "close")])
         .sort("date").filter(pl.col("date") >= pl.date(1928, 1, 1)))
    return d.with_columns(volume=pl.lit(0.0))


def vix():
    _guard()
    return (pl.read_csv(need(COPY / "vix" / "VIX.csv"), infer_schema_length=0)
            .select(pl.col("date").str.to_date(), vix=pl.col("close").cast(pl.Float64)).sort("date"))


def bill_returns(days):
    """What a 3-month Treasury bill earned from each of `days` (sorted, datetime64) to the next, 0 on the first: the last
    yield known the day before, for the calendar days in between."""
    _guard()
    known = (pl.read_csv(need(BILLS), infer_schema_length=0)
             .select(pl.col("date").str.to_date(), rate=pl.col("value").cast(pl.Float64, strict=False)).drop_nulls().sort("date"))
    return accrued(days, known["date"].to_numpy(), known["rate"].to_numpy())


def accrued(days, quoted, rate):
    """Interest from each day to the next at the last yield (% a year) quoted on or before the first of the two."""
    days, quoted = (np.asarray(x).astype("datetime64[D]") for x in (days, quoted))
    last = np.searchsorted(quoted, days[:-1], side="right") - 1
    return np.r_[0.0, np.asarray(rate)[last] / 100 * np.diff(days).astype(int) / 365]


def arrays(d):
    """{'date', 'open', 'high', 'low', 'close', 'volume'} as numpy arrays."""
    return {"date": d["date"].to_numpy(), **{c: d[c].to_numpy().astype(float)
                                             for c in ("open", "high", "low", "close", "volume")}}


def currency(ticker):
    return where(ticker)[2]
