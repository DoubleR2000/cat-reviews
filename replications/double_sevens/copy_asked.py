"""Build the four price files asked.py reads, with a sha256 of each. Our own copying tool: it reads the sources, never writes them.

    python copy_asked.py          # says what it would write, writes nothing
    python copy_asked.py --live   # writes data/rt/d7_asked_2026-12-28/

The sources come from four environment variables: SP_FUTURES (one CSV per S&P 500 futures contract, 1982 to 2002), ES_5MIN (5-minute
prices of the later E-mini contracts, and rolls.csv), FX_DAILY (one CSV per currency pair) and US_SHARES (one CSV per share).
"""
import datetime as dt
import hashlib
import os
import sys
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "rt" / "d7_asked_2026-12-28"
PAIRS = ("EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD")
NEAR_CLOSE = {"min30": "15:25", "min10": "15:45", "min5": "15:50", "at_close": "15:55"}      # the 5-minute bar that ends then
LEAVE = 8                                       # calendar days before a contract's last day on which the next one takes over


def source(name):
    return Path(os.environ.get(name, f"set {name}"))


def day(name="date"):
    return pl.col(name).str.to_date()


def futures():
    """Each day's return of the nearest contract. Both prices of a return come from the same contract, so changing contract adds nothing."""
    contracts = [pl.read_csv(p, columns=["date", "close"], schema_overrides={"close": pl.Float64}).with_columns(day()).sort("date")
                 for p in source("SP_FUTURES").glob("SP[HMUZ]*.csv")]
    contracts.sort(key=lambda d: d["date"][-1])
    out, done = [], dt.date(1900, 1, 1)
    for k, d in enumerate(contracts):
        end = d["date"][-1] - dt.timedelta(days=0 if k == len(contracts) - 1 else LEAVE)
        out.append(d.select("date", ret=pl.col("close") / pl.col("close").shift(1) - 1).drop_nulls()
                   .filter((pl.col("date") > done) & (pl.col("date") <= end)))
        done = end
    return pl.concat(out)


def near_close():
    """The E-mini future 30, 10 and 5 minutes before New York's close, and at it."""
    rolls = pl.read_csv(source("ES_5MIN") / "rolls.csv").with_columns(day("switch_date")).sort("switch_date")
    names = [rolls["old"][0], *rolls["new"]]
    edges = [dt.date(1990, 1, 1), *rolls["switch_date"], dt.date(2100, 1, 1)]
    out = []
    for name, first, end in zip(names, edges, edges[1:]):
        path = source("ES_5MIN") / "5m" / f"{name}.csv"
        if not path.exists():
            continue
        there = (pl.col("time_utc").str.to_datetime("%Y-%m-%d %H:%M").dt.replace_time_zone("UTC").dt.convert_time_zone("America/New_York"))
        out.append(pl.read_csv(path, columns=["time_utc", "close"], schema_overrides={"close": pl.Float64}).with_columns(there=there)
                   .select("close", date=pl.col("there").dt.date(), at=pl.col("there").dt.strftime("%H:%M"))
                   .filter((pl.col("date") >= first) & (pl.col("date") < end) & pl.col("at").is_in(list(NEAR_CLOSE.values()))))
    wide = pl.concat(out).pivot(on="at", index="date", values="close", aggregate_function="last").sort("date")
    return wide.select("date", *[pl.col(at).alias(name) for name, at in NEAR_CLOSE.items()])


def currencies():
    out = None
    for pair in PAIRS:
        d = pl.read_csv(source("FX_DAILY") / f"{pair}.csv", columns=["date", "close"]).select(day(), pl.col("close").alias(pair))
        out = d if out is None else out.join(d, on="date", how="full", coalesce=True)
    return out.sort("date").filter(pl.col("date") >= pl.date(2007, 1, 1))


def big_shares():
    """The S&P 500's members of today whose prices begin in the first days of 1962, to the end of 1992."""
    out = []
    for p in sorted(source("US_SHARES").glob("*.csv")):
        d = pl.read_csv(p, columns=["Date", "Close", "Volume"], schema_overrides={"Close": pl.Float64, "Volume": pl.Float64})
        if d["Date"][0] <= "1962-01-03":
            out.append(d.select(date=day("Date"), ticker=pl.lit(p.stem), close="Close", volume="Volume").filter(pl.col("date") < pl.date(1993, 1, 1)))
    return pl.concat(out)


FILES = {"sp_futures.csv": futures, "near_close.csv": near_close, "fx.csv": currencies, "big_shares.csv": big_shares}


def main(live):
    sums = []
    for name, build in FILES.items():
        d = build()
        print(f"{name}: {d.height:,} rows, {d['date'].min()} to {d['date'].max()}")
        if live:
            OUT.mkdir(parents=True, exist_ok=True)
            d.write_csv(OUT / name)
            sums.append(f"{hashlib.sha256((OUT / name).read_bytes()).hexdigest()}  {name}\n")
    if live:
        (OUT / "SHA256SUMS.txt").write_text("".join(sums))
        print("wrote", OUT)


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
