"""I-029, I-033 and I-037 on held index data, each judged on its verdict lines (set before the run).

    C:\\Python311\\python.exe run.py          # prints the results, writes nothing
    C:\\Python311\\python.exe run.py --live   # also writes numbers.json, the Python trades and RealTest's CSVs

Reads only dated copies: SPY/QQQ from Chronos_ETF data/realtest (to 2026-11-20), S&P 500 from
Chronos_Indices golden/SP500.csv (both copied 2026-12-05).
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from rules import fourth_down, month_end_panic, overnight, rolling, window_trades

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "rt"
ETF = DATA / "index_2026-12-05"
SPX = DATA / "sp500_2026-12-05" / "SP500.csv"
OUT = DATA / "calendar_index_out"
COST = 0.0005                                   # round trip, liquid ETF (and the index, for I-037)


def load(path, start_year=None):
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    d = pl.read_csv(path, try_parse_dates=True).select("date", "open", "high", "low", "close").sort("date")
    return d if start_year is None else d.filter(pl.col("date").dt.year() >= start_year)


def compare(trades, base, verdict_lines=None):
    t, b = np.asarray(trades), np.asarray(base)
    edge = t.mean() - b.mean()
    s = {"cases": len(t), "trade_mean": t.mean(), "baseline_mean": b.mean(), "edge": edge,
         "welch_t": edge / np.sqrt(t.var(ddof=1) / len(t) + b.var(ddof=1) / len(b)), "win_rate": float((t > 0).mean())}
    if verdict_lines:
        s["verdict"] = verdict(s, *verdict_lines)
    return s


def verdict(s, tradeable_edge, min_cases):
    if s["cases"] < min_cases:
        return "too few trades"
    if s["edge"] >= tradeable_edge and s["welch_t"] >= 2:
        return "Tradeable"
    return "Marginal" if s["edge"] > 0 else "Avoid"


def i029(qqq, spy):
    after = lambda df: df.filter(pl.col("date") > date(2003, 6, 30))
    q, s = month_end_panic(qqq, -0.01, COST), month_end_panic(spy, -0.01, COST)
    return {"trades": {"QQQ": q, "SPY": s}, "windows": {
        "QQQ book 1999-03 -> 2003-06": compare(q.filter(pl.col("date") <= date(2003, 6, 30))["net"],
                                               overnight(qqq).filter(pl.col("date") <= date(2003, 6, 30))["ret"]),
        "QQQ after 2003-06 (judged)": compare(after(q)["net"], after(overnight(qqq))["ret"], (0.003, 30)),
        "SPY 1993 -> (reported)": compare(s["net"], overnight(spy)["ret"])}}


def i033(qqq, spy):
    trades = {name: fourth_down(d, COST) for name, d in (("QQQ", qqq), ("SPY", spy))}
    cc = {name: rolling(d, 1).drop_nulls() for name, d in (("QQQ", qqq), ("SPY", spy))}
    yr = lambda df, lo, hi: df.filter(pl.col("date").dt.year().is_between(lo, hi))
    pooled = lambda frames, col, lo, hi: pl.concat([yr(f, lo, hi)[col] for f in frames.values()])
    return {"trades": trades, "windows": {
        "book years to 2003, pooled": compare(pooled(trades, "net", 1993, 2003), pooled(cc, "ret", 1993, 2003)),
        "from 2004, pooled (judged)": compare(pooled(trades, "net", 2004, 9999), pooled(cc, "ret", 2004, 9999), (0.002, 30)),
        "SPY from 2004": compare(yr(trades["SPY"], 2004, 9999)["net"], yr(cc["SPY"], 2004, 9999)["ret"]),
        "QQQ from 2004": compare(yr(trades["QQQ"], 2004, 9999)["net"], yr(cc["QQQ"], 2004, 9999)["ret"])}}


def i037(spx):
    autumn, year_end = window_trades(spx, (9, 16), (10, 9)), window_trades(spx, (10, 10), (12, 31))
    out_years = lambda df, col="year": df.filter((pl.col(col) <= 1989) | (pl.col(col) >= 2021))
    n = int(autumn["bars"].median())
    base = rolling(spx, n).drop_nulls().with_columns(year=pl.col("date").dt.year())
    base = base.filter(~pl.col("date").is_in(autumn["entry"].to_list()))
    short = lambda df: -df["ret"] - COST
    windows = {"1950-1989 + 2021 -> (judged, short)": compare(short(out_years(autumn)), -out_years(base)["ret"], (0.01, 30)),
               "author 1990-2020 (short)": compare(short(autumn.filter(pl.col("year").is_between(1990, 2020))),
                                                    -base.filter(pl.col("year").is_between(1990, 2020))["ret"])}
    m = int(year_end["bars"].median())
    ye_base = rolling(spx, m).drop_nulls().with_columns(year=pl.col("date").dt.year())
    windows["10 Oct -> 31 Dec, long, out of sample (reported)"] = compare(out_years(year_end)["ret"] - COST,
                                                                           out_years(ye_base)["ret"])
    return {"trades": {"autumn": autumn, "year_end": year_end}, "windows": windows, "window_bars": n}


def show(name, result):
    print(name)
    for w, s in result["windows"].items():
        print(f"  {w:46} n {s['cases']:4}  trade {s['trade_mean']:+.3%}  base {s['baseline_mean']:+.3%}  "
              f"edge {s['edge']:+.3%}  t {s['welch_t']:+.2f}  win {s['win_rate']:.0%}  {s.get('verdict', '')}")


def main(argv):
    qqq, spy, spx = load(ETF / "QQQ.csv"), load(ETF / "SPY.csv"), load(SPX, 1950)
    results = {"I-029": i029(qqq, spy), "I-033": i033(qqq, spy), "I-037": i037(spx)}
    for name, r in results.items():
        show(name, r)
    if "--live" not in argv:
        print(f"Would write numbers.json, Python trades to {OUT} and RealTest CSVs to {ETF / 'rt'}. Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps(
        {k: {"windows": r["windows"], **({"window_bars": r["window_bars"]} if "window_bars" in r else {})}
         for k, r in results.items()} | {"cost_round_trip": COST}, indent=2, default=float), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    for idea, r in results.items():
        for name, t in r["trades"].items():
            t.write_csv(OUT / f"python_{idea}_{name}.csv")
    (ETF / "rt").mkdir(exist_ok=True)
    for name, d in (("QQQ", qqq), ("SPY", spy), ("SPX", spx)):
        d.with_columns(volume=pl.lit(0)).write_csv(ETF / "rt" / f"{name}.csv", date_format="%Y-%m-%d")
    print("Wrote numbers.json, Python trades and RealTest CSVs.")


if __name__ == "__main__":
    main(sys.argv[1:])
