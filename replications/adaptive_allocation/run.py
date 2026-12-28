"""I-065 Adaptive Asset Allocation: the judged line of PLAN.md and the reported results of page 1 (sections 1-6).

    C:\\Python311\\python.exe run.py          # prints every result, writes nothing
    C:\\Python311\\python.exe run.py --live   # also writes numbers.json and the daily returns (data/rt/aaa_out/)

Reads only the dated copy data/rt/aaa_2026-12-09/ (data.py). Settings and the judged line are PLAN.md's; the
settings grid and the overfitting checks are in robustness.py.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import perf  # noqa: E402
import rules  # noqa: E402
from data import monthly, wide  # noqa: E402

OUT = HERE.parents[1] / "data" / "rt" / "aaa_out"
FILES = HERE.parents[1] / "docs" / "files" / "I-065"           # published with the review
COST, LAG = 0.00025, 1                     # 0.05% to buy and sell, 0.025% each way; the next close
PLAN_COST = 0.001                          # PLAN.md had 0.10% each way, for a spread the closing auction doesn't charge
RATIO = 0.6159                             # PLAN.md: the baseline's scale, fixed from 2007-06 -> 2014-12
BAR = 2.73                                 # tools/bar.py 16
BOOK = (date(2007, 6, 1), date(2015, 1, 1))
JUDGED = (date(2015, 1, 1), date(2026, 12, 1))
PERIODS = {"2007-06 to 2014 (book years)": BOOK, "2015 to 2026-11 (after the book)": JUDGED,
           "2012-06 to 2026-11 (after the white paper)": (date(2012, 6, 1), JUDGED[1]),
           "2015 to 2020": (date(2015, 1, 1), date(2021, 1, 1)), "2021 to 2026-11": (date(2021, 1, 1), JUDGED[1])}
LADDER = {"35.2 equal weight": (10, "equal"), "35.3 each fund 1% a day": (10, "vol_sized"),
          "35.4 minimum variance": (10, "min_variance"), "35.5 top 5, equal": (5, "equal"),
          "35.6 top 5, 1% a day each": (5, "vol_sized"), "35.7 top 5, minimum variance": (5, "min_variance")}
KEEP = ("cagr", "vol", "sharpe", "sortino", "max_dd", "calmar", "ulcer", "longest_dd_days", "best_year",
        "worst_year")


def month_ends(closes):
    return [d for d in rules.signal_dates(closes["date"]) if d < JUDGED[1]]


def equal_weight(closes, every=1, lag=LAG, cost=COST, names=None, weights=None):
    """Fixed weights (equal unless given), rebalanced at every `every`-th month end."""
    names = names or rules.assets(closes)
    w = weights or {a: 1 / len(names) for a in names}
    return rules.backtest(closes, {d: w for d in month_ends(closes)[::every]}, cost, lag)


def strategy(closes, top_n=5, weigher="min_variance", dates=None, lag=LAG, cost=COST, vol_target=None,
             mom_days=126, cov_days=60):
    targets = rules.schedule(closes, top_n, mom_days, cov_days, weigher,
                             dates=dates or month_ends(closes), vol_target=vol_target)
    return rules.backtest(closes, targets, cost, lag), targets


def stats(daily, period):
    s = perf.stats(perf.between(daily, *period))
    return {k: s[k] for k in KEEP}


def month_end_stats(daily, period):
    """The book's yardstick: one value a month. Growth a year, swings of the monthly returns, growth over swings (the
    book's Sharpe ratio), and the worst fall between month ends."""
    r = month_returns(daily, period)
    wealth = np.concatenate([[1.0], np.cumprod(1 + r)])
    grown, swings = float(wealth[-1] ** (12 / len(r)) - 1), float(r.std(ddof=1) * np.sqrt(12))
    return {"cagr": grown, "vol": swings, "sharpe": grown / swings,
            "max_dd": float((wealth / np.maximum.accumulate(wealth) - 1).min())}


def month_returns(daily, period):
    return monthly(perf.between(daily, *period))["r"].to_numpy()


def edge(daily, base, period, ratio=RATIO, bills=None):
    """PLAN.md's measure: monthly return minus ratio x the baseline's, its mean a year and its t.

    The scaled baseline leaves 1 - ratio of its money idle. PLAN.md has it earn nothing; `bills` (daily bill
    returns, a frame like `daily`) pays it the bill rate instead.
    """
    d = month_returns(daily, period) - ratio * month_returns(base, period)
    if bills is not None:
        d = d - (1 - ratio) * month_returns(bills, period)
    t = float(d.mean() / d.std(ddof=1) * np.sqrt(len(d)))
    return {"months": len(d), "edge_year": float(d.mean() * 12), "t": t, "sd_month": float(d.std(ddof=1))}


def verdict(e):
    if e["edge_year"] >= 0.02 and e["t"] >= BAR:
        return "Tradeable"
    return "Marginal" if e["edge_year"] > 0 else "Avoid"


def orders_a_year(targets, period):
    """Funds bought or sold at each rebalance (all held before or after: drift makes every holding trade)."""
    dates = sorted(d for d in targets if period[0] <= d < period[1])
    prev, n = set(), 0
    for d in dates:
        now = {a for a, w in targets[d].items() if w >= rules.CRUMB}
        n += len(prev | now)
        prev = now
    return n / ((period[1] - period[0]).days / 365.25)


def weights_held(targets, period):
    """The weights held in each month of `period`: a month's weights are set at the last close of the month before."""
    after = lambda d: date(d.year + d.month // 12, d.month % 12 + 1, 1)
    return [w for d, w in sorted(targets.items()) if period[0] <= after(d) < period[1]]


def turnover_a_year(daily, period):
    p = perf.between(daily, *period)
    return float(p["turnover"].sum() / ((period[1] - period[0]).days / 365.25))


def yearly(daily):
    return {int(y): float(r) for y, r in daily.group_by(y=pl.col("date").dt.year())
            .agg(r=(1 + pl.col("ret")).product() - 1).sort("y").iter_rows()}


def main(live):
    markets = pl.read_csv(HERE / "markets.csv")
    closes = wide(markets)
    n = {"data": {"first_common_day": str(closes["date"][0]), "last_day": str(closes["date"][-1])}}
    aaa, targets = strategy(closes)
    ew = equal_weight(closes)

    # The judged line
    j = edge(aaa, ew, JUDGED)
    n["judged"] = {**j, "verdict": verdict(j), "bar": BAR, "ratio": RATIO}
    print(f"JUDGED 2015-01 -> 2026-11: edge {j['edge_year']:+.2%} a year, t {j['t']:.2f} over {j['months']} "
          f"months (bar {BAR}) -> {n['judged']['verdict']}")
    # Reported beside the verdict (independent check, 2026-12-09): the fixed scale was set on 2007-14, when
    # equal weight was far more volatile; at the volatility ratio actually seen after 2014 the edge shrinks.
    realised = stats(aaa, JUDGED)["vol"] / stats(ew, JUDGED)["vol"]
    at_realised = edge(aaa, ew, JUDGED, ratio=realised)
    a_m, e_m = (monthly(perf.between(x, *JUDGED))["r"].to_numpy() for x in (aaa, ew))
    n["judged"]["at_realised_ratio"] = {"ratio": realised, **at_realised,
                                        "break_even_ratio": float(a_m.mean() / e_m.mean())}
    print(f"  at the ratio seen after 2014 ({realised:.3f}): edge {at_realised['edge_year']:+.2%}, "
          f"t {at_realised['t']:.2f}; the edge is zero at a ratio of {a_m.mean() / e_m.mean():.3f}")

    # How many funds it really holds, and how much of the judged edge rests on its best months (standard 17)
    held = [sum(w > 0.02 for w in t.values()) for t in weights_held(targets, JUDGED)]
    a_m, e_m = (monthly(perf.between(x, *JUDGED))["r"].to_numpy() for x in (aaa, ew))
    d_m = np.sort(a_m - RATIO * e_m)
    n["holdings"] = {"mean_funds_over_2pct": float(np.mean(held)),
                     "share_months_3_or_fewer": float(np.mean(np.array(held) <= 3))}
    largest = np.array([max(t.values()) for t in weights_held(targets, JUDGED)])
    n["holdings"] |= {"months_one_fund_70pct_or_more": int((largest >= 0.70).sum()), "median_largest": float(np.median(largest)),
                      "largest_ever": {"signal": str(max(targets, key=lambda d: max(targets[d].values()))),
                                       "weight": float(max(max(t.values()) for t in targets.values()))}}
    plain = a_m - e_m
    n["judged"]["not_scaled"] = {"edge_year": float(plain.mean() * 12), "t": float(plain.mean() / plain.std(ddof=1) * np.sqrt(len(plain)))}
    n["month_end"] = {p: {"aaa": month_end_stats(aaa, per), "ew": month_end_stats(ew, per)} for p, per in PERIODS.items()}
    print(f"  one fund at 70% or more in {(largest >= 0.70).sum()} of {len(largest)} months, typical largest {np.median(largest):.0%}; "
          f"no scale at all: {n['judged']['not_scaled']['edge_year']:+.2%} a year, t {n['judged']['not_scaled']['t']:.2f}; "
          f"worst fall at month ends {n['month_end']['2015 to 2026-11 (after the book)']['aaa']['max_dd']:.1%}")
    n["best_months"] = {f"without_best_{k}": {"edge_year": float(d_m[:-k].mean() * 12),
                                              "t": float(d_m[:-k].mean() / d_m[:-k].std(ddof=1) * np.sqrt(len(d_m) - k))}
                        for k in (3, 5, 10)}
    print(f"  holds on average {np.mean(held):.1f} funds over 2%; 3 or fewer in {np.mean(np.array(held) <= 3):.0%} "
          f"of months; without the best 5 months: edge {n['best_months']['without_best_5']['edge_year']:+.2%}")

    # 1. The ladder: the book's basis (signal close, no costs) and ours (next close, 0.05% to buy and sell)
    n["ladder"] = {}
    runs = {"US stocks (VTI)": {"book": equal_weight(closes, names=["VTI"], cost=0.0, lag=0),
                                "ours": equal_weight(closes, names=["VTI"])}}
    for name, (top_n, w) in LADDER.items():
        runs[name] = {"book": strategy(closes, top_n, w, lag=0, cost=0.0)[0], "ours": strategy(closes, top_n, w)[0]}
    for name, r in runs.items():
        n["ladder"][name] = {basis: {p: stats(r[basis], per) for p, per in PERIODS.items()} for basis in r}
    print("\nLADDER (CAGR / vol / Sharpe / max DD)")
    for p in ("2007-06 to 2014 (book years)", "2015 to 2026-11 (after the book)"):
        for basis in ("book", "ours"):
            print(f"  {p}, {basis} basis")
            for name in runs:
                s = n["ladder"][name][basis][p]
                print(f"    {name:30} {s['cagr']:6.1%} {s['vol']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:7.1%}")

    # 2. Periods and years
    n["periods"] = {p: {"aaa": stats(aaa, per), "ew": stats(ew, per), "edge": edge(aaa, ew, per)}
                    for p, per in PERIODS.items()}
    n["yearly"] = {"aaa": yearly(aaa), "ew": yearly(ew)}
    print("\nPERIODS (edge a year, t)")
    for p, v in n["periods"].items():
        print(f"  {p:42} AAA {v['aaa']['cagr']:6.1%} Sharpe {v['aaa']['sharpe']:.2f} | EW {v['ew']['cagr']:6.1%} "
              f"Sharpe {v['ew']['sharpe']:.2f} | edge {v['edge']['edge_year']:+.2%} t {v['edge']['t']:.2f}")

    # 3. Costs and fills
    n["costs"] = {"orders_a_year": orders_a_year(targets, JUDGED), "turnover_a_year": turnover_a_year(aaa, JUDGED),
                  "by_cost": {}}
    for c in (0.0, COST, 0.0005, PLAN_COST, 0.0025):
        e = edge(strategy(closes, cost=c)[0], equal_weight(closes, cost=c), JUDGED)
        n["costs"]["by_cost"][str(c)] = {"edge_year": e["edge_year"], "t": e["t"],
                                         "cagr": stats(strategy(closes, cost=c)[0], JUDGED)["cagr"]}
    e0, e1 = n["costs"]["by_cost"]["0.0"]["edge_year"], n["costs"]["by_cost"][str(PLAN_COST)]["edge_year"]
    n["costs"]["break_even_cost_side"] = PLAN_COST * e0 / (e0 - e1) if e0 > e1 else float("inf")
    for name, lag in (("signal_close_fill", 0), ("two_closes_later", 2), ("three_closes_later", 3)):
        moved = strategy(closes, lag=lag)[0]
        n["costs"][name] = {**edge(moved, equal_weight(closes, lag=lag), JUDGED), "cagr": stats(moved, JUDGED)["cagr"]}
    print(f"\nCOSTS: {n['costs']['orders_a_year']:.0f} orders a year, turnover {n['costs']['turnover_a_year']:.0%} "
          f"a year; break-even {2 * n['costs']['break_even_cost_side']:.2%} to buy and sell")
    for c, v in n["costs"]["by_cost"].items():
        print(f"  {2 * float(c):.2%} to buy and sell: CAGR {v['cagr']:.1%}, edge {v['edge_year']:+.2%} (t {v['t']:.2f})")
    for name in ("signal_close_fill", "two_closes_later", "three_closes_later"):
        e = n["costs"][name]
        print(f"  {name.replace('_', ' ')}: CAGR {e['cagr']:.1%}, edge {e['edge_year']:+.2%} (t {e['t']:.2f})")
    # Fills (standard 6): the next open instead of the next close, and the worst fills (every buy at the day's
    # high, every sale at its low), each applied to the portfolio and to equal weight alike
    ohlc = {f: wide(markets, field=f) for f in ("open", "high", "low")}
    assert all(f["date"].equals(closes["date"]) for f in ohlc.values())
    ew_targets = {d: {a: 1 / len(rules.assets(closes)) for a in rules.assets(closes)} for d in month_ends(closes)}
    for name, kw in (("next_open_fill", {"opens": ohlc["open"]}), ("worst_fill", {"worst": (ohlc["high"], ohlc["low"])}),
                     ("half_way_to_worst_fill", {"worst": [f.with_columns((f[a] + closes[a]) / 2 for a in rules.assets(closes))
                                                           for f in (ohlc["high"], ohlc["low"])]})):
        a = rules.backtest(closes, targets, COST, LAG, **kw)
        n["costs"][name] = {**edge(a, rules.backtest(closes, ew_targets, COST, LAG, **kw), JUDGED),
                            "cagr": stats(a, JUDGED)["cagr"], "sharpe": stats(a, JUDGED)["sharpe"]}
        print(f"  {name.replace('_', ' ')}: CAGR {n['costs'][name]['cagr']:.1%}, edge "
              f"{n['costs'][name]['edge_year']:+.2%} (t {n['costs'][name]['t']:.2f})")

    # Where the growth comes from (standard 17): share of the judged log growth from the best 3, 5, 10 months
    logs = np.sort(np.log1p(monthly(perf.between(aaa, *JUDGED))["r"].to_numpy()))[::-1]
    n["best_months"]["share_of_log_growth"] = {str(k): float(logs[:k].sum() / logs.sum()) for k in (3, 5, 10)}
    print(f"  best 3 / 5 / 10 months hold {[f'{v:.0%}' for v in n['best_months']['share_of_log_growth'].values()]} "
          f"of the judged log growth")

    # No future data (standard 10): weights set on or before each cut are unchanged when every later bar is gone.
    # Each cut is a signal day, so a rule that peeked at the next bar would find it missing and change.
    # The control: the same check on a copy of the rule that peeks one day ahead must find a change at each cut.
    n["no_future_data"] = {}
    honest = rules.window

    def peeking(c, on, days):
        end = c["date"].search_sorted(on, side="right") + 1
        return c.slice(end - days - 1, days + 1) if end > days else None

    cuts = [max(d for d in month_ends(closes) if d.year == year) for year in (2014, 2019, 2022)]
    for label, window in (("rule", honest), ("peeking_control", peeking)):
        rules.window = window
        try:
            full = rules.schedule(closes, 5, 126, 60, "min_variance", dates=month_ends(closes))
            for cut in cuts:
                short = rules.schedule(wide(markets, cut=cut), 5, 126, 60, "min_variance",
                                       dates=[d for d in month_ends(closes) if d <= cut])
                moved = [d for d in short if any(abs(short[d].get(x, 0) - full[d].get(x, 0)) > 1e-6
                                                 for x in set(short[d]) | set(full[d]))]
                n["no_future_data"].setdefault(label, {})[str(cut)] = {"signals": len(short), "changed": len(moved)}
        finally:
            rules.window = honest
    print(f"  no future data: {n['no_future_data']}")

    # 4. Just hold all ten: equal weight rebalanced every 1, 3, 6, 12 months; 60/40
    n["simple"] = {}
    simple = {f"equal weight, every {k} month{'s' if k > 1 else ''}": equal_weight(closes, every=k)
              for k in (1, 3, 6, 12)}
    simple["60% VTI / 40% IEF, monthly"] = equal_weight(closes, names=["VTI", "IEF"],
                                                        weights={"VTI": 0.6, "IEF": 0.4})
    simple["35.7 (the book's portfolio)"] = aaa
    print("\nSIMPLE ALTERNATIVES, 2015 -> 2026-11 (CAGR / vol / Sharpe / max DD / turnover a year)")
    for name, d in simple.items():
        s = stats(d, JUDGED)
        n["simple"][name] = {**s, "turnover_a_year": turnover_a_year(d, JUDGED),
                             "book_years": stats(d, BOOK)}
        print(f"  {name:34} {s['cagr']:6.1%} {s['vol']:6.1%} {s['sharpe']:5.2f} {s['max_dd']:7.1%} "
              f"{n['simple'][name]['turnover_a_year']:6.0%}")

    # 6. Weekly
    weeks = [d for d in rules.week_ends(closes["date"]) if d < JUDGED[1]]
    weekly = {"35.7 monthly": aaa, "35.7 weekly": strategy(closes, dates=weeks)[0],
              "35.7 weekly, 8% volatility cap": strategy(closes, dates=weeks, vol_target=0.08)[0],
              "35.7 monthly, 8% volatility cap": strategy(closes, vol_target=0.08)[0]}
    n["weekly"] = {}
    print("\nWEEKLY (CAGR / vol / Sharpe / max DD / turnover a year), book years | after the book")
    for name, d in weekly.items():
        b, a = stats(d, BOOK), stats(d, JUDGED)
        n["weekly"][name] = {"book_years": b, "after": a, "turnover_a_year": turnover_a_year(d, JUDGED),
                             "edge_after": edge(d, ew, JUDGED)}
        print(f"  {name:32} {b['cagr']:6.1%} {b['vol']:6.1%} {b['sharpe']:5.2f} {b['max_dd']:7.1%} | "
              f"{a['cagr']:6.1%} {a['vol']:6.1%} {a['sharpe']:5.2f} {a['max_dd']:7.1%} "
              f"{n['weekly'][name]['turnover_a_year']:6.0%}")

    if live:
        OUT.mkdir(parents=True, exist_ok=True)
        (HERE / "numbers.json").write_text(json.dumps(n, indent=1, default=str), encoding="utf-8")
        aaa.join(ew.select("date", ew="ret"), on="date").write_csv(OUT / "daily_aaa_ew.csv")
        FILES.mkdir(parents=True, exist_ok=True)
        rows = [{"signal_date": d, "fund": a, "weight": round(w, 4)} for d, t in sorted(targets.items())
                for a, w in sorted(t.items(), key=lambda x: -x[1]) if d < JUDGED[1] and w >= 0.0005]
        pl.DataFrame(rows).write_csv(FILES / "weights.csv")
        listed = rules.trades(closes, targets).filter(pl.col("signal") < JUDGED[1])
        listed.select(fund="market", signal="signal", entry="entry", entry_close=pl.col("entry_close").round(4), exit="exit",
                      exit_close=pl.col("exit_close").round(4), weight=pl.col("weight").round(4), ret=pl.col("ret").round(6)
                      ).write_csv(FILES / "trades.csv")
        n_days = aaa.join(ew.select("date", ew="ret"), on="date").filter(pl.col("date").is_between(BOOK[0], JUDGED[1], closed="left"))
        n_days.select("date", portfolio=pl.col("ret").round(8), ten_held_equally=pl.col("ew").round(8)).write_csv(FILES / "daily_returns.csv")
        print(f"\nWrote {HERE / 'numbers.json'} and {OUT / 'daily_aaa_ew.csv'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
