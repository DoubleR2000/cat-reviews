"""The I-033 page's chart: each reading's edge over an ordinary day, with its 95% range.

    python chart.py          # says what it would write
    python chart.py --live   # writes docs/img/I-033/edges.png
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from rules import FOUR_OR_MORE, FOURTH_ONLY  # noqa: E402
from run import HERE, TRADEABLE_EDGE  # noqa: E402

CHART = HERE.parents[1] / "docs" / "img" / "I-033" / "edges.png"
JUDGED, BESIDE = "#2a6fbb", "#999999"
ROWS = ((FOURTH_ONLY, "book years, both", "4th down close only\nbook years, to 2003"), (FOURTH_ONLY, "from 2004, both", "4th down close only\nfrom 2004 (JUDGED)"),
        (FOUR_OR_MORE, "book years, both", "4 or more down closes\nbook years, to 2003"), (FOUR_OR_MORE, "from 2004, both", "4 or more down closes\nfrom 2004"))


def draw(windows, path):
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    for y, (reading, window, label) in enumerate(reversed(ROWS)):
        s, colour = windows[reading][window], JUDGED if "JUDGED" in label else BESIDE
        ax.plot([s["edge_low"] * 100, s["edge_high"] * 100], [y, y], color=colour, lw=3, solid_capstyle="butt")
        ax.plot(s["edge"] * 100, y, "o", color=colour, ms=9)
        ax.annotate(f"{s['edge']:+.2%} on {s['cases']} trades".replace("-", "−"), (s["edge"] * 100, y), (0, 10), textcoords="offset points",
                    ha="center", fontsize=9, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    ax.axvline(0, color="black", lw=0.8)
    ax.axvline(TRADEABLE_EDGE * 100, color="black", lw=0.8, ls="--", label=f"our line for Tradeable, {TRADEABLE_EDGE:+.2%}")
    ax.set_yticks(range(len(ROWS)), [label for *_, label in reversed(ROWS)], fontsize=9)
    ax.set_ylim(-0.5, len(ROWS) - 0.4)
    ax.set_xlabel("average trade after costs, less an ordinary day of the same funds and years, %")
    ax.set_title("Four down closes on SPY and QQQ: the edge a trade, and its 95% range", fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(argv):
    if "--live" not in argv:
        print(f"Would write {CHART}. Add --live.")
        return
    draw(json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))["windows"], CHART)
    print(f"Wrote {CHART}")


if __name__ == "__main__":
    main(sys.argv[1:])
