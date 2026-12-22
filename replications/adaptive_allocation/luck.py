"""I-065: ranking against luck. Reported, never judged.

    C:\\Python311\\python.exe luck.py          # prints the result, writes nothing
    C:\\Python311\\python.exe luck.py --live   # also writes luck.json

Each month, instead of the top five by six-month return, pick five of the ten at random and weight them exactly as
the book does (long-only minimum variance, 60-day covariance). 1,000 such runs, seeded. All at the judged terms:
next close, 0.10% a side. If momentum ranking adds something, the book's portfolio should beat most random runs.
Measured on Sharpe and on the judged gap over equal weight, 2007-06 -> 2014 and 2015 -> 2026-11.
"""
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
import run  # noqa: E402
from data import wide  # noqa: E402

DRAWS, SEED, TOP, COV = 1000, 2026, 5, 60
PERIODS = {"book": run.BOOK, "after": run.JUDGED}
_closes = _ew = None


def random_targets(closes, rng, top_n=TOP, cov_days=COV, mom_days=126):
    """{month end: weights} like rules.schedule, but `top_n` funds drawn at random each month. It starts on the
    same month ends as the book's rule (which needs `mom_days` of history) so both cover the same months."""
    names = rules.assets(closes)
    out = {}
    for on in run.month_ends(closes):
        if rules.window(closes, on, max(mom_days, cov_days)) is None:
            continue
        pick = sorted(rng.choice(names, top_n, replace=False).tolist())
        out[on] = dict(zip(pick, rules.min_variance(rules.covariance(closes, on, pick, cov_days)).tolist()))
    return out


def scores(daily, ew):
    return {p: {"sharpe": perf.stats(perf.between(daily, *per))["sharpe"],
                "edge": run.edge(daily, ew, per)["edge_year"]} for p, per in PERIODS.items()}


def _init(closes):
    global _closes, _ew
    _closes, _ew = closes, run.equal_weight(closes)


def one_draw(i):
    rng = np.random.default_rng([SEED, i])
    return scores(rules.backtest(_closes, random_targets(_closes, rng), run.COST, run.LAG), _ew)


def main(live):
    closes = wide(pl.read_csv(HERE / "markets.csv"))
    _init(closes)
    book = scores(run.strategy(closes)[0], _ew)
    with ProcessPoolExecutor(max_workers=6, initializer=_init, initargs=(closes,)) as pool:
        draws = list(pool.map(one_draw, range(DRAWS), chunksize=10))
    out = {"draws": DRAWS, "seed": SEED, "book": book, "counts": {}, "percentiles": {}}
    for p in PERIODS:
        for m in ("sharpe", "edge"):
            vals = [d[p][m] for d in draws]
            out["counts"][f"{p}_{m}_book_beats"] = int(sum(v < book[p][m] for v in vals))
            out["percentiles"][f"{p}_{m}"] = [float(np.percentile(vals, q)) for q in (5, 50, 95)]
            print(f"{p:5} {m:6}: the book's {book[p][m]:+.3f} beats {out['counts'][f'{p}_{m}_book_beats']} of "
                  f"{DRAWS} random picks (5/50/95%: {', '.join(f'{v:+.3f}' for v in out['percentiles'][f'{p}_{m}'])})")
    if live:
        out["each"] = draws
        (HERE / "luck.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"Wrote {HERE / 'luck.json'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
