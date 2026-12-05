"""I-041 RSI(4) PowerZones on SPY and eight European and UK ETFs, judged on the verdict lines in PLAN.md.

    C:\\Python311\\python.exe run.py          # prints the results, writes nothing
    C:\\Python311\\python.exe run.py --live   # also writes numbers.json, the Python trades and RealTest's CSVs

Reads only the dated copies in data/rt/rsi_2026-12-05/ (Chronos ETF store, copied 2026-12-05; prices as
traded, not dividend-adjusted). Each European ETF starts where its history is continuous (README).
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from rules import forward, forward_table, trades, welch_t

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "rt" / "rsi_2026-12-05"
OUT = HERE.parents[1] / "data" / "rt" / "rsi_out"
US_COST, EU_COST = 0.0005, 0.0010                      # a side
TRADEABLE_EDGE, TRADEABLE_T, MIN_TRADES = 0.002, 2.39, 30      # PLAN.md; t from tools/bar.py 6
SPLIT = date(2018, 1, 1)
END = date(2099, 1, 1)

# ticker: (file, first date used, market)
MARKETS = {
    "SPY": ("SPY_US78462F1030.csv", None, "S&P 500 (the book's market)"),
    "L100": ("L100_LU1650492173.csv", None, "FTSE 100"),
    "MIDD": ("MIDD_IE00B00FV128.csv", None, "FTSE 250"),
    "DBXD": ("DBXD_LU0274211480.csv", None, "DAX"),
    "DX2G": ("DX2G_LU0322250985.csv", date(2013, 1, 1), "CAC 40"),
    "EXW1": ("EXW1_DE0005933956.csv", None, "Euro Stoxx 50"),
    "TDT": ("TDT_NL0009272749.csv", None, "AEX"),
    "LYXIB": ("LYXIB_FR0010251744.csv", date(2009, 1, 2), "IBEX 35"),
    "DBXI": ("DBXI_LU0274212538.csv", date(2011, 1, 1), "FTSE MIB"),
}


def load(ticker):
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    name, first, _ = MARKETS[ticker]
    d = (pl.read_csv(DATA / name, try_parse_dates=True, infer_schema_length=None)
         .select("date", "open", "high", "low", "close", "volume").sort("date"))
    return d if first is None else d.filter(pl.col("date") >= first)


def between(t, lo, hi):
    return t.filter(pl.col("entry").is_between(lo, hi, closed="left"))


def summary(t):
    if t.is_empty():
        return {"trades": 0}
    return {"trades": t.height, "win_rate": float((t["ret"] > 0).mean()), "avg_ret": float(t["ret"].mean()),
            "avg_unit_sum": float(t["unit_sum"].mean()), "avg_net": float(t["net"].mean()),
            "net_win_rate": float((t["net"] > 0).mean()), "avg_bars": float(t["bars"].mean()),
            "two_units": float((t["units"] == 2).mean())}


def judge(daily, t):
    """The verdict lines: net trade returns against uptrend days' returns over the median holding length."""
    h = int(round(t["bars"].median()))
    base = forward(daily, h).filter(pl.col("uptrend") & (pl.col("date") >= SPLIT))["ret"]
    edge = float(t["net"].mean() - base.mean())
    tstat = float(welch_t(t["net"], base))
    if t.height < MIN_TRADES:
        v = "too few trades"
    elif edge >= TRADEABLE_EDGE and tstat >= TRADEABLE_T:
        v = "Tradeable"
    else:
        v = "Marginal" if edge > 0 else "Avoid"
    return {"hold_bars": h, "baseline_mean": float(base.mean()), "trade_mean": float(t["net"].mean()),
            "edge": edge, "welch_t": tstat, "trades": t.height, "verdict": v}


def market(ticker, draws):
    d = load(ticker)
    cost = US_COST if ticker == "SPY" else EU_COST
    t30, t25 = trades(d, 30, 25, 55, cost), trades(d, 25, 20, 55, cost)
    periods = {"book years (to 2017)": (date(1900, 1, 1), SPLIT), "after (2018 ->)": (SPLIT, END)}
    if ticker == "SPY":
        periods = {"book 1993-2017": (date(1993, 1, 1), SPLIT), "book 2009-2017": (date(2009, 1, 1), SPLIT),
                   "after (2018 ->)": (SPLIT, END)}
    r = {"market": MARKETS[ticker][2], "first_bar": str(d["date"][0]), "last_bar": str(d["date"][-1]),
         "cost_side": cost, "periods": {}}
    for p, (lo, hi) in periods.items():
        r["periods"][p] = {"30/25": summary(between(t30, lo, hi)), "25/20": summary(between(t25, lo, hi)),
                           "forward": forward_table(d, between(t30, lo, hi)["entry"], lo, hi, draws)}
    if ticker == "SPY":
        r["verdict"] = judge(d, between(t30, SPLIT, END))
    return r, {"30_25": t30, "25_20": t25}, d


def pct(x):
    return f"{x:+.2%}" if x == x else "  n/a"


def show(ticker, r):
    print(f"\n{ticker}  {r['market']}  {r['first_bar']} -> {r['last_bar']}  cost {r['cost_side']:.2%} a side")
    for p, s in r["periods"].items():
        for rule in ("30/25", "25/20"):
            x = s[rule]
            if not x["trades"]:
                print(f"  {p:22} {rule}  no trades")
                continue
            print(f"  {p:22} {rule}  n {x['trades']:4}  win {x['win_rate']:.1%}  avg {pct(x['avg_ret'])}  "
                  f"units-sum {pct(x['avg_unit_sum'])}  net {pct(x['avg_net'])}  days {x['avg_bars']:.2f}  "
                  f"2 units {x['two_units']:.0%}")
        for h, f in s["forward"].items():
            print(f"      +{h:2}d  n {f['n']:4}  up {f['win_rate']:.0%}  win {pct(f['avg_win'])}  loss {pct(f['avg_loss'])}"
                  f"  w/l {f['win_loss']:.2f}  mean {pct(f['mean'])}  sd {f['std']:.2%}  base {pct(f['base_mean'])}"
                  f"  t {f['welch_t']:+.2f}  perm p {f['perm_p']:.4f}")
    if "verdict" in r:
        v = r["verdict"]
        print(f"  VERDICT 2018 -> (30/25): n {v['trades']}  trade {pct(v['trade_mean'])}  base {pct(v['baseline_mean'])}"
              f" over {v['hold_bars']} bars  edge {pct(v['edge'])}  t {v['welch_t']:+.2f}  -> {v['verdict']}")


def main(argv):
    draws = 10_000
    results, all_trades, bars = {}, {}, {}
    for ticker in MARKETS:
        results[ticker], all_trades[ticker], bars[ticker] = market(ticker, draws)
        show(ticker, results[ticker])
    if "--live" not in argv:
        print(f"\nWould write numbers.json, Python trades to {OUT} and RealTest CSVs to {DATA / 'rt'}. Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    (DATA / "rt").mkdir(exist_ok=True)
    for ticker, ts in all_trades.items():
        for rule, t in ts.items():
            t.write_csv(OUT / f"python_{ticker}_{rule}.csv")
        bars[ticker].write_csv(DATA / "rt" / f"{ticker}.csv", date_format="%Y-%m-%d")
    # European ETFs quote to 3 decimals; without a TickSize RealTest rounds every fill to the cent.
    pl.DataFrame({"Symbol": list(MARKETS), "Name": [m[2] for m in MARKETS.values()], "Type": "Stock",
                  "TickSize": 0.0001}).write_csv(DATA / "rt" / "symbols.csv")
    print("Wrote numbers.json, Python trades and RealTest CSVs.")


if __name__ == "__main__":
    main(sys.argv[1:])
