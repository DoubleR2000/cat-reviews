"""I-065, the book's years from 1995: the ladder of Figs 35.2-35.7 on stand-ins spliced before each ETF.

    C:\\Python311\\python.exe reproduce_1995.py          # prints everything, writes nothing
    C:\\Python311\\python.exe reproduce_1995.py --live   # also writes reproduce_1995.json

Reported only: the judged line, its verdict and PLAN.md are untouched. Each fund is its ETF from the ETF's first
day and its stand-in (proxies.py) before, scaled to meet it. RWX has no stand-in: it is not ranked until it
starts (2006-12), so until then the top 5 come from nine. Book's basis: traded at the signal close, no costs.
"""
import json
import sys
from datetime import date
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import proxies  # noqa: E402
import rules  # noqa: E402
import run  # noqa: E402
from data import load  # noqa: E402

FULL = (date(1995, 1, 1), date(2015, 1, 1))
PRIMER = (date(1995, 1, 1), date(2012, 6, 1))     # the primer's first version is dated 2012; its end is not stated
PERIODS = {"1995 to 2014 (the book)": FULL, "1995 to 2012-05 (the primer)": PRIMER,
           "2007-06 to 2014 (our ETF years)": run.BOOK, "1995 to 2006 (stand-ins only)": (FULL[0], date(2007, 1, 1))}
# (CAGR, Sharpe, worst fall) read from the book's tables, 1995-2014; the primer's Exhibit 5 for 35.7 only
BOOK = {"35.2 equal weight": (0.081, 0.72, -0.392), "35.3 each fund 1% a day": (0.085, 0.99, -0.242),
        "35.4 minimum variance": (0.081, 1.39, -0.066), "35.5 top 5, equal": (0.130, 1.17, -0.217),
        "35.6 top 5, 1% a day each": (0.140, 1.41, -0.148), "35.7 top 5, minimum variance": (0.150, 1.60, -0.088)}
PRIMER_357 = (0.154, 1.71, -0.16)
# (momentum days, covariance days, volatility days): ours; the authors' 2012 GestaltU post (6-month correlations,
# 60-day volatility); Allocate Smartly's reading (20-day volatility); Varadi's 2012 post on the white paper
# ("120-day" momentum, minimum variance with "an approximate lookback of 20 days")
# The last three: a decay-weighted covariance (our reading of Varadi's "weighted version of minimum-variance",
# average day 20 days old, set once, not tuned) and Varadi's MVA heuristic (CSSA, April 2013) on his spreadsheet's
# 20-day window and on our 60-day one.
READINGS = {"60-day covariance (ours)": dict(mom_days=126, cov_days=60),
            "6-month correlations, 60-day volatility": dict(mom_days=126, cov_days=126, vol_days=60),
            "6-month correlations, 20-day volatility": dict(mom_days=126, cov_days=126, vol_days=20),
            "120-day momentum, 20-day covariance (Varadi)": dict(mom_days=120, cov_days=20),
            "6-month covariance weighted to an average age of 20 days": dict(mom_days=126, cov_days=126, mean_age=20),
            "Varadi's MVA, 20-day covariance": dict(mom_days=126, cov_days=20, weigher="mva"),
            "Varadi's MVA, 60-day covariance": dict(mom_days=126, cov_days=60, weigher="mva")}
AFTER = (date(2015, 1, 1), date(2026, 12, 1))
FULL_NAME = "1995 to 2014 (the book)"


def splice(etf, stand_in):
    """`etf` (date, close) from its first day, `stand_in` before it, scaled to meet the ETF on that day."""
    first = etf["date"][0]
    meet = stand_in.filter(pl.col("date") <= first)["close"][-1]
    before = stand_in.filter(pl.col("date") < first).with_columns(pl.col("close") * etf["close"][0] / meet)
    return pl.concat([before, etf]).sort("date")


def spliced(row):
    """The ETF's total-return closes, with its stand-in (proxies.STAND_IN) before the ETF's first day."""
    etf = load(row).select("date", "close")
    name = proxies.STAND_IN[row["ticker"]]
    return etf if name is None else splice(etf, proxies.stand_in(name))


def closes_1995():
    """One wide frame on US stock-market days from 1994; a fund missing a day carries its last close, and a fund
    not yet started stays empty."""
    markets = pl.read_csv(HERE / "markets.csv")
    series = {r["ticker"]: spliced(r) for r in markets.iter_rows(named=True)}
    out = series["VTI"].rename({"close": "VTI"}).filter(pl.col("date") >= date(1994, 5, 4))
    for t, s in series.items():
        if t != "VTI":
            out = out.join(s.rename({"close": t}), on="date", how="left")
    return out.sort("date").with_columns(pl.exclude("date").forward_fill())


def book_basis(closes, top_n, weigher, cov_days=60, vol_days=None, mom_days=126, mean_age=None, cash=None,
               lag=0, cost=0.0):
    """Signal-close trades and no costs (the book's terms) unless `lag` / `cost` say otherwise; `cash`: a daily
    rate per row of `closes` earned on money not invested."""
    targets = rules.schedule(closes, top_n, mom_days, cov_days, weigher, dates=run.month_ends(closes),
                             vol_days=vol_days, mean_age=mean_age)
    return rules.backtest(closes, targets, cost, lag, cash=cash)


def legs(daily, days=(date(2009, 12, 2), date(2009, 12, 31), date(2010, 2, 8))):
    """The second of the two worst falls, cut at the month end inside it: each leg, then the whole."""
    def fall(a, b):
        return float((1 + daily.filter((pl.col("date") > a) & (pl.col("date") <= b))["ret"]).product() - 1)
    top, middle, low = days
    return {"to the month end": fall(top, middle), "after it": fall(middle, low), "whole": fall(top, low)}


def main(live):
    closes = closes_1995()
    print(f"Data {closes['date'][0]} -> {closes['date'][-1]}; RWX from "
          f"{closes.filter(pl.col('RWX').is_not_null())['date'][0]}")
    out = {"ladder": {}, "ladder_month_end": {}, "readings": {}, "ladder_with_cash": {}}
    bills = proxies.bill_rate(closes["date"])
    for name, (top_n, w) in run.LADDER.items():
        daily = book_basis(closes, top_n, w)
        out["ladder"][name] = {p: run.stats(daily, per) for p, per in PERIODS.items()}
        out["ladder_month_end"][name] = {p: run.month_end_stats(daily, per) for p, per in PERIODS.items()}
        paid = book_basis(closes, top_n, w, cash=bills)
        out["ladder_with_cash"][name] = {p: run.stats(paid, per) for p, per in PERIODS.items()}
    out["fall_of_2009_10"] = legs(book_basis(closes, 5, "min_variance"))
    print(f"\nFALL of 2009-10, daily closes: {out['fall_of_2009_10']}")
    print("\nLADDER, book's basis: ours (CAGR / Sharpe / worst fall) beside the book's 1995-2014")
    for p in PERIODS:
        print(f"  {p}")
        for name, s in ((n, out["ladder"][n][p]) for n in run.LADDER):
            ref = BOOK[name] if p == list(PERIODS)[0] else None
            print(f"    {name:30} {s['cagr']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:7.1%}"
                  + (f"   book {ref[0]:.1%} {ref[1]:.2f} {ref[2]:.1%}" if ref else ""))
    print("\n  the same at month ends, 1995-2014 (growth / growth over swings / worst fall between month ends)")
    for name in run.LADDER:
        s, ref = out["ladder_month_end"][name][FULL_NAME], BOOK[name]
        print(f"    {name:30} {s['cagr']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:7.1%}   book {ref[0]:.1%} {ref[1]:.2f} {ref[2]:.1%}")
    print(f"  primer, 35.7 (1995 to its date): {PRIMER_357[0]:.1%} {PRIMER_357[1]:.2f} {PRIMER_357[2]:.0%}")
    print("\nWITH INTEREST ON CASH (13-week T-bill), 1995-2014, book's basis")
    for name in run.LADDER:
        a, b = out["ladder"][name][FULL_NAME], out["ladder_with_cash"][name][FULL_NAME]
        print(f"    {name:30} {a['cagr']:6.1%} -> {b['cagr']:6.1%}, Sharpe {a['sharpe']:.2f} -> {b['sharpe']:.2f}")
    ew_after = run.equal_weight(closes.filter(pl.col("date") >= date(2007, 1, 1)))   # all ten trade
    print("\n35.7 UNDER EACH READING: book's basis 1995-2014; after the book on the judged terms (next close, 0.05% to buy and sell)")
    for name, kw in READINGS.items():
        kw = {"weigher": "min_variance", **kw}
        daily = book_basis(closes, 5, **kw)
        s = {p: run.stats(daily, per) for p, per in PERIODS.items()}
        judged_terms = book_basis(closes, 5, lag=run.LAG, cost=run.COST, **kw)
        s["after"] = run.stats(judged_terms, AFTER)
        s["after_edge"] = run.edge(judged_terms, ew_after, AFTER)
        s["2008"] = run.stats(daily, (date(2008, 1, 1), date(2009, 1, 1)))
        out["readings"][name] = s
        full, y8 = s[list(PERIODS)[0]], s["2008"]
        print(f"  {name:58} 1995-2014 {full['cagr']:.1%} Sharpe {full['sharpe']:.2f} worst {full['max_dd']:.1%};"
              f" 2008 {y8['cagr']:+.1%}; after: {s['after']['cagr']:.1%}, Sharpe {s['after']['sharpe']:.2f},"
              f" worst {s['after']['max_dd']:.1%}, gap {s['after_edge']['edge_year']:+.2%} t {s['after_edge']['t']:.2f}")
    if live:
        (HERE / "reproduce_1995.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
        print(f"\nWrote {HERE / 'reproduce_1995.json'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
