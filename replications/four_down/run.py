"""I-033 four down closes on SPY and QQQ, judged on its verdict lines.

    python run.py          # prints the result, writes nothing
    python run.py --live   # also writes numbers.json, the Python trades and RealTest's CSVs

The verdict lines were set on `fourth_only`. `four_or_more`, the reading that gives the book's QQQ figure and comes close to its SPY one, is reported beside
it. Reads only dated copies of our daily ETF files, to 20 November 2026: split-adjusted, no dividends.
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from rules import FOURTH_ONLY, READINGS, every_day

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

HERE = Path(__file__).resolve().parent
RT = HERE.parents[1] / "data" / "rt"
DATA = RT / "index_2026-12-05"
OUT = RT / "four_down_out"
FOR_REALTEST = DATA / "four_down"
ETFS = ("SPY", "QQQ")
COST = 0.0005                                    # round trip
BOOK_END = date(2003, 12, 31)                    # the author's years end here at the latest; judged on the later ones
BOOK_QQQ_END = date(2003, 6, 30)                 # where the same chapter's other QQQ test stops, by our notes
TRADEABLE_EDGE, TRADEABLE_T, MIN_CASES = 0.002, 2.0, 30
POWER_Z = 0.84                                   # a true edge this many standard errors above the bar clears it 8 times in 10


def load(name):
    """One fund's daily bars, with `market` beside them."""
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    d = pl.read_csv(need(DATA / f"{name}.csv"), try_parse_dates=True)
    return d.with_columns(pl.col("date").cast(pl.Date), market=pl.lit(name)).sort("date")


def saved(name):
    """One of this study's own result files, or how to make it."""
    path = OUT / name
    if not path.exists():
        how = ("Run `python run.py --live`, then rt/four_down.rts in RealTest, first" if name == "trades.csv" else "Run `python run.py --live` first")
        raise SystemExit(f"Missing file: {path}\n{how}: see this study's README.md.")
    return pl.read_csv(path, try_parse_dates=True)


def both_etfs(bars):
    """Every day of every fund in one frame, with both readings' signals."""
    return pl.concat([every_day(d) for d in bars.values()])


def in_book(days):
    return days.filter(pl.col("entry") <= BOOK_END)


def after_book(days):
    return days.filter(pl.col("entry") > BOOK_END)


def summary(trades, ordinary):
    """Trades (net) against every day's close to close. The t is Welch's."""
    edge = trades.mean() - ordinary.mean()
    se = np.sqrt(trades.var(ddof=1) / len(trades) + ordinary.var(ddof=1) / len(ordinary))
    return {"cases": len(trades), "trade_mean": trades.mean(), "baseline_mean": ordinary.mean(), "edge": edge,
            "welch_t": edge / se, "wins": int((trades > 0).sum()), "standard_error": se, "edge_low": edge - 1.96 * se,
            "edge_high": edge + 1.96 * se, "smallest_detectable": (TRADEABLE_T + POWER_Z) * se}


def against_any_day(days, reading, cost=COST):
    """The reading's trades among `days`, after costs, against all of them at no cost."""
    return summary(days.filter(reading)["ret"].to_numpy() - cost, days["ret"].to_numpy())


def verdict(s):
    if s["cases"] < MIN_CASES:
        return "too few trades"
    if s["edge"] >= TRADEABLE_EDGE and s["welch_t"] >= TRADEABLE_T:
        return "Tradeable"
    return "Marginal" if s["edge"] > 0 else "Avoid"


def windows(days):
    """{window: days} for the page's table."""
    of = lambda name: days.filter(pl.col("market") == name)  # noqa: E731
    return {"book years, both": in_book(days), "from 2004, both": after_book(days), "from 2004, SPY": after_book(of("SPY")),
            "from 2004, QQQ": after_book(of("QQQ")), "book years, SPY": in_book(of("SPY")), "book years, QQQ": in_book(of("QQQ")),
            "to June 2003, QQQ": of("QQQ").filter(pl.col("entry") <= BOOK_QQQ_END)}


def show(name, s):
    print(f"{name:42} n {s['cases']:4}  trade {s['trade_mean']:+.3%}  any day {s['baseline_mean']:+.3%}  edge {s['edge']:+.3%}"
          f"  t {s['welch_t']:+.2f}  won {s['wins']}  {s.get('verdict', '')}")


def main(argv):
    bars = {name: load(name) for name in ETFS}
    days = both_etfs(bars)
    result = {r: {w: against_any_day(part, r) for w, part in windows(days).items()} for r in READINGS}
    for r in READINGS:
        result[r]["from 2004, both"]["verdict"] = verdict(result[r]["from 2004, both"])
        for w, s in result[r].items():
            s["gross_mean"] = s["trade_mean"] + COST
            show(f"{r}: {w}", s)
    judged = result[FOURTH_ONLY]["from 2004, both"]
    print(f"Judged edge, 95% range {judged['edge_low']:+.2%} to {judged['edge_high']:+.2%}; smallest edge this test finds "
          f"8 times in 10: {judged['smallest_detectable']:.2%} a trade")
    if "--live" not in argv:
        print(f"Would write numbers.json, the trades to {OUT} and RealTest's CSVs to {FOR_REALTEST}. Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps(
        {"first_day": {m: str(d["date"][0]) for m, d in bars.items()}, "last_day": str(max(d["date"][-1] for d in bars.values())),
         "cost_round_trip": COST, "trades": {r: days.filter(r).height for r in READINGS}, "windows": result}, indent=2, default=float), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    for r in READINGS:
        days.filter(r).select("market", "entry", "exit", "ret", net=pl.col("ret") - COST).write_csv(OUT / f"python_{r}.csv")
    FOR_REALTEST.mkdir(exist_ok=True)
    for name, d in bars.items():
        d.select("date", "close").write_csv(FOR_REALTEST / f"{name}.csv", date_format="%Y-%m-%d")
    print("Wrote numbers.json, both trade lists and RealTest's CSVs.")


if __name__ == "__main__":
    main(sys.argv[1:])
