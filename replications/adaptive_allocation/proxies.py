"""I-065, the book's years from 1995: each fund's stand-in before its ETF, and how well each stand-in tracks it.

    C:\\Python311\\python.exe proxies.py          # prints the tracking table, writes nothing
    C:\\Python311\\python.exe proxies.py --live   # also copies the stand-ins to data/rt/aaa_proxies_2026-12-10/
                                                 # and writes proxies.csv
The --live copy takes the saved Yahoo answers from the folder in PROXY_EVIDENCE and the indices from the folder
in INDEX_STORE; everything else reads the copy.

The book (ch. 30) extends each fund before its launch "using the underlying total return indices, or passive
mutual fund proxies"; it names none. Ours:
- mutual funds (CSRSX is actively managed), daily adjusted closes from Yahoo Finance, fetched once on 2026-12-10
  (raw answers kept beside the copy);
- for commodities and gold, the Bloomberg total-return indices. Gold futures already price in the interest
  rate, so the gold index with its T-bill collateral tracks spot gold: 0.48% a year above GLD, about GLD's fee;
- for Japan before EWJ (1996-03), Vanguard Pacific (mostly Japan then): it tracks EWJ at 0.94 a month, the
  MSCI Japan index we hold (apparently in yen) at 0.79.
RWX (property outside the US) has none: it is left out of the ranking until its own data starts.
"""
import json
import os
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from data import load  # noqa: E402

EVIDENCE = Path(os.environ.get("PROXY_EVIDENCE", "set PROXY_EVIDENCE to the saved Yahoo answers"))
GOLDEN = Path(os.environ.get("INDEX_STORE", "set INDEX_STORE to the index store folder"))
COPY = HERE.parents[1] / "data" / "rt" / "aaa_proxies_2026-12-10"
YAHOO = {"VUSTX": "E-0001", "VTSMX": "E-0002", "VEURX": "E-0003", "VEIEX": "E-0004", "VFITX": "E-0005",
         "VGSIX": "E-0006", "CSRSX": "E-0007", "VPACX": "E-0009"}
INDICES = ("BCOMTR", "BCOMGCTR")
# ETF -> its stand-in before the ETF's first clean day (None: left out until it starts)
STAND_IN = {"VTI": "VTSMX", "VGK": "VEURX", "EWJ": "VPACX", "EEM": "VEIEX", "IEF": "VFITX", "TLT": "VUSTX",
            "ICF": "CSRSX", "RWX": None, "DBC": "BCOMTR", "GLD": "BCOMGCTR"}
WHAT = {"VTSMX": "Vanguard Total Stock Market Index fund", "VEURX": "Vanguard European Stock Index fund",
        "VPACX": "Vanguard Pacific Stock Index fund (mostly Japan)", "VEIEX": "Vanguard Emerging Markets Stock Index fund",
        "VFITX": "Vanguard Intermediate-Term Treasury fund (shorter than IEF)",
        "VUSTX": "Vanguard Long-Term Treasury fund", "CSRSX": "Cohen & Steers Realty Shares fund (active)",
        "BCOMTR": "Bloomberg Commodity total-return index (not DBC's own index)",
        "BCOMGCTR": "Bloomberg gold total-return index"}


def yahoo(ticker):
    j = json.loads((COPY / f"{ticker}_{YAHOO[ticker]}.json").read_text(encoding="utf-8"))["chart"]["result"][0]
    assert j["meta"]["symbol"] == ticker, (ticker, j["meta"]["symbol"])
    days = [datetime.fromtimestamp(t, timezone.utc).date() for t in j["timestamp"]]
    return (pl.DataFrame({"date": days, "close": j["indicators"]["adjclose"][0]["adjclose"]})
            .drop_nulls().unique("date", keep="last").sort("date"))


BILLS = ("^IRX", "E-0012")      # the 13-week T-bill yield, in % a year


def bill_rate(dates):
    """Each date's cash interest for one day: the latest 13-week T-bill yield on or before it, / 100 / 252."""
    j = json.loads((COPY / f"IRX_{BILLS[1]}.json").read_text(encoding="utf-8"))["chart"]["result"][0]
    assert j["meta"]["symbol"] == BILLS[0]
    days = [datetime.fromtimestamp(t, timezone.utc).date() for t in j["timestamp"]]
    y = (pl.DataFrame({"date": days, "y": j["indicators"]["quote"][0]["close"]}).drop_nulls()
         .unique("date", keep="last").sort("date"))
    out = pl.DataFrame({"date": list(dates)}).sort("date").join_asof(y, on="date")
    return (out["y"].fill_null(0.0) / 100 / 252).to_numpy()


def golden(name):
    return pl.read_csv(COPY / f"{name}.csv", try_parse_dates=True).select("date", "close").drop_nulls().sort("date")


def stand_in(name):
    return yahoo(name) if name in YAHOO else golden(name)


def tracking(etf, proxy):
    """Daily and monthly return correlation and the yearly growth gap over the years both exist."""
    both = etf.join(proxy, on="date", suffix="_p").sort("date")
    if both.height < 260:
        return None
    m = (both.group_by(pl.col("date").dt.truncate("1mo")).agg(pl.col("close").last(), pl.col("close_p").last())
         .sort("date"))
    rm = (m["close"] / m["close"].shift(1) - 1).drop_nulls().to_numpy()
    pm = (m["close_p"] / m["close_p"].shift(1) - 1).drop_nulls().to_numpy()
    years = (both["date"][-1] - both["date"][0]).days / 365.25
    growth = lambda c: (c[-1] / c[0]) ** (1 / years) - 1
    return {"from": both["date"][0], "to": both["date"][-1], "monthly_corr": float(np.corrcoef(rm, pm)[0, 1]),
            "etf_a_year": growth(both["close"]), "proxy_a_year": growth(both["close_p"]),
            "gap_a_year": growth(both["close_p"]) - growth(both["close"])}


def copy_sources():
    COPY.mkdir(parents=True, exist_ok=True)
    for t, e in YAHOO.items():
        shutil.copy2(EVIDENCE / f"{e}.json", COPY / f"{t}_{e}.json")
    shutil.copy2(EVIDENCE / f"{BILLS[1]}.json", COPY / f"IRX_{BILLS[1]}.json")
    for name in INDICES:
        shutil.copy2(GOLDEN / f"{name}.csv", COPY / f"{name}.csv")
    (COPY / "README.txt").write_text(
        f"Copied {date.today()} by proxies.py --live. Yahoo answers fetched 2026-12-10. "
        "Never refreshed.\n", encoding="utf-8")


def main(live):
    if live:
        copy_sources()
    markets = pl.read_csv(HERE / "markets.csv")
    rows = []
    for m in markets.iter_rows(named=True):
        etf = load(m).select("date", "close")
        name = STAND_IN[m["ticker"]]
        row = {"etf": m["ticker"], "etf_first_day": etf["date"][0], "stand_in": name or "none",
               "what": WHAT.get(name, "none: not ranked until the ETF starts")}
        if name:
            p = stand_in(name)
            row["stand_in_first_day"] = p["date"][0]
            t = tracking(etf, p)
            row.update({k: t[k] for k in ("monthly_corr", "etf_a_year", "proxy_a_year", "gap_a_year")} if t else {})
        rows.append(row)
        t = row.get("monthly_corr")
        print(f"{m['ticker']:4} from {row['etf_first_day']}  <- {row['stand_in']:7} from {row.get('stand_in_first_day', '-')}"
              + (f"  monthly corr {t:.3f}, a year {row['proxy_a_year']:+.2%} vs ETF {row['etf_a_year']:+.2%}" if t else ""))
    if live:
        pl.DataFrame(rows).write_csv(HERE / "proxies.csv")
        print(f"Wrote {COPY} and {HERE / 'proxies.csv'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
