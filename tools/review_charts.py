"""One chart per review, from the Python trades each study writes (data/rt/..., not in the repo).

    C:\\Python311\\python.exe tools\\review_charts.py          # says what it would write
    C:\\Python311\\python.exe tools\\review_charts.py --live   # writes docs/img/<idea>/*.png

Growth of 1 from compounding every trade after costs, against the same trades each earning the
baseline's average (the dashed line). The years the book tested are shaded: the claim is judged outside them.
"""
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


def markets_chart(numbers, path):
    """I-041 on each market: average trade after costs, the book's years beside the years after."""
    import json
    r = json.loads(numbers.read_text(encoding="utf-8"))
    names = [v["market"].split(" (")[0] + "\n" + k for k, v in r.items()]
    periods = lambda v: list(v["periods"].values())
    before = [periods(v)[0]["30/25"]["avg_net"] * 100 for v in r.values()]
    after = [periods(v)[-1]["30/25"]["avg_net"] * 100 for v in r.values()]
    x = range(len(names))
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    ax.bar([i - 0.2 for i in x], before, width=0.4, color=SHADE, edgecolor="#b8a571", label="to 2017")
    ax.bar([i + 0.2 for i in x], after, width=0.4, color=TRADE, label="2018 on")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_xticks(list(x), names, fontsize=8)
    ax.set_ylabel("average trade after costs, %")
    ax.set_title("I-041 RSI(4) PowerZones 30/25 on SPY and eight European and UK ETFs", fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def charts():
    """(path, function, args) for every chart; numbers are the baselines from each study's numbers.json."""
    om = pl.read_csv(RT / "outside_month_out" / "python_trades.csv", try_parse_dates=True)
    ci = RT / "calendar_index_out"
    read = lambda name: pl.read_csv(ci / name, try_parse_dates=True)
    i033 = pl.concat([read("python_I-033_SPY.csv"), read("python_I-033_QQQ.csv")]).select("date", "net")
    return [
        (IMG / "I-039" / "growth.png", growth_chart,
         (om.select("date", "net"), 0.0067, (date(1993, 1, 1), date(2003, 12, 31)),
          "I-039 Outside month on the S&P 500, 1962-2026: buy for the next month")),
        (IMG / "I-029" / "growth.png", growth_chart,
         (read("python_I-029_QQQ.csv").select("date", "net"), 0.00045, (date(1999, 3, 10), date(2003, 6, 30)),
          "I-029 QQQ after a month's last day falls 1% or more: close to next open")),
        (IMG / "I-033" / "growth.png", growth_chart,
         (i033, 0.00048, (date(1993, 1, 1), date(2003, 12, 31)),
          "I-033 SPY and QQQ after the 4th straight down close: close to next close")),
        (IMG / "I-037" / "years.png", autumn_chart, (read("python_I-037_autumn.csv"), -0.0062)),
        (IMG / "I-041" / "growth.png", growth_chart,
         (pl.read_csv(RT / "rsi_out" / "python_SPY_30_25.csv", try_parse_dates=True).select(date="entry", net="net"),
          0.0016, (date(1993, 1, 29), date(2017, 12, 31)),
          "I-041 RSI(4) PowerZones 30/25 on SPY, 1993-2026, after costs")),
        (IMG / "I-041" / "markets.png", markets_chart, (ROOT / "replications" / "rsi_powerzones" / "numbers.json",)),
    ]


def main(argv):
    only = [a for a in argv if a.startswith("I-")]
    todo = [c for c in charts() if not only or c[0].parent.name in only]
    if "--live" not in argv:
        print("Would write:", *[str(p.relative_to(ROOT)) for p, _, _ in todo], "Add --live.", sep="\n  ")
        return
    for path, draw, args in todo:
        path.parent.mkdir(parents=True, exist_ok=True)
        draw(*args, path)
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
