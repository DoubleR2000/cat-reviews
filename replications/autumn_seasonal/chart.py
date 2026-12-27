"""The I-037 page's chart: each year's short, against a short of any stretch of the same length.

    python chart.py          # says what it would write
    python chart.py --live   # writes docs/img/I-037/years.png
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from run import BOOK, HERE, saved  # noqa: E402

CHART = HERE.parents[1] / "docs" / "img" / "I-037" / "years.png"
UP, DOWN, ORDINARY, SHADE = "#2a6fbb", "#c0504d", "#777777", "#f3ead2"


def draw(trades, ordinary, bars, path):
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    ax.axvspan(BOOK[0] - 0.5, BOOK[1] + 0.5, color=SHADE, label="the author's years, not judged")
    ax.bar(trades["year"], trades["net"] * 100, color=[UP if v > 0 else DOWN for v in trades["net"]], width=0.8)
    ax.axhline(ordinary * 100, color=ORDINARY, ls="--", lw=1.2,
               label=f"a short of any {bars}-day stretch of the judged years, average ({ordinary:+.2%})".replace("-0", "−0"))
    ax.axhline(0, color="black", lw=0.5)
    ax.set_title("Short the S&P 500 from 16 September to 9 October: each year's trade, after costs", fontsize=11)
    ax.set_ylabel("% per trade")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(argv):
    if "--live" not in argv:
        print(f"Would write {CHART}. Add --live.")
        return
    numbers = json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))
    judged = numbers["windows"]["judged: outside 1990-2020"]
    draw(saved("python_autumn.csv"), judged["baseline_mean"], numbers["window_bars"], CHART)
    print(f"Wrote {CHART}")


if __name__ == "__main__":
    main(sys.argv[1:])
