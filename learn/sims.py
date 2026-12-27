"""The simulations behind "Eight ways a backtest lies to you" (docs/learn/quant/tools.md).

Each one builds data where we set the true answer, then lets a tool find it. Seeded, so anyone re-running gets the
same numbers. Prints each one's result; --live also writes learn/numbers.json, which the page quotes.
From the learn folder (README.md there has the set-up and every "Try it"):

    python sims.py          # prints
    python sims.py --live   # also writes numbers.json
"""
import importlib.util
import json
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SEED = 2026
K_NOW = 12          # the test whose bar section 5 uses: t >= 2.64


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bar = _load("bar", "tools/bar.py")
newey_west_se = _load("century_stats", "replications/century_industry_trends/stats.py").newey_west_se


def one_sample_t(x, axis=-1):
    n = x.shape[axis]
    return x.mean(axis) / (x.std(axis, ddof=1) / np.sqrt(n))


def welch_t(a, b):
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def dead_strategy_ts(runs=10_000, trades=80, days=250, sd=0.03):
    """The t of each of `runs` strategies with no edge: trades and baseline drawn from the same returns."""
    rng = np.random.default_rng(SEED)
    return np.array([welch_t(rng.normal(0, sd, trades), rng.normal(0, sd, days)) for _ in range(runs)])


def t_value(runs=10_000, trades=80, days=250, sd=0.03):
    """How often does a strategy with no edge reach t >= 2?"""
    ts = dead_strategy_ts(runs, trades, days, sd)
    return {"runs": runs, "trades": trades, "share_t2": float((ts >= 2).mean()),
            "known": 1 - NormalDist().cdf(2), "largest_t": float(ts.max())}


def out_of_sample(runs=4000, rules=5, trades=60, sd=0.03):
    """Five dead rules; keep the one with the best t in the first half, then judge it on the second half."""
    rng = np.random.default_rng(SEED)
    first, second = rng.normal(0, sd, (runs, rules, trades)), rng.normal(0, sd, (runs, rules, trades))
    t_in, t_out = one_sample_t(first), one_sample_t(second)
    pick = t_in.argmax(axis=1)
    best_in, best_out = t_in[np.arange(runs), pick], t_out[np.arange(runs), pick]
    return {"runs": runs, "rules": rules, "share_t2_in": float((best_in >= 2).mean()),
            "share_t2_out": float((best_out >= 2).mean()), "median_t_in": float(np.median(best_in)),
            "median_t_out": float(np.median(best_out))}


def baseline(runs=2000, years=30, hold=5, trades=500, drift=0.0005, sd=0.01):
    """A rising market and entries picked at random (no skill). Judged against zero, then against every window."""
    rng = np.random.default_rng(SEED)
    vs_zero, vs_base = [], []
    for _ in range(runs):
        daily = rng.normal(drift, sd, years * 252)
        windows = np.convolve(daily, np.ones(hold), "valid")
        picked = windows[rng.choice(len(windows), trades, replace=False)]
        vs_zero.append(one_sample_t(picked))
        vs_base.append(welch_t(picked, windows))
    vs_zero, vs_base = np.array(vs_zero), np.array(vs_base)
    return {"runs": runs, "yearly_drift": drift * 252, "share_t2_vs_zero": float((vs_zero >= 2).mean()),
            "share_t2_vs_baseline": float((vs_base >= 2).mean())}


def dead_idea_ts(runs=4000, ideas=50, trades=250, sd=0.03):
    """The t of every dead idea: one row for each of `runs` batches of `ideas`."""
    rng = np.random.default_rng(SEED)
    return np.array([one_sample_t(rng.normal(0, sd, (ideas, trades))) for _ in range(runs)])


def best_of_dead_ideas(runs=4000, ideas=50, trades=250, sd=0.03):
    """The best t in each of `runs` batches of `ideas` dead ideas."""
    return dead_idea_ts(runs, ideas, trades, sd).max(axis=1)


def rising_bar(runs=4000, ideas=50, trades=250, sd=0.03):
    """Fifty dead ideas tested; the best t of the fifty, against t >= 2 and against the bar for the 50th idea. Then as
    the reviews do it: the first idea against the first bar, the second against the second, and so on."""
    ts = dead_idea_ts(runs, ideas, trades, sd)
    best, own_bars = ts.max(axis=1), np.array([bar.tradeable_t(k) for k in range(1, ideas + 1)])
    b = bar.tradeable_t(ideas)
    return {"runs": runs, "ideas": ideas, "bar": b, "share_best_t2": float((best >= 2).mean()),
            "share_best_bar": float((best >= b).mean()),
            "share_any_own_bar": float((ts >= own_bars).any(axis=1).mean()), "median_best_t": float(np.median(best))}


def power(runs=10_000, edge=0.005, sd=0.03, trades=80, k=K_NOW):
    """A real edge of 0.5% a trade. How often does it clear the k-th test's bar with 80 trades?"""
    rng = np.random.default_rng(SEED)
    b = bar.tradeable_t(k)
    ts = one_sample_t(rng.normal(edge, sd, (runs, trades)))
    return {"runs": runs, "edge": edge, "sd": sd, "trades": trades, "bar": b,
            "share_clears": float((ts >= b).mean()),
            "formula": 1 - NormalDist().cdf(b - edge / sd * np.sqrt(trades)),
            "detectable_edge": float(bar.detectable_edge(sd / np.sqrt(trades), k)),
            "cases_needed": bar.cases_needed(sd, edge, k)}


def overlap(runs=1000, days=2520, hold=20, sd=0.01):
    """Pure noise, a 20-day hold entered every day: neighbouring trades share 19 of their 20 days. Newey-West twice:
    out to the last day two trades share (L = hold - 1), and about four times as far."""
    rng = np.random.default_rng(SEED)
    naive, nw, nw_long = [], [], []
    long_lags = 4 * hold - 1
    for _ in range(runs):
        r = np.convolve(rng.normal(0, sd, days), np.ones(hold), "valid")
        naive.append(one_sample_t(r))
        X = np.ones((len(r), 1))
        nw.append(r.mean() / newey_west_se(X, r - r.mean(), lags=hold - 1)[0])
        nw_long.append(r.mean() / newey_west_se(X, r - r.mean(), lags=long_lags)[0])
    naive, nw, nw_long = np.abs(naive), np.abs(nw), np.abs(nw_long)
    return {"runs": runs, "hold": hold, "share_naive": float((naive >= 2).mean()),
            "share_nw": float((nw >= 2).mean()), "long_lags": long_lags,
            "share_nw_long": float((nw_long >= 2).mean()), "known": 2 * (1 - NormalDist().cdf(2))}


def worst_fills(days=7560, trades=1000, hold=4, true_edge=0.007, sd=0.01, gap=0.003, wick=0.005):
    """Bars with no edge; `true_edge` is added to each trade's result. The same trades at the close, then filled at the
    entry bar's high and the exit bar's low."""
    rng = np.random.default_rng(SEED)
    close = 100 * np.cumprod(1 + rng.normal(0.0003, sd, days))
    open_ = np.r_[close[0], close[:-1]] * (1 + rng.normal(0, gap, days))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, wick, days)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, wick, days)))
    entry = rng.choice(days - hold, trades, replace=False)
    exit_ = entry + hold
    at_close = close[exit_] / close[entry] - 1 + true_edge
    at_worst = low[exit_] / high[entry] - 1 + true_edge
    base = close[hold:] / close[:-hold] - 1
    return {"trades": trades, "true_edge": true_edge, "edge_close": float(at_close.mean() - base.mean()),
            "edge_worst": float(at_worst.mean() - base.mean()), "trade_worst": float(at_worst.mean()),
            "mean_range": float((high / low - 1).mean())}


def concentration(trades=79, mean=0.0005, sd=0.02, lucky=0.25):
    """79 ordinary trades and one lucky one. Where does the profit come from? Raises ValueError when there is none."""
    rng = np.random.default_rng(SEED)
    ordinary = rng.normal(mean, sd, trades)
    allt = np.r_[ordinary, lucky]
    logs = np.sort(np.log1p(allt))[::-1]
    if logs.sum() <= 0:
        raise ValueError(f"no profit to share out: summed log return {logs.sum():+.4f} on {len(allt)} trades")
    return {"trades": trades + 1, "lucky": lucky, "share_best_1": float(logs[0] / logs.sum()),
            "t_all": float(one_sample_t(allt)), "t_without_best": float(one_sample_t(ordinary)),
            "edge_all": float(allt.mean()), "edge_without_best": float(ordinary.mean())}


SIMS = {"t_value": t_value, "out_of_sample": out_of_sample, "baseline": baseline, "rising_bar": rising_bar,
        "power": power, "overlap": overlap, "worst_fills": worst_fills, "concentration": concentration}


def main(argv):
    numbers = {name: f() for name, f in SIMS.items()}
    for name, r in numbers.items():
        print(name, {k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})
    if "--live" in argv:
        (ROOT / "learn" / "numbers.json").write_text(json.dumps(numbers, indent=1), encoding="utf-8")
        print("wrote learn/numbers.json")
    else:
        print("Would write learn/numbers.json. Add --live.")


if __name__ == "__main__":
    main(sys.argv[1:])
