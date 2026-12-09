"""The two charts of "Eight ways a backtest lies to you": every simulated run, not one lucky line.

    C:\\Python311\\python.exe learn\\charts.py          # says what it would write
    C:\\Python311\\python.exe learn\\charts.py --live   # writes docs/img/learn/*.png
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sims  # noqa: E402

IMG = sims.ROOT / "docs" / "img" / "learn"
GREY, RED, BLUE = "#9aa4b1", "#c0392b", "#1f5fa8"


def _style(ax, xlabel):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
    ax.set_xlabel(xlabel)


def dead_strategies(path):
    ts = sims.dead_strategy_ts()
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.hist(ts[ts < 2], bins=60, range=(-4, 2), color=GREY)
    ax.hist(ts[ts >= 2], bins=20, range=(2, 4), color=RED)
    ax.axvline(2, color="black", lw=0.8)
    ax.annotate(f"luckiest: t = {ts.max():.2f}", (ts.max(), 1), xytext=(ts.max() - 0.4, 120),
                arrowprops={"arrowstyle": "->"}, ha="center")
    ax.text(2.05, ax.get_ylim()[1] * 0.85, f"{(ts >= 2).sum()} of {len(ts):,}\nreach t ≥ 2", color=RED)
    _style(ax, "t value of each of 10,000 strategies that have no edge")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def best_of_fifty(path):
    best = sims.best_of_dead_ideas()
    bar = sims.bar.tradeable_t(50)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for lo, hi, colour in ((0.5, 2, GREY), (2, bar, RED), (bar, 4.5, BLUE)):
        ax.hist(best[(best >= lo) & (best < hi)], bins=round((hi - lo) * 15), range=(lo, hi), color=colour)
    top = ax.get_ylim()[1]
    ax.set_ylim(0, top * 1.35)
    for x, colour, label in ((2, RED, "a \"discovery\" at t ≥ 2"), (bar, BLUE, f"at our bar, t ≥ {bar:.2f}")):
        ax.axvline(x, color=colour, lw=1.0)
        ax.text(x + 0.04, top * 1.12, f"{label}:\n{(best >= x).sum():,} of {len(best):,} batches", color=colour)
    _style(ax, "the best t among 50 ideas that have no edge, in each of 4,000 batches")
    fig.tight_layout()
    fig.savefig(path, dpi=150)


CHARTS = {"dead_strategies.png": dead_strategies, "best_of_fifty.png": best_of_fifty}

if __name__ == "__main__":
    if "--live" not in sys.argv:
        print(f"Would write {', '.join(CHARTS)} to {IMG}. Add --live.")
        sys.exit()
    IMG.mkdir(parents=True, exist_ok=True)
    for name, draw in CHARTS.items():
        draw(IMG / name)
        print("wrote", IMG / name)
