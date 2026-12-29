"""Copy the data I-073 reads into dated folders, with a sha256 of every file. Reads the sources, never writes them.

    python copy_data.py          # lists what would be copied, writes nothing
    python copy_data.py --live   # writes data/rt/d7_2026-12-15/ and its SHA256SUMS.txt

Where the sources are comes from three environment variables:
- STUDY_DATA: holds rsi_2026-12-05 (I-041's 55 ETFs) and sp500_2026-12-05 (S&P 500 daily), copied unchanged.
- ETF_STORE: the price store, for the sectors and industries not in markets.csv. realtest/<ticker>.csv has split-adjusted
  OHLC, volume and the close as traded; events/<ISIN>.csv the dividends. Each series starts at the first bar of the
  listing's own file (bars/<ISIN>.<MIC>.csv): the export splices a predecessor fund into SMH and OIH.
- VIX_CSV: daily VIX closes.
"""
import csv
import hashlib
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY_DATA, STORE, VIX = (Path(os.environ.get(name, f"set {name}")) for name in ("STUDY_DATA", "ETF_STORE", "VIX_CSV"))
OUT = HERE.parents[1] / "data" / "rt" / "d7_2026-12-15"
US_MICS = ("ARCX", "XNAS", "BATS", "XNYS")
SECTORS = HERE / "sectors.csv"


def listing(ticker):
    """(isin, mic) of the US primary listing of a ticker, from the store's listings."""
    with open(STORE / "master" / "etf_listings.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["ticker"] == ticker and row["mic"] in US_MICS:
                return row["isin"], row["mic"]
    raise LookupError(ticker)


def first_bar(isin, mic):
    with open(STORE / "bars" / f"{isin}.{mic}.csv", newline="") as f:
        return next(csv.DictReader(f))["date"]


def export_rows(ticker, start):
    """The RealTest export of a ticker from `start` (ISO), in the rsi copy's format."""
    with open(STORE / "realtest" / f"{ticker}.csv", newline="") as f:
        for row in csv.DictReader(f):
            day = f"{row['Date'][:4]}-{row['Date'][4:6]}-{row['Date'][6:]}"
            if day >= start:
                yield [day, row["Open"], row["High"], row["Low"], row["Close"], row["Volume"], row["RealClose"]]


def dividend_rows(isin):
    """The store's dividend events of a fund, in the rsi copy's dividends/ format."""
    path = STORE / "events" / f"{isin}.csv"
    if not path.exists():
        return
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["type"] == "dividend":
                yield ["div", row["ex_date"], "", row["value"], row["currency"], "etf_store", "2026-12-15"]


def plan():
    """[(ticker, isin, mic, start)] for every fund in sectors.csv."""
    out = []
    with open(SECTORS, newline="") as f:
        for row in csv.DictReader(f):
            isin, mic = listing(row["ticker"])
            out.append((row["ticker"], isin, mic, first_bar(isin, mic)))
    return out


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def main(live):
    funds = plan()
    for ticker, isin, mic, start in funds:
        print(f"{ticker:5} {isin}.{mic} from {start}")
    print(f"+ {STUDY_DATA / 'rsi_2026-12-05'}, {STUDY_DATA / 'sp500_2026-12-05'}, {VIX}")
    if not live:
        print("nothing written (add --live)")
        return
    if OUT.exists():
        raise SystemExit(f"{OUT} exists: a dated copy is never overwritten")
    shutil.copytree(STUDY_DATA / "rsi_2026-12-05", OUT / "rsi")
    shutil.copytree(STUDY_DATA / "sp500_2026-12-05", OUT / "sp500")
    (OUT / "vix").mkdir()
    shutil.copy2(VIX, OUT / "vix" / "VIX.csv")
    (OUT / "sectors" / "dividends").mkdir(parents=True)
    for ticker, isin, mic, start in funds:
        write_csv(OUT / "sectors" / f"{ticker}_{isin}.csv",
                  ["date", "open", "high", "low", "close", "volume", "RealClose"], export_rows(ticker, start))
        write_csv(OUT / "sectors" / "dividends" / f"{isin}.csv",
                  ["type", "ex_date", "pay_date", "value", "currency", "source", "asof"], dividend_rows(isin))
    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT).as_posix()}" for p in files]
    (OUT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    print(f"wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main("--live" in sys.argv)
