"""I-065: how far the judged gap can be trusted. Looked at after the run, reported only; no verdict rests on it.

    C:\\Python311\\python.exe scrutiny.py          # prints the results, writes nothing
    C:\\Python311\\python.exe scrutiny.py --live   # also writes scrutiny.json

Pays the bill rate on the baseline's idle money, measures the scale on monthly instead of daily swings, sets the
best months beside equal weight's, and asks which differences are larger than luck: before against after 2014, and
one step of the ladder against another.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import bar  # noqa: E402
import proxies  # noqa: E402
import rules  # noqa: E402
import run  # noqa: E402
from data import wide  # noqa: E402

ULRICH = (date(2015, 1, 1), date(2024, 1, 1))   # the years his second post gives
TEST_NUMBER = 16                           # PLAN.md: the 16th test on the site
SEED, DRAWS = 2026, 10_000
STEPS = {"top five equal against all ten equal": ("35.5 top 5, equal", "35.2 equal weight"),
         "all ten risk-sized against all ten equal": ("35.3 each fund 1% a day", "35.2 equal weight"),
         "all ten minimum variance against all ten equal": ("35.4 minimum variance", "35.2 equal weight"),
         "top five risk-sized against top five equal": ("35.6 top 5, 1% a day each", "35.5 top 5, equal"),
         "top five minimum variance against top five equal": ("35.7 top 5, minimum variance", "35.5 top 5, equal"),
         "top five risk-sized against all ten risk-sized": ("35.6 top 5, 1% a day each", "35.3 each fund 1% a day"),
         "top five minimum variance against all ten minimum variance": ("35.7 top 5, minimum variance", "35.4 minimum variance")}


def sharpe(months):
    return months.mean(axis=-1) / months.std(axis=-1, ddof=1) * np.sqrt(12)


def sharpe_over_bills(daily, bills, period):
    return float(sharpe(run.month_returns(daily, period) - run.month_returns(bills, period)))


def regression(aaa, ew, bills, period):
    """The portfolio's monthly return over bills against equal weight's: the slope, and the gap a year it leaves with its t."""
    y, x = (run.month_returns(d, period) - run.month_returns(bills, period) for d in (aaa, ew))
    design = np.column_stack([np.ones(len(x)), x])
    (gap, slope), *_ = np.linalg.lstsq(design, y, rcond=None)
    left = y - design @ np.array([gap, slope])
    se = np.sqrt(left @ left / (len(y) - 2) * np.linalg.inv(design.T @ design)[0, 0])
    return {"slope": float(slope), "gap_year": float(gap * 12), "t": float(gap / se)}


def share_of_log_growth(daily, period, best):
    """The share of the period's log growth made in its `best` best months."""
    logs = np.sort(np.log1p(run.month_returns(daily, period)))[::-1]
    return float(logs[:best].sum() / logs.sum())


def fall_t(before, after):
    """t of the drop in the mean monthly gap between two separate stretches (variances not assumed equal)."""
    se = np.sqrt(before.var(ddof=1) / len(before) + after.var(ddof=1) / len(after))
    return float((before.mean() - after.mean()) / se)


def sharpe_gap(a, b, seed=SEED, draws=DRAWS):
    """Sharpe of a minus Sharpe of b on the same months, and its standard error from redrawing those months."""
    picks = np.random.default_rng(seed).integers(0, len(a), size=(draws, len(a)))
    return {"gap": float(sharpe(a) - sharpe(b)), "se": float((sharpe(a[picks]) - sharpe(b[picks])).std(ddof=1))}


def scale_checks(aaa, ew, bills):
    """The judged gap with idle money paid or not, at each way of setting the scale."""
    def monthly_swings(period):
        a, e = (run.month_returns(x, period) for x in (aaa, ew))
        return float(a.std(ddof=1) / e.std(ddof=1))
    realised = run.stats(aaa, run.JUDGED)["vol"] / run.stats(ew, run.JUDGED)["vol"]
    ratios = {"judged (daily swings, 2007-14)": run.RATIO,
              "monthly swings, 2007-14": monthly_swings(run.BOOK),
              "daily swings, after 2014": realised, "monthly swings, after 2014": monthly_swings(run.JUDGED)}
    return {name: {"ratio": ratio, "idle earns nothing": run.edge(aaa, ew, run.JUDGED, ratio),
                   "idle earns bills": run.edge(aaa, ew, run.JUDGED, ratio, bills)} for name, ratio in ratios.items()}


def without_five(aaa, ew):
    """The judged gap a year without its own best five months, without its worst five, and without the portfolio's best five."""
    a, e = (run.month_returns(x, run.JUDGED) for x in (aaa, ew))
    gap = a - run.RATIO * e
    ranked = np.sort(gap)
    return {"the gap's best 5": float(ranked[:-5].mean() * 12), "the gap's worst 5": float(ranked[5:].mean() * 12),
            "the portfolio's best 5": float(gap[np.argsort(a)[:-5]].mean() * 12)}


def ulrich_years(closes):
    """Growth a year over the years Ulrich extended his rebuild to: on the book's terms, and with our fills and costs."""
    return {name: {"aaa": run.stats(run.strategy(closes, lag=lag, cost=cost)[0], ULRICH)["cagr"],
                   "ew": run.stats(run.equal_weight(closes, lag=lag, cost=cost), ULRICH)["cagr"]}
            for name, lag, cost in (("the signal close, no costs", 0, 0.0), ("the next close, 0.05% to buy and sell", run.LAG, run.COST))}


def fall_by_fund(closes, targets, first, last):
    """Each fund's weight times its daily return, added up over the days `first` to `last`, before costs."""
    names, days = rules.assets(closes), closes["date"].to_list()
    price = closes.select(names).to_numpy()
    traded = {days.index(d) + run.LAG: np.array([w.get(a, 0.0) for a in names]) for d, w in targets.items() if days.index(d) + run.LAG < len(days)}
    held, total = np.zeros(len(names)), np.zeros(len(names))
    for i in range(1, len(days)):
        made = held * np.nan_to_num(price[i] / price[i - 1] - 1)
        if first <= days[i] <= last:
            total += made
        held = traded[i] if i in traded else (held + made) / (1 + made.sum())
    return dict(zip(names, total.tolist()))


def main(live):
    closes = wide(pl.read_csv(HERE / "markets.csv"))
    aaa, targets = run.strategy(closes)
    ew = run.equal_weight(closes)
    bills = pl.DataFrame({"date": closes["date"], "ret": proxies.bill_rate(closes["date"])})
    judged = run.edge(aaa, ew, run.JUDGED)
    months = {name: run.month_returns(run.strategy(closes, top_n, weigher)[0], run.JUDGED)
              for name, (top_n, weigher) in run.LADDER.items()}
    funds_held = [sum(w > 0.02 for w in t.values()) for t in run.weights_held(targets, run.JUDGED)]
    gaps = [run.month_returns(aaa, p) - run.RATIO * run.month_returns(ew, p) for p in (run.BOOK, run.JUDGED)]
    paid = run.month_returns(bills, run.JUDGED)
    n = {"bills_a_year": float(run.month_returns(bills, run.JUDGED).mean() * 12),
         "scale": scale_checks(aaa, ew, bills),
         "sharpe_over_bills": {"aaa": sharpe_over_bills(aaa, bills, run.JUDGED),
                               "ew": sharpe_over_bills(ew, bills, run.JUDGED)},
         "regression": regression(aaa, ew, bills, run.JUDGED),
         "sharpe_over_bills_by_step": {name: float(sharpe(m - run.month_returns(bills, run.JUDGED))) for name, m in months.items()}
         | {"US stocks (VTI)": sharpe_over_bills(run.equal_weight(closes, names=["VTI"]), bills, run.JUDGED),
            "60% VTI / 40% IEF, monthly": sharpe_over_bills(run.equal_weight(closes, names=["VTI", "IEF"], weights={"VTI": 0.6, "IEF": 0.4}),
                                                           bills, run.JUDGED)},
         "bills_compound_a_year": run.month_end_stats(bills, run.JUDGED)["cagr"],
         "share_of_log_growth": {name: {str(k): share_of_log_growth(d, run.JUDGED, k) for k in (3, 5, 10)}
                                 for name, d in (("aaa", aaa), ("ew", ew))},
         "fall_t": fall_t(*gaps),
         "gap_without": without_five(aaa, ew), "2015_to_2023": ulrich_years(closes),
         "detectable_gap_month_at_spread_after_2014": bar.detectable_edge(
             judged["sd_month"] / np.sqrt(judged["months"]), TEST_NUMBER),
         "fall_2021_22_by_fund": fall_by_fund(closes, targets, date(2021, 11, 10), date(2022, 10, 20)),
         "months_holding_two_or_fewer": sum(h <= 2 for h in funds_held),
         "steps": {name: sharpe_gap(months[a], months[b]) for name, (a, b) in STEPS.items()},
         "steps_over_bills": {name: sharpe_gap(months[a] - paid, months[b] - paid) for name, (a, b) in STEPS.items()}}
    print(json.dumps(n, indent=1))
    if live:
        (HERE / "scrutiny.json").write_text(json.dumps(n, indent=1), encoding="utf-8")
        print(f"Wrote {HERE / 'scrutiny.json'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
