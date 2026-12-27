"""I-039 outside month on the S&P 500, 1962 -> today: cases and edge per window, judged on the verdict lines.

    python run.py          # prints the result, writes nothing
    python run.py --live   # also writes numbers.json, the Python trades and RealTest's CSV

Reads only the dated copy of our daily S&P 500 file (daily highs and lows from 1962-01-02, wider than the index's moves until 1982).
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402
from rules import cases, months, whole_months

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "rt" / "sp500_2026-12-05"
OUT = HERE.parents[1] / "data" / "rt" / "outside_month_out"
START_YEAR = 1962
COST = 0.001                      # round trip
BOOK = (1993, 2003)               # Altucher's test window: out of sample is every other year
WINDOWS = {"1962-1992": (1962, 1992), "book 1993-2003": BOOK, "2004-today": (2004, 9999)}
TRADEABLE_EDGE, TRADEABLE_T, MIN_CASES = 0.01, 2.0, 30
POWER_Z = 0.84                    # a true edge this many standard errors above the bar clears it 8 times in 10


def load():
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    daily = pl.read_csv(need(DATA / "SP500.csv"), try_parse_dates=True).rename(str.lower).with_columns(pl.col("date").cast(pl.Date))
    return whole_months(daily.filter(pl.col("date").dt.year() >= START_YEAR).select("date", "open", "high", "low", "close"))


def in_years(df, first, last):
    return df.filter(pl.col("date").dt.year().is_between(first, last))


def outside_book(df):
    return df.filter(~pl.col("date").dt.year().is_between(*BOOK))


def against_any_month(trades, bars):
    return summary(trades["net"].to_numpy(), bars["next_ret"].drop_nulls().to_numpy())


def summary(t, a):
    edge = t.mean() - a.mean()
    se = np.sqrt(t.var(ddof=1) / len(t) + a.var(ddof=1) / len(a))
    return {"cases": len(t), "trade_mean": t.mean(), "all_months_mean": a.mean(), "edge": edge,
            "welch_t": edge / se, "win_rate": (t > 0).mean(), "edge_low": edge - 1.96 * se,
            "edge_high": edge + 1.96 * se, "smallest_detectable": (TRADEABLE_T + POWER_Z) * se}


def verdict(s):
    if s["cases"] < MIN_CASES:
        return "too few trades"
    if s["edge"] >= TRADEABLE_EDGE and s["welch_t"] >= TRADEABLE_T:
        return "Tradeable"
    return "Marginal" if s["edge"] > 0 else "Avoid"


def main(argv):
    daily = load()
    bars = months(daily)
    trades = cases(bars, COST)
    result = {name: against_any_month(in_years(trades, *years), in_years(bars, *years)) for name, years in WINDOWS.items()}
    result["out of sample"] = against_any_month(outside_book(trades), outside_book(bars))
    result["out of sample"]["verdict"] = verdict(result["out of sample"])
    for name, s in result.items():
        print(f"{name:15} cases {s['cases']:3}  trade {s['trade_mean']:+.2%}  all months {s['all_months_mean']:+.2%}"
              f"  edge {s['edge']:+.2%}  t {s['welch_t']:+.2f}  win {s['win_rate']:.0%}  {s.get('verdict', '')}")
    judged = result["out of sample"]
    print(f"Judged edge, 95% range {judged['edge_low']:+.2%} to {judged['edge_high']:+.2%}; smallest edge this test finds "
          f"8 times in 10: {judged['smallest_detectable']:.2%} a month")
    if "--live" not in argv:
        print(f"Would write numbers.json, {OUT / 'python_trades.csv'} and {DATA / 'rt' / 'SPX.csv'}. Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps({"months": bars.height, "first_month": str(bars["date"][0]),
                                                   "last_month": str(bars["date"][-1]), "cost_round_trip": COST,
                                                   "windows": result}, indent=2, default=float), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    trades.select("date", "close", "next_ret", "net").write_csv(OUT / "python_trades.csv")
    (DATA / "rt").mkdir(exist_ok=True)
    daily.with_columns(volume=pl.lit(0)).write_csv(DATA / "rt" / "SPX.csv", date_format="%Y-%m-%d")
    print("Wrote numbers.json, python_trades.csv, rt/SPX.csv.")


if __name__ == "__main__":
    main(sys.argv[1:])
