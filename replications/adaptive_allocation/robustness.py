"""I-065 page 1, sections 7-8: do the settings matter, and is there a whiff of overfitting? Reported, never judged.

    C:\\Python311\\python.exe robustness.py          # prints the results, writes nothing
    C:\\Python311\\python.exe robustness.py --live   # also writes robustness.json

7. The grid: momentum 21-252 days x top 2-7 x covariance 20-250 days x the trading day after month end the
   signal is taken (0, 5, 10, 15). The book's setting (126, 5, 60, 0) is one point in it.
8. Random universes: 1,000 draws of 10 funds from the 35 in wider.csv (the book's 10 plus 25 US-listed ETFs
   trading by 2006), each run with the book's rule and beside its own equal weight.
All runs: next close, 0.05% to buy and sell, as the judged line. Periods: 2007-06 -> 2014 and 2015 -> 2026-11.
"""
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import perf  # noqa: E402
import rules  # noqa: E402
from data import wide  # noqa: E402
from run import BOOK, COST, JUDGED, LAG, month_ends  # noqa: E402

MOM, TOP, COV, OFFSET = (21, 63, 126, 189, 252), (2, 3, 4, 5, 6, 7), (20, 60, 120, 250), (0, 5, 10, 15)
BOOK_POINT = (126, 5, 60, 0)
DRAWS, SEED = 1000, 2026
_closes = None


def _init(closes):
    global _closes
    _closes = closes


def shifted(dates, signals, k):
    """Each signal moved `k` trading days later."""
    ix = {d: i for i, d in enumerate(dates)}
    return [dates[ix[s] + k] for s in signals if ix[s] + k < len(dates)]


def sharpes(daily):
    return {name: perf.stats(perf.between(daily, *per))["sharpe"] for name, per in (("book", BOOK), ("after", JUDGED))}


def grid_point(point):
    mom, top_n, cov, k = point
    dates = shifted(_closes["date"].to_list(), month_ends(_closes), k)
    targets = rules.schedule(_closes, top_n, mom, cov, "min_variance", dates=dates)
    return point, sharpes(rules.backtest(_closes, targets, COST, LAG))


def universe(names):
    c = _closes.select("date", *names)
    aaa = rules.backtest(c, rules.schedule(c, 5, 126, 60, "min_variance", dates=month_ends(c)), COST, LAG)
    ew = rules.backtest(c, {d: {a: 0.1 for a in names} for d in month_ends(c)}, COST, LAG)
    return names, {"aaa": sharpes(aaa), "ew": sharpes(ew)}


def rank_of(value, values):
    """Share of `values` below `value` (0 = worst, 1 = best)."""
    return float(np.mean(np.asarray(values) < value))


def spearman(a, b):
    ra, rb = (np.argsort(np.argsort(x)) for x in (a, b))
    return float(np.corrcoef(ra, rb)[0, 1])


def run_all(fn, items, closes):
    with ProcessPoolExecutor(max_workers=6, initializer=_init, initargs=(closes,)) as pool:
        return list(pool.map(fn, items, chunksize=4))


def main(live):
    n = {}
    book10 = pl.read_csv(HERE / "markets.csv")["ticker"].to_list()
    closes = wide(pl.read_csv(HERE / "markets.csv"))
    grid = run_all(grid_point, list(itertools.product(MOM, TOP, COV, OFFSET)), closes)
    book_s = [g[1]["book"] for g in grid]
    after_s = [g[1]["after"] for g in grid]
    me = dict(grid)[BOOK_POINT]
    best = max(grid, key=lambda g: g[1]["book"])
    n["grid"] = {"runs": len(grid), "book_point": me,
                 "book_point_rank": {"book": rank_of(me["book"], book_s), "after": rank_of(me["after"], after_s)},
                 "sharpe_range": {"book": [min(book_s), float(np.median(book_s)), max(book_s)],
                                  "after": [min(after_s), float(np.median(after_s)), max(after_s)]},
                 "rank_correlation_book_vs_after": spearman(book_s, after_s),
                 "best_in_book_years": {"point": best[0], **best[1]},
                 "points": [{"mom": p[0], "top": p[1], "cov": p[2], "offset": p[3], **s} for p, s in grid]}
    n["grid"]["counts"] = {"book_point_beats": {"book": int(sum(v < me["book"] for v in book_s)),
                                                "after": int(sum(v < me["after"] for v in after_s))},
                           "best_book_beats_after": int(sum(v < best[1]["after"] for v in after_s))}
    by = lambda i, vals: {v: float(np.median([s["after"] for p, s in grid if p[i] == v])) for v in vals}
    n["grid"]["median_after_by"] = {"mom": by(0, MOM), "top": by(1, TOP), "cov": by(2, COV), "offset": by(3, OFFSET)}
    g = n["grid"]
    print(f"GRID: {g['runs']} settings. Sharpe min / median / max: book years {g['sharpe_range']['book']}, "
          f"after {g['sharpe_range']['after']}")
    print(f"  the book's setting: {me}; better than {g['book_point_rank']['book']:.0%} of settings in the book "
          f"years, {g['book_point_rank']['after']:.0%} after")
    print(f"  rank correlation, book years vs after: {g['rank_correlation_book_vs_after']:.2f}")
    print(f"  best setting in the book years {best[0]}: Sharpe {best[1]['book']:.2f} then {best[1]['after']:.2f} after")
    print(f"  median Sharpe after, by setting: {g['median_after_by']}")

    every = wide(pl.read_csv(HERE / "wider.csv"))
    names = [c for c in every.columns if c != "date"]
    rng = np.random.default_rng(SEED)
    draws = [sorted(rng.choice(names, 10, replace=False).tolist()) for _ in range(DRAWS)]
    uni = run_all(universe, draws, every)
    _init(every)
    mine = universe(book10)[1]
    gap = lambda r, p: r["aaa"][p] - r["ew"][p]
    n["universes"] = {"draws": DRAWS, "seed": SEED, "pool": names, "book_universe": mine,
                      "aaa_beats_own_ew": {p: float(np.mean([gap(r, p) > 0 for _, r in uni])) for p in ("book", "after")},
                      "median_gap": {p: float(np.median([gap(r, p) for _, r in uni])) for p in ("book", "after")},
                      "book_universe_rank": {p: rank_of(mine["aaa"][p], [r["aaa"][p] for _, r in uni])
                                             for p in ("book", "after")},
                      "aaa_sharpe_range": {p: [float(np.percentile([r["aaa"][p] for _, r in uni], q)) for q in (5, 50, 95)]
                                           for p in ("book", "after")},
                      "each": [{"funds": names_, **r} for names_, r in uni],
                      "counts": {"aaa_beats_own_ew": {p: int(sum(gap(r, p) > 0 for _, r in uni)) for p in ("book", "after")},
                                 "book_universe_beats": {p: int(sum(r["aaa"][p] < mine["aaa"][p] for _, r in uni))
                                                         for p in ("book", "after")},
                                 "book_list_held_equally_beats": {p: int(sum(r["ew"][p] < mine["ew"][p] for _, r in uni))
                                                                  for p in ("book", "after")}}}
    u = n["universes"]
    print(f"\nRANDOM UNIVERSES: {DRAWS} draws of 10 from {len(names)} funds")
    print(f"  the rule beats its own equal weight (Sharpe) in {u['aaa_beats_own_ew']['book']:.0%} of draws in the "
          f"book years, {u['aaa_beats_own_ew']['after']:.0%} after; median gap {u['median_gap']}")
    print(f"  the book's 10 rank {u['book_universe_rank']['book']:.0%} (book years) and "
          f"{u['book_universe_rank']['after']:.0%} (after) among draws; 5/50/95% Sharpe {u['aaa_sharpe_range']}")
    if live:
        (HERE / "robustness.json").write_text(json.dumps(n, indent=1, default=str), encoding="utf-8")
        print(f"\nWrote {HERE / 'robustness.json'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
