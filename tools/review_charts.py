"""One chart per review, from the Python trades each study writes (data/rt/..., not in the repo).

    python tools/review_charts.py          # says what it would write
    python tools/review_charts.py --live   # writes docs/img/<idea>/*.png

Growth of 1 from compounding every trade after costs, against the same trades each earning the
baseline's average (the dashed line). The years the book tested are shaded: the claim is judged outside them.
"""
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RT = ROOT / "data" / "rt"
IMG = ROOT / "docs" / "img"
TRADE, BASE, SHADE = "#1f5fa8", "#888888", "#f2e6c9"


def growth_chart(trades, base_mean, book, title, path):
    t = trades.sort("date")
    t = t.with_columns(growth=(1 + pl.col("net")).cum_prod(),
                       base=(1 + base_mean) ** pl.int_range(1, t.height + 1, eager=True))
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    ax.axvspan(*book, color=SHADE, label="years the book tested")
    ax.step(t["date"], t["growth"], where="post", color=TRADE, lw=1.6, label="the trades, after costs")
    ax.plot(t["date"], t["base"], color=BASE, lw=1.2, ls="--", label="same trades at the baseline's average")
    ax.axhline(1, color="black", lw=0.5)
    ax.set_title(title, fontsize=11)
    ax.set_ylabel("growth of 1")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def autumn_chart(windows, base_short, path):
    w = windows.with_columns(short=-pl.col("ret") - 0.0005)
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    ax.axvspan(1989.5, 2020.5, color=SHADE, label="years the author showed (1990-2020)")
    colours = ["#2e9e44" if v > 0 else "#d63031" for v in w["short"]]
    ax.bar(w["year"], w["short"] * 100, color=colours, width=0.8)
    ax.axhline(base_short * 100, color=BASE, ls="--", lw=1.2, label="a short of any 15-day window, average")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_title("I-037 Short the S&P 500 from 16 Sep to 9 Oct: each year's result, after costs", fontsize=11)
    ax.set_ylabel("% per year")
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def charts():
    """(path, function, how to get its arguments) for every chart; each reads only its own study's files, when it is drawn."""
    read = lambda study, name: pl.read_csv(RT / study / name, try_parse_dates=True)
    ci = "calendar_index_out"
    om_judged = lambda: json.loads((ROOT / "replications" / "outside_month" / "numbers.json").read_text(encoding="utf-8"))["windows"]["out of sample"]
    i033 = lambda: pl.concat([read(ci, "python_I-033_SPY.csv"), read(ci, "python_I-033_QQQ.csv")]).select("date", "net")
    return [
        (IMG / "I-039" / "growth.png", growth_chart,
         lambda: (read("outside_month_out", "python_trades.csv").select("date", "net"), om_judged()["all_months_mean"],
                  (date(1993, 1, 1), date(2003, 12, 31)),
          "I-039 Outside month on the S&P 500, 1962-2026: buy for the next month")),
        (IMG / "I-029" / "growth.png", growth_chart,
         lambda: (read(ci, "python_I-029_QQQ.csv").select("date", "net"), 0.00045, (date(1999, 3, 10), date(2003, 6, 30)),
          "I-029 QQQ after a month's last day falls 1% or more: close to next open")),
        (IMG / "I-033" / "growth.png", growth_chart,
         lambda: (i033(), 0.00048, (date(1993, 1, 1), date(2003, 12, 31)),
          "I-033 SPY and QQQ after the 4th straight down close: close to next close")),
        (IMG / "I-037" / "years.png", autumn_chart, lambda: (read(ci, "python_I-037_autumn.csv"), -0.0062)),
    ]


def main(argv):
    only = [a for a in argv if a.startswith("I-")]
    todo = [c for c in charts() if not only or c[0].parent.name in only]
    if "--live" not in argv:
        print("Would write:", *[str(p.relative_to(ROOT)) for p, _, _ in todo], "Add --live.", sep="\n  ")
        return
    for path, draw, args in todo:
        path.parent.mkdir(parents=True, exist_ok=True)
        draw(*args(), path)
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
