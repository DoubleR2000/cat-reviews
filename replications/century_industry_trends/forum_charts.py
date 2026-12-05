"""Every number and chart of the RealTest forum article (forum/article.md).

Reads the French files and the two RealTest runs (rt/century.rts to 2024-03-28,
rt/century_latest.rts to the file's last date). Bare prints the numbers; --live also
writes forum/img/*.png and forum/numbers.json.

    C:\\Python311\\python.exe replications\\century_industry_trends\\forum_charts.py [--live]
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import french  # noqa: E402
import rules  # noqa: E402
import run  # noqa: E402
import stats  # noqa: E402
import backtest  # noqa: E402

RT_DIR = HERE.parents[1] / "data" / "rt"
OUT = HERE / "forum"
PAPER_END, POSTED = 20240331, 20240617          # data end of the paper; first SSRN version
WINDOW = 628                                     # trading days from 2024-04-01 to the file's end
KEYS = ("IRR", "Volatility", "Sharpe", "MDD", "Beta")


def main(argv):
    dates, names, ind, mkt, rf = french.load(end=99999999)
    capped, _ = run.strategy_returns(ind, rf, rules.Options())
    nocap, result = run.strategy_returns(ind, rf, rules.Options(max_leverage=None))
    like_rt = backtest.portfolio_returns(result.weights / (1 + nocap)[:, None], ind, rf)
    rt_repro = rt_returns(RT_DIR / "century_out", dates)
    rt_latest = rt_returns(RT_DIR / "century_latest_out", dates)

    paper = dates <= PAPER_END
    numbers = {"data": {"first": int(dates[0]), "last": int(dates[-1]), "days": len(dates)}}
    numbers["reproduction"] = period_table(paper, dates, mkt, rf, {
        "Python, 200% cap (paper rule)": capped, "Python, no cap": nocap,
        "Python, no cap, sized like RealTest": like_rt, "RealTest, no cap": rt_repro, "Market": mkt})
    for label, start in (("after the paper's data (2024-04-01 on)", PAPER_END + 1), ("after first posting (2024-06-17 on)", POSTED)):
        numbers[label] = period_table(dates >= start, dates, mkt, rf, {
            "Python, 200% cap": capped, "RealTest, no cap": rt_latest, "Market": mkt})
    numbers["calendar years"] = {str(y): {"strategy": total(capped[dates // 10000 == y]), "market": total(mkt[dates // 10000 == y])}
                                 for y in (2024, 2025, 2026)}
    numbers["windows"] = window_stats(capped, mkt, dates, paper)
    numbers["by decade"] = by_decade(capped, mkt, dates, rf)
    numbers["gross exposure"] = {"before": float(result.weights[paper].sum(1).mean()),
                                 "after": float(result.weights[~paper].sum(1).mean())}
    print(json.dumps(numbers, indent=1))
    if "--live" not in argv:
        print("\nAdd --live to write the charts and numbers.json to", OUT)
        return
    OUT.joinpath("img").mkdir(parents=True, exist_ok=True)
    (OUT / "numbers.json").write_text(json.dumps(numbers, indent=1), encoding="utf-8")
    charts(dates, mkt, capped, nocap, like_rt, rt_repro, rt_latest, paper)
    print("Wrote", OUT)


def rt_returns(folder, dates):
    """Daily returns of RealTest's 'timing' strategy from its SaveStatsAs file; NaN where it has no row."""
    growth = {}
    with open(folder / "stats.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["Strategy"] == "timing":
                growth[int(row["Date"].replace("-", ""))] = float(row["Growth"])
    level = np.array([growth.get(int(d), np.nan) for d in dates])
    out = np.full(len(dates), np.nan)
    out[1:] = level[1:] / level[:-1] - 1
    out[0] = 0.0
    return out


def period_table(mask, dates, mkt, rf, series):
    table = {}
    for label, r in series.items():
        t = stats.table(r[mask], dates[mask], mkt[mask], rf[mask])
        table[label] = {k: round(float(t[k]), 4) for k in KEYS} | {"total": round(total(r[mask]), 4)}
    return table


def total(r):
    return float(np.prod(1 + r) - 1)


def rolling_total(r, n):
    c = np.r_[0, np.cumsum(np.log1p(r))]
    return np.exp(c[n:] - c[:-n]) - 1


def window_stats(strategy, mkt, dates, paper):
    s, m = rolling_total(strategy, WINDOW), rolling_total(mkt, WINDOW)
    before = paper[WINDOW - 1:]
    last_s, last_x = s[-1], s[-1] - m[-1]
    worse = before & (s - m <= last_x)
    return {"days": WINDOW, "last total": round(float(last_s), 4), "last market": round(float(m[-1]), 4),
            "share of earlier windows with a lower total": round(float(np.mean(s[before] <= last_s)), 4),
            "share of earlier windows further behind the market": round(float(np.mean((s - m)[before] <= last_x)), 4),
            "years those windows ended": sorted({int(d) // 10000 for d in dates[WINDOW - 1:][worse]})}


def by_decade(strategy, mkt, dates, rf):
    """IRR and Sharpe of the strategy (200% cap) and the market, per decade; 2020s ends at the file's end."""
    out = {}
    for start in range(1920, 2030, 10):
        m = (dates // 10000 >= start) & (dates // 10000 < start + 10)
        s, k = stats.table(strategy[m], dates[m], mkt[m], rf[m]), stats.table(mkt[m], dates[m], mkt[m], rf[m])
        out[f"{start}s"] = {"strategy IRR": round(float(s["IRR"]), 4), "market IRR": round(float(k["IRR"]), 4),
                            "strategy Sharpe": round(float(s["Sharpe"]), 2), "market Sharpe": round(float(k["Sharpe"]), 2)}
    return out


def charts(dates, mkt, capped, nocap, like_rt, rt_repro, rt_latest, paper):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = np.array([np.datetime64(f"{d // 10000}-{d // 100 % 100:02d}-{d % 100:02d}") for d in dates])
    grow = lambda r: np.cumprod(1 + np.nan_to_num(r))  # noqa: E731

    fig, ax = plt.subplots(figsize=(10, 5.5))
    for r, label in ((capped, "Python, 200% cap (paper rule)"), (nocap, "Python, no cap"),
                     (rt_repro, "RealTest, no cap"), (mkt, "Market (French)")):
        ax.plot(t[paper], grow(r[paper]), label=label, lw=1)
    finish(ax, "Growth of $1, 48 French industries, 1926-07 to 2024-03 (log scale)", log=True)
    save(fig, "1_growth.png")

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(t[paper], grow(nocap[paper]) / grow(rt_repro[paper]), label="Python / RealTest", lw=1)
    ax.plot(t[paper], grow(like_rt[paper]) / grow(rt_repro[paper]), label="Python sized like RealTest / RealTest", lw=1)
    ax.axhline(1, color="grey", lw=0.5)
    finish(ax, "Equity ratio, both without the cap: the drift is RealTest sizing on the previous close's equity")
    save(fig, "2_ratio.png")

    fig, ax = plt.subplots(figsize=(10, 4))
    for r, label in ((nocap, "Python, no cap"), (rt_repro, "RealTest, no cap")):
        g = grow(r[paper])
        ax.plot(t[paper], g / np.maximum.accumulate(g) - 1, label=label, lw=0.8)
    finish(ax, "Drawdown, 1926-07 to 2024-03")
    save(fig, "3_drawdown.png")

    after = dates > PAPER_END
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for r, label in ((capped, "Python, 200% cap"), (rt_latest, "RealTest, no cap"), (mkt, "Market (French)")):
        ax.plot(t[after], grow(r[after]), label=label, lw=1.2)
    ax.axvline(np.datetime64("2024-06-17"), color="grey", ls="--", lw=0.8)
    ax.text(np.datetime64("2024-06-24"), ax.get_ylim()[1] * 0.98, "first posted on SSRN", va="top", fontsize=8)
    finish(ax, "After the paper: growth of $1 from 2024-04-01")
    save(fig, "4_after.png")

    s, m = rolling_total(capped, WINDOW), rolling_total(mkt, WINDOW)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(t[WINDOW - 1:], s - m, lw=0.6, label="strategy minus market, every 628-day window")
    ax.axhline(s[-1] - m[-1], color="red", lw=0.8, label="the window since the paper's data ended")
    ax.axhline(0, color="grey", lw=0.5)
    finish(ax, "Compounded return over 2.5 years, strategy (200% cap) minus market")
    save(fig, "5_windows.png")


def finish(ax, title, log=False):
    if log:
        ax.set_yscale("log")
    ax.set_title(title, fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / "img" / name, dpi=120)


if __name__ == "__main__":
    main(sys.argv[1:])
