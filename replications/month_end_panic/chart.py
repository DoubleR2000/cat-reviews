"""The I-029 page's chart: each reading's edge over an ordinary night, with its 95% range.

    python chart.py          # says what it would write
    python chart.py --live   # writes docs/img/I-029/edges.png
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from rules import FROM_CLOSE, FROM_OPEN  # noqa: E402
from run import HERE, TRADEABLE_EDGE  # noqa: E402

CHART = HERE.parents[1] / "docs" / "img" / "I-029" / "edges.png"
JUDGED, BESIDE = "#2a6fbb", "#999999"
ROWS = ((FROM_CLOSE, "QQQ, book years", "fall from the day before's close\nbook years, to June 2003"),
        (FROM_CLOSE, "QQQ, after June 2003", "fall from the day before's close\nafter June 2003 (JUDGED)"),
        (FROM_OPEN, "QQQ, book years", "fall from the day's open\nbook years, to June 2003"),
        (FROM_OPEN, "QQQ, after June 2003", "fall from the day's open\nafter June 2003"))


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
    ax.set_xlabel("average trade after costs, less an ordinary night of QQQ in the same years, %")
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
