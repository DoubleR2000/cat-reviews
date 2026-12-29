"""How the weights settle, round by round: the sums rt/your_prices.rts writes out, done here for one month end.

    python settle.py                  # the last month we traded
    python settle.py 2015-10-30       # another month's last trading day

Prints each fund's share after some of the 300 rounds, the exact answer from rules.py, and how many rounds every month needed. Writes nothing.
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import rules  # noqa: E402
import run  # noqa: E402
from data import wide  # noqa: E402

PICKS, MOMENTUM, COVARIANCE = 5, 126, 60
STEP, ROUNDS = 1.7, 300                 # as in rt/your_prices.rts
SHOWN = (0, 1, 2, 5, 10, 20, 300)
SETTLED = 0.001                         # every share within 0.1% of the account of where it ends


def picks(prices, at):
    """The five funds that rose most, best first, and how they moved together over the last 60 days."""
    best = np.argsort(-(prices[at] / prices[at - MOMENTUM] - 1), kind="stable")[:PICKS]
    daily = prices[at - COVARIANCE + 1:at + 1][:, best] / prices[at - COVARIANCE:at][:, best] - 1
    return best, np.cov(daily.T, bias=True)


def rounds(cov):
    """The five shares after each round, scaled to add up to 1."""
    x = 0.2 / np.diag(cov)
    seen = [x / x.sum()]
    for _ in range(ROUNDS):
        for i in range(PICKS):
            others = cov[i] @ x - cov[i, i] * x[i]
            wanted = (1 - others) / cov[i, i]
            x[i] = max(0, x[i] + STEP * (wanted - x[i]))
        seen.append(x / x.sum())
    return np.array(seen)


def rounds_needed(seen):
    """The first round from which every share stays within SETTLED of its last value."""
    off = np.abs(seen - seen[-1]).max(axis=1) >= SETTLED
    return int(np.flatnonzero(off)[-1]) + 1 if off.any() else 0


def work_out(day=None):
    closes = wide(pl.read_csv(HERE / "markets.csv"))
    names, days = rules.assets(closes), closes["date"].to_list()
    prices = closes.select(names).to_numpy()
    exact = rules.schedule(closes, PICKS, MOMENTUM, COVARIANCE, "min_variance", dates=run.month_ends(closes))
    day = day or max(exact)
    best, cov = picks(prices, days.index(day))
    seen = rounds(cov)
    w = seen[-1]
    needed = [rounds_needed(rounds(picks(prices, days.index(d))[1])) for d in exact]
    return {"day": day, "funds": [names[i] for i in best], "rose": prices[days.index(day)][best] / prices[days.index(day) - MOMENTUM][best] - 1,
            "shares": seen, "exact": [exact[day].get(names[i], 0.0) for i in best],
            "adds": cov @ w / (w @ cov @ w), "swing": float(np.sqrt(w @ cov @ w * 252)), "swing_equal": float(np.sqrt(cov.mean() * 252)),
            "median_rounds": float(np.median(needed)), "most_rounds": max(needed)}


def main(argv):
    r = work_out(date.fromisoformat(argv[0]) if argv else None)
    print(f"{r['day']}, best first\n{'Round':<8}" + "".join(f"{f:>8}" for f in r["funds"]))
    for k in SHOWN:
        print(f"{k:<8}" + "".join(f"{s:>8.1%}" for s in r["shares"][k]))
    print(f"{'Exact':<8}" + "".join(f"{s:>8.1%}" for s in r["exact"]))
    print(f"{'Adds':<8}" + "".join(f"{a:>8.2f}" for a in r["adds"]) + "   (risk each extra dollar adds; 1 is the portfolio's own average)")
    print(f"Swings {r['swing']:.1%} a year, against {r['swing_equal']:.1%} with a fifth in each.")
    print(f"Every month end: settled to 0.1% after {r['median_rounds']:.0f} rounds in the middle month, {r['most_rounds']} at most.")


if __name__ == "__main__":
    main(sys.argv[1:])
