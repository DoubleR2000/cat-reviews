"""Copy the book's 10 ETFs out of an ETF price store into a dated folder; the run reads only that copy.

    C:\Python311\python.exe copy_data.py          # says what it would copy, writes nothing
    C:\Python311\python.exe copy_data.py --live   # writes data/rt/aaa_<today>/
    C:\Python311\python.exe copy_data.py wider.csv --live   # the wider list for robustness.py

The store's folder comes from the environment variable ETF_STORE.
Bars: the store's RealTest export (close split-adjusted, RealClose as traded), dates turned to ISO.
Dividends: the store's event records, as-traded amounts, one file per ISIN. The store is only read.
"""
import os
import sys
from datetime import date
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ.get("ETF_STORE", "set ETF_STORE to the price store folder"))
DEST = HERE.parents[1] / "data" / "rt" / f"aaa_{date.today().isoformat()}"


def bars(ticker):
    d = pl.read_csv(STORE / "realtest" / f"{ticker}.csv", schema_overrides={"Date": pl.String})
    return d.select(date=pl.col("Date").str.to_date("%Y%m%d"), open="Open", high="High", low="Low",
                    close="Close", volume="Volume", RealClose="RealClose")


def dividends(isin):
    e = pl.read_csv(STORE / "events" / f"{isin}.csv", infer_schema_length=None)
    return e.filter(pl.col("type") == "dividend")


def main(live, listing="markets.csv"):
    markets = pl.read_csv(HERE / listing)
    for r in markets.iter_rows(named=True):
        b, dv = bars(r["ticker"]), dividends(r["isin"])
        print(f"{r['ticker']:4} {b['date'][0]} -> {b['date'][-1]}  {b.height} bars, {dv.height} dividends")
        if live:
            (DEST / "dividends").mkdir(parents=True, exist_ok=True)
            b.write_csv(DEST / f"{r['ticker']}_{r['isin']}.csv")
            dv.write_csv(DEST / "dividends" / f"{r['isin']}.csv")
    print(f"{'Wrote' if live else 'Would write'} {DEST}")


if __name__ == "__main__":
    lists = [a for a in sys.argv[1:] if a.endswith(".csv")]
    main("--live" in sys.argv[1:], *lists[:1])
