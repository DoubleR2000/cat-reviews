"""Reproduce Table 1 of Zarattini & Antonacci (SSRN 4857230): 48 French industries,
July 1926 - March 2024, no costs. Prints ours vs the paper with the tolerances
fixed before the run (research plan, 2026-12-05). Writes nothing.

    C:\\Python311\\python.exe replications\\century_industry_trends\\run.py
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest  # noqa: E402
import french  # noqa: E402
import rules  # noqa: E402
import stats  # noqa: E402

PAPER = {"IRR": 0.182, "Volatility": 0.126, "Sharpe": 1.39, "MDD": 0.33, "Beta": 0.5}
TOLERANCE = {"IRR": 0.007, "Volatility": 0.007, "Sharpe": 0.07, "MDD": 0.03, "Beta": 0.05}
PAPER_MARKET = {"IRR": 0.097, "Volatility": 0.171}
MARKET_TOLERANCE = 0.002
VARIANTS = {
    "paper reading (EMA span, sample vol, N=48)": rules.Options(),
    "EMA alpha = 1/n": rules.Options(ema="wilder"),
    "population vol": rules.Options(vol_ddof=0),
    "N = industries with data that day": rules.Options(n_assets="active"),
}


def prices_from_returns(r):
    level = np.cumprod(1 + np.nan_to_num(r), axis=0)
    return np.where(np.isnan(r), np.nan, level)


def strategy_returns(ind, rf, opts):
    result = rules.run(prices_from_returns(ind), ind, opts)
    return backtest.portfolio_returns(result.weights, ind, rf), result


def main():
    dates, names, ind, mkt, rf = french.load()
    print(f"Data: {dates[0]} - {dates[-1]}, {len(dates)} days, {len(names)} industries\n")
    market = stats.table(mkt, dates, mkt, rf)
    print("Market (data check):")
    for k, v in PAPER_MARKET.items():
        print(f"  {k:<11} ours {market[k]:7.2%}  paper {v:7.2%}  {verdict(market[k], v, MARKET_TOLERANCE)}")

    for label, opts in VARIANTS.items():
        r, result = strategy_returns(ind, rf, opts)
        t = stats.table(r, dates, mkt, rf)
        print(f"\n{label}:")
        for k, v in PAPER.items():
            print(f"  {k:<11} ours {t[k]:7.3f}  paper {v:7.3f}  {verdict(t[k], v, TOLERANCE[k])}")
        if label.startswith("paper reading"):
            print_details(t, result)


def print_details(t, result):
    for k in ("Sharpe (excess)", "Sortino", "Hit daily", "Hit monthly", "Hit yearly", "Skew daily",
              "Skew monthly", "Skew yearly", "Alpha", "Alpha t", "Beta t", "Worst day", "Best day"):
        print(f"  {k:<15} {t[k]}")
    entries = Counter(e["by"] for e in result.state.entries)
    exits = Counter(e["by"] for e in result.state.exits)
    print(f"  entries {sum(entries.values())}: donchian {share(entries, 'donchian')} (paper ~69%)")
    print(f"  exits   {sum(exits.values())}: keltner {share(exits, 'keltner')} (paper ~85%)")
    gross = result.weights.sum(axis=1)
    print(f"  gross exposure: mean {gross.mean():.0%}, days at the 200% cap {np.mean(gross >= 1.999):.1%} (article ~0.5%)")


def share(counter, key):
    return f"{counter[key] / max(1, sum(counter.values())):.0%}"


def verdict(ours, paper, tol):
    return "match" if abs(ours - paper) <= tol else f"MISS ({ours - paper:+.3f})"


if __name__ == "__main__":
    main()
