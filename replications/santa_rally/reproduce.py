"""I-063 step 1: reproduce the sources before judging anything. Prints, writes nothing.

    python reproduce.py

1. The Almanac's S&P 500 Santa table (Stock Trader's Almanac 2027, p.118), 1969-2025: every year within 0.1%, rounded as printed.
   The table is read from a local, git-ignored extract (Wiley's copyright; never published).
2. danw's RealTest table (forum topic 7060): SPY long, open of the first day on or after 24 Dec -> open of the first
   day on or after 5 Jan, 2000-06 -> 2025-11: 25 trades, 64% winners.
"""
import os
import sys
from pathlib import Path

import polars as pl

from rules import dated_windows, hirsch_windows

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "rt" / "santa_2026-12-08"
TOLERANCE_PP = 0.1
COST = 0.001                                    # round trip; danw's "house costs" are not stated
YEARS_HELD = 25.45                              # 2000-06 -> 2025-11, for his non-compounded rate of return


def load(path, cols=("date", "open", "high", "low", "close")):
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    return pl.read_csv(need(path), try_parse_dates=True).select(cols).sort("date")


def almanac():
    ours = hirsch_windows(load(DATA / "seen" / "SP500.csv").select("date", "close"))
    theirs = pl.read_csv(need(DATA / "sources" / "almanac_santa.csv"))
    both = theirs.join(ours.select("year", ours_pct=pl.col("ret") * 100), on="year", how="left")
    both = both.with_columns(diff=(pl.col("ours_pct").round(1) - pl.col("rally_pct")).abs())   # the table prints 1 dp
    off = both.filter(pl.col("diff").is_null() | (pl.col("diff") > TOLERANCE_PP + 1e-9))
    print(f"Almanac S&P 500 1969-2025: {both.height} years, ours average {both['ours_pct'].mean():.2f}% "
          f"vs theirs {both['rally_pct'].mean():.2f}%; largest gap {both['diff'].max():.2f}%; up in "
          f"{(both['rally_pct'] > 0).sum()} of {both.height} years by their table")
    for r in off.iter_rows(named=True):
        print(f"  OFF {r['year']}: theirs {r['rally_pct']}, ours {r['ours_pct']}")
    return off.height == 0


def danw():
    spy = load(DATA / "etf" / "SPY_US78462F1030.csv")
    spy = spy.filter(pl.col("date") >= pl.date(2000, 6, 1))
    w = dated_windows(spy.select("date", close=pl.col("open")))
    w = w.filter(pl.col("exit") <= pl.date(2025, 11, 30))
    net = w["ret"] - COST
    wins = (net > 0).mean()
    print(f"danw SPY Dec24->Jan5 open->open: {w.height} trades (his 25); before costs {(w['ret'] > 0).mean():.0%} "
          f"winners; net of {COST:.2%} round trip {wins:.0%} (his 64%), {net.sum() / YEARS_HELD:.2%} a year "
          f"non-compounded (his 0.62%)")
    return abs(w.height - 25) <= 1 and abs(wins * w.height - 0.64 * 25) <= 1


if __name__ == "__main__":
    ok = [almanac(), danw()]
    print("REPRODUCED" if all(ok) else "NOT REPRODUCED")
    sys.exit(0 if all(ok) else 1)
