"""I-073's charts, drawn from the result files and the dated price copy. Nothing here changes a result.

    python charts.py          # says what it would write
    python charts.py --live   # writes docs/img/I-073/*.png
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

import battery
import data
import engine as eng
import page_tables as tables
from page_numbers import spy_trades
from run import AFTER, d64, dates, trend_on

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
IMG = HERE.parents[1] / "docs" / "img" / "I-073"
RULE, RSI, HOLD, SCALED, SHADE, WIN, LOSS, TREND = ("#1f5fa8", "#d98b1f", "#444444", "#999999", "#f2e6c9", "#2e9e44",
                                                   "#d63031", "#e0a030")
GROUPS = {"US broad": "#1f5fa8", "US sectors": "#5aa0d8", "Sectors": "#5aa0d8", "Industries": "#7a7a7a",
          "Countries and regions (US-listed)": "#e0a030", "Bonds, gold, property": "#8e6cc0",
          "Europe and UK (local listings)": "#c0504d"}
WAITED = RSI                                         # fills one close later
START = "1993-01-01"
MARK = 2.85                                          # what the verdict asked of SPY


def _read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def _finish(fig, path, **layout):
    for ax in fig.axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(**layout)
    fig.savefig(path)
    plt.close(fig)


def equity(path):
    """Growth of 1 and drawdown on SPY: the rule, holding SPY, and holding it at the rule's share of the time."""
    a, t = spy_trades(START)
    rule = battery.daily_pnl(a, t, battery.cost("SPY"))
    hold = np.r_[0, a["close"][1:] / a["close"][:-1] - 1]
    share = sum(j - i for i, j in t) / len(hold)
    fig, (top, low) = plt.subplots(2, 1, figsize=(9, 6), dpi=110, sharex=True, gridspec_kw={"height_ratios": [3, 1.3]})
    for r, colour, label in ((rule, RULE, "Double 7's, next open, after costs"), (hold, HOLD, "holding SPY"),
                             (hold * share, SCALED, f"holding SPY with {share:.0%} of the money")):
        wealth = np.cumprod(1 + r)
        top.plot(dates(a), wealth, color=colour, lw=1.3, label=label)
        low.plot(dates(a), (wealth / np.maximum.accumulate(wealth) - 1) * 100, color=colour, lw=0.9)
    for ax in (top, low):
        ax.axvspan(dates(a)[0], d64(AFTER), color=SHADE, zorder=0)
    top.set_yscale("log")
    top.set_yticks([1, 2, 5, 10, 20], ["1", "2", "5", "10", "20"])
    top.minorticks_off()
    top.set_ylabel("growth of 1 (log scale)")
    top.set_title("SPY with dividends (shaded: the book's years)", fontsize=11)
    top.legend(frameon=False, fontsize=9)
    low.set_ylabel("drawdown, %")
    _finish(fig, path)


def twins(path, years=(2024, 2025)):
    """The last two full calendar years on SPY, with the days each rule was in a trade drawn underneath."""
    a, t7 = spy_trades(AFTER)
    d = dates(a)
    closes = pl.DataFrame({"date": d, "close": a["close"]})
    bar = {x: k for k, x in enumerate(closes["date"].to_list())}
    rsi = battery.I041.trades(closes)
    t41 = [(bar[e], bar[x]) for e, x in zip(rsi["entry"], rsi["exit"])]
    show = (d >= d64(f"{years[0]}-01-01")) & (d <= d64(f"{years[1]}-12-31"))
    fig, (top, low) = plt.subplots(2, 1, figsize=(9, 5), dpi=110, sharex=True, gridspec_kw={"height_ratios": [3.4, 1]})
    top.plot(d[show], a["close"][show], color="black", lw=1)
    top.plot(d[show], eng.sma(a["close"], 200)[show], color=TREND, lw=1, label="200-day average")
    top.set_ylabel("SPY, dividends added back")
    top.legend(frameon=False, fontsize=9)
    top.set_title(f"Two rules, one dip: SPY in {years[0]} and {years[1]}", fontsize=11)
    for y, trades, colour in ((1, t7, RULE), (0, t41, RSI)):
        for i, j in trades:
            if show[i] or show[j]:
                low.plot([d[i], d[j]], [y, y], color=colour, lw=9, solid_capstyle="butt")
    low.set_yticks([0, 1], ["RSI(4)", "Double 7's"])
    low.set_ylim(-0.6, 1.6)
    low.set_xlim(d[show][0], d[show][-1])
    low.set_xlabel("each block: the days that rule was in a trade")
    _finish(fig, path)


def decades(path):
    """Line 2's wider picture: the edge on the S&P 500 index in each decade, filled at the signal's close and one close later."""
    by = _read("page.json")["waiting"]["decades"]
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=110)
    for wait, side, colour, label in (("0", -0.2, RULE, "filled at the signal's close"), ("1", 0.2, WAITED, "filled one close later")):
        edge = [s[wait]["edge"] * 100 for s in by.values()]
        ax.bar(np.arange(len(by)) + side, edge, color=colour, width=0.36, label=label)
        for x, e in enumerate(edge):
            ax.text(x + side, e, f"{e:+.2f}".replace("-", "−"), ha="center", va="bottom" if e > 0 else "top", fontsize=7)
    ax.set_xticks(range(len(by)), [f"{decade}\n{s['0']['n']} trades" for decade, s in by.items()], fontsize=8.5)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    ax.axhline(0, color="black", lw=0.6)
    ax.margins(y=0.2)
    ax.set_ylabel("edge a trade over an ordinary stretch, %")
    ax.set_title("The same rule on the S&P 500 index, decade by decade (after costs)", fontsize=11)
    _finish(fig, path)


def family(path):
    """Every N from 2 to 40: the edge for each day held, in the book's years and after, against equal lengths."""
    by = _read("page.json")["same_length"]["n"]
    n = [int(k) for k in by]
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    for key, colour, label in (("book_years", TREND, "1993–2007, the book's years"),
                               ("after", RULE, "2008 on")):
        y = [by[k][key]["a_day"] * 100 for k in by]
        ax.plot(n, y, color=colour, marker="o", ms=3.5, lw=1.2, label=label)
        ax.scatter([7], [y[n.index(7)]], s=110, facecolor="none", edgecolor=LOSS, lw=1.6, zorder=3)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xlabel("N: in at an N-day low, out at an N-day high (red ring: the book's 7)")
    ax.set_ylabel("edge for each day held, %")
    ax.set_title("Was 7 special? Every N from 2 to 40 on SPY (next open, after costs)", fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    _finish(fig, path)


def funds(path):
    """The edge on each of the 79 funds, 2008 on."""
    edge = _read("battery.json")["travel"]["funds"]
    info = pl.concat([f.select("ticker", "group", "market") for f in (data.MARKETS, data.SECTORS)])
    rows = sorted((edge[r["ticker"]]["edge"] * 100, r["group"], f"{r['ticker']}  {r['market']}")
                  for r in info.iter_rows(named=True))
    fig, ax = plt.subplots(figsize=(9, 15), dpi=110)
    ax.barh(range(len(rows)), [r[0] for r in rows], color=[GROUPS[r[1]] for r in rows], height=0.7)
    ax.set_yticks(range(len(rows)), [r[2] for r in rows], fontsize=7.5)
    ax.set_ylim(-0.8, len(rows) - 0.2)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_xlabel("edge a trade over an ordinary uptrend stretch of the same fund, %")
    ax.set_title("Double 7's on 79 funds, 2008 on (next open, after costs)", fontsize=11)
    names = [g for g in GROUPS if g != "Sectors"]
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=GROUPS[g]) for g in names], names, frameon=False, fontsize=8.5,
              loc="lower right")
    _finish(fig, path)


def _panel(ax, a, average, i, j, net, before, after):
    """One trade: closes, the day's range, the 200-day average, and the fills at the opens after each signal."""
    lo, hi = max(i - before, 0), min(j + 1 + after, len(a["close"]) - 1)
    x = np.arange(lo, hi + 1)
    ax.vlines(x, a["low"][x], a["high"][x], color="#999999", lw=0.8)
    ax.plot(x, a["close"][x], color="black", lw=0.9)
    ax.plot(x, average[x], color=TREND, lw=0.9)
    ax.scatter([i + 1], [a["open"][i + 1]], marker="^", color=WIN, s=28, zorder=3)
    ax.scatter([j + 1], [a["open"][j + 1]], marker="v", color=LOSS, s=28, zorder=3)
    ax.axvspan(i + 1, j + 1, color=WIN if net > 0 else LOSS, alpha=0.08)
    ax.set_xticks([])
    ax.tick_params(labelsize=6)


def _spy_worst_first():
    a, t = spy_trades(AFTER)
    net = eng.returns(t, a, "next_open", battery.cost("SPY"))
    return a, eng.sma(a["close"], 200), [(t[k], net[k]) for k in np.argsort(net)]


def every_trade(path, columns=10):
    a, average, ranked = _spy_worst_first()
    rows = int(np.ceil(len(ranked) / columns))
    fig, axes = plt.subplots(rows, columns, figsize=(14, 1.45 * rows + 0.8), dpi=100)
    for ax in axes.flat[len(ranked):]:
        ax.axis("off")
    for ax, ((i, j), net) in zip(axes.flat, ranked):
        _panel(ax, a, average, i, j, net, before=8, after=4)
        ax.set_title(f"{dates(a)[i + 1].astype(object):%d %b %y}  {net:+.1%}", fontsize=7, color=LOSS if net <= 0 else "black")
    fig.suptitle(f"Double 7's on SPY: all {len(ranked)} trades since 2008, worst first. Green ^ entry, red v exit, both at the "
                 "open; orange: 200-day average", fontsize=10)
    _finish(fig, path, rect=(0, 0, 1, 0.985))


def _baskets():
    return [(tables.BASKETS[key], basket) for key, basket in _read("classes.json").items() if key in tables.BASKETS]


def steps(path):
    """The page in one picture: what is left of the average trade after each harder test, with the range luck allows."""
    labels = ("average\ntrade", "less the\nsame exit", "less an\nequal stretch", "less other\nfunds that day", "equal stretch,\nafter costs",
              "the same,\n2017 on")
    fig, axes = plt.subplots(len(_baskets()), 1, figsize=(9, 9.5), dpi=110, sharex=True)
    for ax, (name, b) in zip(axes, _baskets()):
        value, t = (np.array([b["steps"][k][i] for k in tables.STEPS]) for i in (0, 1))
        reach = np.abs(2 * value / t) * 100
        x, y = np.arange(len(value)), value * 100
        ax.axhline(0, color="black", lw=0.7)
        ax.errorbar(x, y, yerr=reach, fmt="o", ms=6, color=RULE, ecolor=RULE, elinewidth=1.1, capsize=3, zorder=2)
        for k, v in enumerate(y):
            ax.annotate(tables.pct(v / 100), (k, v), xytext=(8, 0), textcoords="offset points", fontsize=8.5,
                        va="center", bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
        ax.set_title(name, fontsize=10, loc="left")
        ax.set_ylabel("% a trade", fontsize=8.5)
        ax.tick_params(labelsize=8.5)
    axes[-1].set_xticks(x, labels)
    axes[-1].set_xlim(-0.3, len(labels) - 0.4)
    _finish(fig, path)


def exits_alone(path):
    """How often a trade ended higher: the rule, and the same exit after an entry on any uptrend day."""
    rows = _baskets()[::-1]
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=110)
    for y, (_, b) in enumerate(rows):
        rule, any_day = b["win"] * 100, b["any_day_win"] * 100
        ax.plot([any_day, rule], [y, y], color=SCALED, lw=2, zorder=1)
        ax.scatter([any_day], [y], s=70, facecolor="white", edgecolor=HOLD, lw=1.6, zorder=2, label="entry on any uptrend day" if y == 0 else None)
        ax.scatter([rule], [y], s=70, color=RULE, zorder=3, label="entry at the 7-day low" if y == 0 else None)
        ax.annotate(f"{rule:.0f}", (rule, y), xytext=(8, -3), textcoords="offset points", fontsize=9)
        ax.annotate(f"{any_day:.0f}", (any_day, y), xytext=(-20, -3), textcoords="offset points", fontsize=9)
    ax.axvline(50, color="black", lw=0.6, ls=":")
    ax.set_yticks(range(len(rows)), [name for name, _ in rows])
    ax.set_xlim(45, 80)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("trades in 100 that ended higher, after costs (same exit for both)")
    ax.legend(frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0, 1.16), ncol=2)
    _finish(fig, path)


def counting(path):
    """The same extra, its t when every trade, every week or every month counts as one draw."""
    ways = (("trade", "every trade", SCALED), ("week", "every week", RSI), ("month and overlap", "every month", RULE))
    rows = _baskets()
    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=110)
    for k, (way, label, colour) in enumerate(ways):
        t = [b["t_counted_by"][way] for _, b in rows]
        bars = ax.bar(np.arange(len(rows)) + (k - 1) * 0.26, t, width=0.24, color=colour, label=f"{label} is one draw")
        ax.bar_label(bars, [tables.num(v, 1) for v in t], fontsize=8.5, padding=2)
    ax.axhline(MARK, color=LOSS, lw=1.2, ls="--")
    ax.text(len(rows) - 0.55, MARK + 0.08, f"what the verdict asked: {MARK}", color="black", fontsize=8.5, ha="right")
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(range(len(rows)), [name.replace(" ", "\n", 1) for name, _ in rows], fontsize=9)
    ax.set_ylabel("t of the extra")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    _finish(fig, path)


def portfolio(path):
    """Growth of 1 of the three classes together: the rule and the two holdings at the rule's own risk."""
    g = _read("class_portfolio.json")["growth"]
    month = np.array(g["month"], "datetime64[M]")
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    for key, colour, label in (("trend", TREND, "holding above the 200-day average"), ("hold", HOLD, "holding"), ("rule", RULE, "Double 7's")):
        ax.plot(month, g[key], color=colour, lw=1.5)
        ax.annotate(label, (month[-1], g[key][-1]), xytext=(6, {"trend": 6, "hold": -1, "rule": -8}[key]), textcoords="offset points",
                    fontsize=9, va="center")
    ax.set_xlim(month[0], month[-1] + np.timedelta64(62, "M"))
    ax.set_xticks([np.datetime64(f"{y}-01", "M") for y in range(2008, 2027, 3)], range(2008, 2027, 3))
    ax.set_ylabel("growth of 1, after costs")
    ax.set_title("Shares, bonds and commodities together, every line at the same risk", fontsize=11, loc="left")
    _finish(fig, path)


def worst(path, count=6):
    a, average, ranked = _spy_worst_first()
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.2), dpi=110)
    for ax, ((i, j), net) in zip(axes.flat, ranked[:count]):
        _panel(ax, a, average, i, j, net, before=15, after=6)
        day = lambda k: f"{dates(a)[k].astype(object):%d %b %Y}"
        ax.set_title(f"{day(i + 1)} to {day(j + 1)}  {net:+.1%}  ({j - i} days)", fontsize=8.5)
    fig.suptitle("Double 7's on SPY: the six worst trades since 2008", fontsize=11)
    _finish(fig, path, rect=(0, 0, 1, 0.97))


def averages(path):
    """The edge above and below the average, for each length, with the range luck alone could give."""
    found = _read("asked.json")["averages"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), dpi=110, sharey=True)
    for ax, (key, name) in zip(axes, (("SPY", "SPY"), ("Equity", "30 share funds"))):
        rows = found[key]
        for shift, side, colour, label in ((-0.12, "above", RULE, "above the average"), (0.12, "below", RSI, "below it")):
            at = [(k, s[side]) for k, s in enumerate(rows.values()) if side in s]
            ax.errorbar([k + shift for k, _ in at], [s["edge"] * 100 for _, s in at], yerr=[2 * abs(s["edge"] / s["t"]) * 100 for _, s in at],
                        fmt="o", color=colour, ms=6, lw=1.4, label=label)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(range(len(rows)), ["none" if n == "0" else n for n in rows])
        ax.set_xlabel("days in the average")
        ax.set_title(name, fontsize=11)
    axes[0].set_ylabel("edge, % a trade after costs")
    axes[0].legend(frameon=False, fontsize=9, loc="upper left")
    _finish(fig, path)


CHARTS = {"averages.png": averages, "equity.png": equity, "twins.png": twins, "decades.png": decades, "family.png": family, "funds.png": funds,
          "trades_SPY.png": every_trade, "worst.png": worst, "steps.png": steps, "exit.png": exits_alone,
          "counting.png": counting, "portfolio.png": portfolio}


def main(live):
    if not live:
        print("Would write", ", ".join(CHARTS), "to docs/img/I-073. Add --live.")
        return
    IMG.mkdir(parents=True, exist_ok=True)
    for name, draw in CHARTS.items():
        draw(IMG / name)
        print("wrote", name)


if __name__ == "__main__":
    main("--live" in sys.argv)
