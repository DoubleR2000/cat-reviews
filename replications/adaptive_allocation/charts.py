"""I-065's charts, from numbers.json, robustness.json and the dated data copy (through run.py's own functions).

    C:\\Python311\\python.exe charts.py          # says what it would draw, writes nothing
    C:\\Python311\\python.exe charts.py --live   # writes docs/img/I-065/*.png

growth.png     Growth of $1: the book's portfolio, the ten held equally, 60/40 and US stocks, 2007-06 -> 2026-11.
ladder.png     The book's ladder, one change at a time: Sharpe on the book's years and after.
weights.png    What the portfolio actually held, month by month.
costs.png      The judged edge at each cost to buy and sell, and where it reaches zero.
grid.png       480 settings: Sharpe on the book's years against after; the book's setting marked.
universes.png  1,000 random lists of 10 funds: the rule's Sharpe minus its own equal weight's, before and after.
"""
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = ROOT / "docs" / "img" / "I-065"
BLUE, GREY, RED, GREEN, GOLD, INK = "#1f5fa8", "#888888", "#d63031", "#2e9e44", "#c9a227", "#333333"
BOOK_END = date(2015, 1, 1)


def _style(ax, title, ylabel):
    ax.set_title(title, fontsize=11)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)


def _save(fig, name, live):
    if live:
        IMG.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        fig.savefig(IMG / name)
    plt.close(fig)
    print(f"{'Wrote' if live else 'Would write'} {IMG / name}")


def growth(live):
    import perf
    import run
    from data import wide
    closes = wide(pl.read_csv(HERE / "markets.csv"))
    lines = {"The book's portfolio (Fig 35.7)": (run.strategy(closes)[0], BLUE, 2.0),
             "The ten held equally, monthly": (run.equal_weight(closes), GREY, 1.4),
             "60% US stocks / 40% Treasuries": (run.equal_weight(closes, names=["VTI", "IEF"],
                                                                 weights={"VTI": 0.6, "IEF": 0.4}), GOLD, 1.4),
             "US stocks (VTI)": (run.equal_weight(closes, names=["VTI"]), RED, 1.0)}
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=110)
    for label, (d, colour, lw) in lines.items():
        p = perf.between(d, run.BOOK[0], run.JUDGED[1])
        ax.plot(p["date"], np.cumprod(1 + p["ret"].to_numpy()), color=colour, lw=lw, label=label)
    ax.set_yscale("log")
    ax.set_yticks([0.5, 1, 2, 3, 5, 10])
    ax.yaxis.set_major_formatter(lambda x, _: f"${x:g}")
    ax.yaxis.set_minor_formatter(lambda x, _: "")
    ax.axvline(BOOK_END, color=INK, ls="--", lw=0.8)
    ax.text(BOOK_END, ax.get_ylim()[1] * 0.92, "  the book's data ends", fontsize=8.5, va="top")
    _style(ax, "Growth of $1, after 0.05% to buy and sell (log scale)", "$")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    _save(fig, "growth.png", live)


def ladder(n, live):
    steps = list(n["ladder"])
    book = [n["ladder"][s]["ours"]["2007-06 to 2014 (book years)"]["sharpe"] for s in steps]
    after = [n["ladder"][s]["ours"]["2015 to 2026-11 (after the book)"]["sharpe"] for s in steps]
    y = np.arange(len(steps))
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=110)
    ax.barh(y + 0.2, book, height=0.38, color=GREY, label="2007-06 to 2014 (the book's years)")
    ax.barh(y - 0.2, after, height=0.38, color=BLUE, label="2015 to 2026-11 (after the book)")
    ax.set_yticks(y, steps)
    ax.invert_yaxis()
    _style(ax, "The book's ladder, one change at a time (after costs)", "")
    ax.set_xlabel("Sharpe ratio")
    ax.legend(frameon=False, fontsize=8.5, loc="lower center", bbox_to_anchor=(0.5, -0.27), ncol=2)
    _save(fig, "ladder.png", live)


def weights(live):
    w = pl.read_csv(ROOT / "docs" / "files" / "I-065" / "weights.csv", try_parse_dates=True)
    table = w.pivot(on="fund", index="signal_date", values="weight").fill_null(0.0).sort("signal_date")
    funds = [c for c in table.columns if c != "signal_date"]
    order = ["VTI", "VGK", "EWJ", "EEM", "IEF", "TLT", "ICF", "RWX", "DBC", "GLD"]
    funds = [f for f in order if f in funds]
    colours = ["#1f5fa8", "#4a86c8", "#86b0dd", "#b9d2ee", "#2e9e44", "#7cc48a", "#a35a1f", "#d99a63", "#7a7a7a",
               "#c9a227"]
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=110)
    ax.stackplot(table["signal_date"], *[table[f] for f in funds], labels=funds, colors=colours, step="post")
    ax.axvline(BOOK_END, color=INK, ls="--", lw=0.8)
    _style(ax, "What it held: the weights set at each month end", "share of the portfolio")
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=7.5, ncol=10, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    _save(fig, "weights.png", live)


def costs(n, live):
    by = n["costs"]["by_cost"]
    c = [float(k) * 200 for k in by]              # each way -> to buy and sell
    e = [v["edge_year"] * 100 for v in by.values()]
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=110)
    ax.plot(c, e, marker="o", color=BLUE)
    ax.axhline(0, color="black", lw=0.5)
    be = n["costs"]["break_even_cost_side"] * 200
    ax.axvline(be, color=RED, ls="--", lw=1)
    ax.text(be, max(e) * 0.9, f"  edge gone at {be:.2f}%", color=RED, fontsize=8.5)
    _style(ax, "The judged edge after 2014, at each cost to buy and sell", "edge, % a year")
    ax.set_xlabel("cost to buy and sell, %")
    _save(fig, "costs.png", live)


def grid(r, live):
    pts = r["grid"]["points"]
    fig, ax = plt.subplots(figsize=(7, 5), dpi=110)
    ax.scatter([p["book"] for p in pts], [p["after"] for p in pts], s=10, color=GREY, alpha=0.6,
               label=f"{len(pts)} settings")
    me = r["grid"]["book_point"]
    ax.scatter([me["book"]], [me["after"]], s=70, color=BLUE, zorder=3, label="the book's setting")
    best = r["grid"]["best_in_book_years"]
    ax.scatter([best["book"]], [best["after"]], s=70, color=RED, marker="D", zorder=3,
               label="best on the book's years")
    _style(ax, f"Did the good settings stay good? (rank correlation "
               f"{r['grid']['rank_correlation_book_vs_after']:.2f})", "Sharpe, 2015 to 2026-11")
    ax.set_xlabel("Sharpe, 2007-06 to 2014")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    _save(fig, "grid.png", live)


def universes(r, live):
    each = r["universes"]["each"]
    gap = {p: [d["aaa"][p] - d["ew"][p] for d in each] for p in ("book", "after")}
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=110)
    bins = np.linspace(min(min(v) for v in gap.values()), max(max(v) for v in gap.values()), 40)
    ax.hist(gap["book"], bins=bins, color=GREY, alpha=0.75, label="2007-06 to 2014")
    ax.hist(gap["after"], bins=bins, color=BLUE, alpha=0.75, label="2015 to 2026-11")
    ax.axvline(0, color="black", lw=0.8)
    mine = r["universes"]["book_universe"]
    for p, colour in (("book", INK), ("after", BLUE)):
        ax.axvline(mine["aaa"][p] - mine["ew"][p], color=colour, ls="--", lw=1)
    _style(ax, f"{len(each):,} random lists of 10 funds: the rule's Sharpe minus holding the same 10 equally",
           "number of lists")
    ax.set_xlabel("Sharpe gap (dashed: the book's 10 funds)")
    ax.legend(frameon=False, fontsize=8.5)
    _save(fig, "universes.png", live)


def main(live):
    sys.path.insert(0, str(ROOT / "tools"))
    n = json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))
    r = json.loads((HERE / "robustness.json").read_text(encoding="utf-8"))
    growth(live)
    ladder(n, live)
    weights(live)
    costs(n, live)
    grid(r, live)
    if "each" in r["universes"]:
        universes(r, live)
    else:
        print("robustness.json has no per-draw results yet: run robustness.py --live")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
