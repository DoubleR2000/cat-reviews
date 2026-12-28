"""I-029 end-of-month panic on QQQ and SPY, judged on its verdict lines.

    python run.py          # prints the result, writes nothing
    python run.py --live   # also writes numbers.json, the Python trades and RealTest's CSVs

The verdict lines were set on `from_close`, for QQQ after June 2003. `from_open`, the reading that comes closer to the book's figures, is reported
beside it. Reads only dated copies of our daily ETF files, to 20 November 2026: split-adjusted, no dividends.
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import t as student

from rules import FROM_CLOSE, READINGS, every_night

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

HERE = Path(__file__).resolve().parent
RT = HERE.parents[1] / "data" / "rt"
DATA = RT / "index_2026-12-05"
OUT = RT / "month_end_panic_out"
FOR_REALTEST = DATA / "month_end_panic"
ETFS = ("QQQ", "SPY")
COST = 0.0005                                    # round trip
QQQ_STARTS = date(1999, 3, 10)
BOOK_END = date(2003, 6, 30)                     # the author's years, by our notes: 1999 to mid-2003
TRADEABLE_EDGE, TRADEABLE_T, MIN_CASES = 0.003, 2.0, 30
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
        how = ("Run `python run.py --live`, then rt/month_end_panic.rts in RealTest, first" if name == "trades.csv" else "Run `python run.py --live` first")
        raise SystemExit(f"Missing file: {path}\n{how}: see this study's README.md.")
    return pl.read_csv(path, try_parse_dates=True)


def in_book(nights):
    return nights.filter(pl.col("entry").is_between(QQQ_STARTS, BOOK_END))


def after_book(nights):
    return nights.filter(pl.col("entry") > BOOK_END)


def before_qqq(nights):
    return nights.filter(pl.col("entry") < QQQ_STARTS)


def summary(trades, ordinary):
    """Trades (net) against every night. The t is Welch's; the 95% range uses Student's t, since the trades are few."""
    a, b = trades.var(ddof=1) / len(trades), ordinary.var(ddof=1) / len(ordinary)
    edge, se = trades.mean() - ordinary.mean(), np.sqrt(a + b)
    reach = student.ppf(0.975, (a + b) ** 2 / (a ** 2 / (len(trades) - 1) + b ** 2 / (len(ordinary) - 1))) * se
    return {"cases": len(trades), "trade_mean": trades.mean(), "baseline_mean": ordinary.mean(), "edge": edge,
            "welch_t": edge / se, "wins": int((trades > 0).sum()), "standard_error": se, "edge_low": edge - reach,
            "edge_high": edge + reach, "smallest_detectable": (TRADEABLE_T + POWER_Z) * se}


def against_any_night(nights, reading, cost=COST):
    """The reading's trades among `nights`, after costs, against all of them at no cost."""
    return summary(nights.filter(reading)["ret"].to_numpy() - cost, nights["ret"].to_numpy())


def verdict(s):
    if s["cases"] < MIN_CASES:
        return "too few trades"
    if s["edge"] >= TRADEABLE_EDGE and s["welch_t"] >= TRADEABLE_T:
        return "Tradeable"
    return "Marginal" if s["edge"] > 0 else "Avoid"


def windows(nights):
    """{window: nights} for the page's tables."""
    qqq, spy = nights["QQQ"], nights["SPY"]
    return {"QQQ, book years": in_book(qqq), "QQQ, after June 2003": after_book(qqq), "SPY, before QQQ": before_qqq(spy), "SPY, book years": in_book(spy),
            "SPY, after June 2003": after_book(spy), "SPY, all years": spy, "QQQ, to end 2002": qqq.filter(pl.col("entry") <= date(2002, 12, 31))}


def show(name, s):
    print(f"{name:46} n {s['cases']:4}  trade {s['trade_mean']:+.3%}  any night {s['baseline_mean']:+.3%}  edge {s['edge']:+.3%}"
          f"  t {s['welch_t']:+.2f}  range {s['edge_low']:+.2%} {s['edge_high']:+.2%}  won {s['wins']}  {s.get('verdict', '')}")


def main(argv):
    bars = {name: load(name) for name in ETFS}
    nights = {name: every_night(d) for name, d in bars.items()}
    result = {r: {w: against_any_night(part, r) for w, part in windows(nights).items()} for r in READINGS}
    for r in READINGS:
        result[r]["QQQ, after June 2003"]["verdict"] = verdict(result[r]["QQQ, after June 2003"])
        for w, s in result[r].items():
            s["gross_mean"] = s["trade_mean"] + COST
            show(f"{r}: {w}", s)
    judged = result[FROM_CLOSE]["QQQ, after June 2003"]
    print(f"Judged edge, 95% range {judged['edge_low']:+.2%} to {judged['edge_high']:+.2%}; smallest edge this test finds "
          f"8 times in 10: {judged['smallest_detectable']:.2%} a trade")
    if "--live" not in argv:
        print(f"Would write numbers.json, the trades to {OUT} and RealTest's CSVs to {FOR_REALTEST}. Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps(
        {"first_day": {m: str(d["date"][0]) for m, d in bars.items()}, "last_day": str(max(d["date"][-1] for d in bars.values())),
         "cost_round_trip": COST, "trades": {r: sum(n.filter(r).height for n in nights.values()) for r in READINGS}, "windows": result}, indent=2, default=float),
        encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    for r in READINGS:
        pl.concat([n.filter(r) for n in nights.values()]).select("market", "entry", "exit", "ret", net=pl.col("ret") - COST).write_csv(OUT / f"python_{r}.csv")
    FOR_REALTEST.mkdir(exist_ok=True)
    for name, d in bars.items():
        d.select("date", "open", "high", "low", "close").write_csv(FOR_REALTEST / f"{name}.csv", date_format="%Y-%m-%d")
    print("Wrote numbers.json, both trade lists and RealTest's CSVs.")


if __name__ == "__main__":
    main(sys.argv[1:])
