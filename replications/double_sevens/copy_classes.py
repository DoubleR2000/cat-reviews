"""Choose the funds of the asset-class test and copy their prices into a dated folder. Reads the store, never writes it.

    python copy_classes.py          # lists the funds, writes nothing
    python copy_classes.py --live   # writes data/rt/d7_classes_2026-12-19/ and its SHA256SUMS.txt

The list of each year holds the 30 most traded US-listed funds of a class by the year before (median dollars a day, at
least 120 trading days), so it never uses what happened later. Left out: leveraged, inverse, option-income, crypto and
cash-like funds. Miners' funds are shares, never commodities. Where the store is: ETF_STORE, as in copy_data.py.
"""
import csv
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import polars as pl

from copy_data import HERE, STORE, US_MICS, dividend_rows, export_rows, write_csv

OUT = HERE.parents[1] / "data" / "rt" / "d7_classes_2026-12-19"
A_CLASS, YEARS, MIN_DAYS = 30, range(2008, 2027), 120
CLASSES = {"Equity": "Equity", "Bond": "Bond", "Fixed Income": "Bond", "Commodity": "Commodity", "Commodities": "Commodity"}
MINERS = re.compile("gold miners|silver miners", re.I)
NOT_PLAIN = re.compile(
    r"bitcoin|ethereum|ether\b|crypto|solana|xrp|staking|doge|\b(double|ultra|ultrapro|2x|3x|-1x|1\.5x|bull|bear|inverse|"
    r"short (s&p|qqq|dow|russell|msci|20))\b|daily .*(long|short)|leveraged|option|covered|buywrite|premium income|"
    r"target income|enhanced income|high income etf|yieldmax|buffer|yieldboost|0dte|tanker|gold miners|silver miners", re.I)
CASH = re.compile(
    r"0-3 month|1-3 month|0-1 year|t-bill|ultra-?short|ultra short|box etf|floating rate (treasury|bond|note)|"
    r"short maturity|enhanced short|clo etf|aaa clo|money market|3 month|6 month|short duration income|treasury bill", re.I)
BILLS = {"ticker": "SHV", "isin": "US4642886794", "class": "Bills", "start": "2007-01-11"}


def _rows(name):
    with open(STORE / "master" / name, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def _is_plain(name, cls):
    if cls == "Equity":
        return not NOT_PLAIN.search(MINERS.sub("", name))
    return not (NOT_PLAIN.search(name) or (cls == "Bond" and CASH.search(name)))


def _dollars_by_year(path):
    d = pl.read_csv(path, columns=["date", "close", "volume"], schema_overrides={"close": pl.Float64, "volume": pl.Float64})
    by = (d.with_columns(year=pl.col("date").str.slice(0, 4).cast(pl.Int32), usd=pl.col("close") * pl.col("volume").fill_null(0))
          .group_by("year").agg(pl.col("usd").median(), days=pl.len()))
    return {y: usd for y, usd, days in by.iter_rows() if days >= MIN_DAYS and usd}, d["date"][0]


def candidate(listing, funds):
    """The fund behind a US listing with its dollars a day by year, or None when it is not a plain fund of a class."""
    fund, bars = funds.get(listing["isin"]), STORE / "bars" / f"{listing['isin']}.{listing['mic']}.csv"
    if not fund or listing["mic"] not in US_MICS or listing["currency"] != "USD" or fund["asset_class"] not in CLASSES:
        return None
    cls = CLASSES[fund["asset_class"]]
    if "true" in (fund["is_leveraged"], fund["is_inverse"]) or not _is_plain(fund["name"], cls):
        return None
    if not bars.exists() or not (STORE / "realtest" / f"{listing['ticker']}.csv").exists():
        return None
    dollars, start = _dollars_by_year(bars)
    return {"ticker": listing["ticker"], "isin": listing["isin"], "class": cls, "start": start, "dollars": dollars}


def choose():
    """({class: {year: [tickers]}}, {ticker: fund}) for every year of the test."""
    funds = {r["isin"]: r for r in _rows("etf_master.csv")}
    with ThreadPoolExecutor(16) as pool:
        found = {f["isin"]: f for f in pool.map(lambda r: candidate(r, funds), _rows("etf_listings.csv")) if f}
    lists = {}
    for cls in ("Equity", "Bond", "Commodity"):
        of_class = [f for f in found.values() if f["class"] == cls]
        lists[cls] = {y: [f["ticker"] for f in sorted((f for f in of_class if y - 1 in f["dollars"]),
                                                      key=lambda f: -f["dollars"][y - 1])[:A_CLASS]] for y in YEARS}
    used = {t for by_year in lists.values() for names in by_year.values() for t in names}
    keep = ("ticker", "isin", "class", "start")
    return lists, {f["ticker"]: {k: f[k] for k in keep} for f in found.values() if f["ticker"] in used} | {"SHV": BILLS}


def copy(lists, funds):
    (OUT / "dividends").mkdir(parents=True)
    for f in funds.values():
        write_csv(OUT / f"{f['ticker']}_{f['isin']}.csv", ["date", "open", "high", "low", "close", "volume", "RealClose"],
                  export_rows(f["ticker"], f["start"]))
        write_csv(OUT / "dividends" / f"{f['isin']}.csv", ["type", "ex_date", "pay_date", "value", "currency", "source", "asof"],
                  (r for r in dividend_rows(f["isin"]) if r[4] == "USD"))
    (HERE / "fund_lists.json").write_text(json.dumps({"lists": lists, "funds": funds}, indent=1) + "\n")
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    (OUT / "SHA256SUMS.txt").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT).as_posix()}\n" for p in files))
    return len(files)


def main(live):
    lists, funds = choose()
    for cls, by_year in lists.items():
        print(cls, "funds a year:", {y: len(names) for y, names in by_year.items()}, "different funds:",
              len({t for names in by_year.values() for t in names}))
    if not live:
        print("nothing written (add --live)")
        return
    if OUT.exists():
        raise SystemExit(f"{OUT} exists: a dated copy is never overwritten")
    print("wrote", copy(lists, funds), "files to", OUT)


if __name__ == "__main__":
    main("--live" in sys.argv)
