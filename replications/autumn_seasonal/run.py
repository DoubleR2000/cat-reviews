"""I-037 autumn seasonal on the S&P 500, 1950 -> today, judged on its verdict lines.

    python run.py          # prints the result, writes nothing
    python run.py --live   # also writes numbers.json, the Python trades and RealTest's CSV

Reads only the dated copy of our daily S&P 500 file, to 4 December 2026. Only closes are used.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

from rules import AUTUMN, YEAR_END, ordinary_windows, window_trades

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

HERE = Path(__file__).resolve().parent
RT = HERE.parents[1] / "data" / "rt"
DATA = RT / "sp500_2026-12-05"
OUT = RT / "autumn_seasonal_out"
FOR_REALTEST = DATA / "autumn_seasonal"          # its own folder: another study writes a shorter SPX.csv
START_YEAR = 1950
COST = 0.0005                                    # round trip
BOOK = (1990, 2020)                              # the author's years: judged on every other one
TRADEABLE_EDGE, TRADEABLE_T, MIN_CASES = 0.01, 2.0, 30
POWER_Z = 0.84                                   # a true edge this many standard errors above the bar clears it 8 times in 10


def load():
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    d = pl.read_csv(need(DATA / "SP500.csv"), try_parse_dates=True).rename(str.lower)
    return d.select(pl.col("date").cast(pl.Date), "close").filter(pl.col("date").dt.year() >= START_YEAR).sort("date")


def saved(name):
    """One of this study's own result files, or how to make it."""
    path = OUT / name
    if not path.exists():
        how = ("Run `python run.py --live`, then rt/autumn_seasonal.rts in RealTest, first" if name == "trades.csv" else "Run `python run.py --live` first")
        raise SystemExit(f"Missing file: {path}\n{how}: see this study's README.md.")
    return pl.read_csv(path, try_parse_dates=True)


def in_book(df):
    return df.filter(pl.col("year").is_between(*BOOK))


def outside_book(df):
    return df.filter(~pl.col("year").is_between(*BOOK))


def short(df, cost=COST):
    return -df["ret"].to_numpy() - cost


def summary(trades, ordinary):
    """Trades (net) against ordinary stretches of the same length. The t is Welch's."""
    edge = trades.mean() - ordinary.mean()
    se = np.sqrt(trades.var(ddof=1) / len(trades) + ordinary.var(ddof=1) / len(ordinary))
    return {"cases": len(trades), "trade_mean": trades.mean(), "baseline_mean": ordinary.mean(), "edge": edge,
            "welch_t": edge / se, "wins": int((trades > 0).sum()), "standard_error": se, "edge_low": edge - 1.96 * se,
            "edge_high": edge + 1.96 * se, "smallest_detectable": (TRADEABLE_T + POWER_Z) * se}


def verdict(s):
    if s["cases"] < MIN_CASES:
        return "too few trades"
    if s["edge"] >= TRADEABLE_EDGE and s["welch_t"] >= TRADEABLE_T:
        return "Tradeable"
    return "Marginal" if s["edge"] > 0 else "Avoid"


def with_baseline(daily, window):
    """The window's trades, the ordinary stretches beside them (each with its year), and their length in bars."""
    trades = window_trades(daily, *window)
    base, n = ordinary_windows(daily, trades)
    return trades, base.with_columns(year=pl.col("date").dt.year()), n


def year_end(daily):
    """10 October to 31 December, held. The baseline stops with the last finished window."""
    trades, base, n = with_baseline(daily, YEAR_END)
    base = base.filter(pl.col("year") <= trades["year"].max())
    return trades, summary(outside_book(trades)["ret"].to_numpy() - COST, outside_book(base)["ret"].to_numpy()), n


def show(name, s):
    print(f"{name:34} n {s['cases']:3}  trade {s['trade_mean']:+.3%}  ordinary {s['baseline_mean']:+.3%}  edge {s['edge']:+.3%}"
          f"  t {s['welch_t']:+.2f}  won {s['wins']}  {s.get('verdict', '')}")


def main(argv):
    daily = load()
    trades, base, n = with_baseline(daily, AUTUMN)
    judged = summary(short(outside_book(trades)), short(outside_book(base), 0))
    judged["verdict"] = verdict(judged)
    held, held_summary, m = year_end(daily)
    windows = {"judged: outside 1990-2020": judged,
               "the author's 1990-2020": summary(short(in_book(trades)), short(in_book(base), 0)),
               "year end, outside 1990-2020": held_summary}
    for name, s in windows.items():
        show(name, s)
    print(f"Judged edge, 95% range {judged['edge_low']:+.2%} to {judged['edge_high']:+.2%}; smallest edge this test finds "
          f"8 times in 10: {judged['smallest_detectable']:.2%} a trade")
    if "--live" not in argv:
        print(f"Would write numbers.json, the trades to {OUT} and {FOR_REALTEST / 'SPX.csv'}. Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps(
        {"first_day": str(daily["date"][0]), "last_day": str(daily["date"][-1]), "cost_round_trip": COST, "window_bars": n,
         "year_end_bars": m, "trades": trades.height, "windows": windows}, indent=2, default=float), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    trades.with_columns(net=pl.Series(short(trades))).write_csv(OUT / "python_autumn.csv")
    held.with_columns(net=pl.col("ret") - COST).write_csv(OUT / "python_year_end.csv")
    FOR_REALTEST.mkdir(exist_ok=True)
    daily.write_csv(FOR_REALTEST / "SPX.csv", date_format="%Y-%m-%d")
    print("Wrote numbers.json, both trade lists and RealTest's SPX.csv.")


if __name__ == "__main__":
    main(sys.argv[1:])
