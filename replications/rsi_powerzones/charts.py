"""I-041 charts and the downloadable trade list, from what run.py --live wrote.

    C:\\Python311\\python.exe charts.py          # says what it would write
    C:\\Python311\\python.exe charts.py --live   # writes docs/img/I-041/*.png and docs/files/I-041/trades.csv

Reads numbers.json, data/rt/rsi_out/ (trades, daily returns) and the total-return bars in
data/rt/rsi_2026-12-05/rt/. Nothing here changes a result; it only draws them.
"""
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import perf  # noqa: E402
from rules import with_indicators, next_open, worst_fills

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data" / "rt" / "rsi_out"
BARS = ROOT / "data" / "rt" / "rsi_2026-12-05" / "rt"
IMG = ROOT / "docs" / "img" / "I-041"
FILES = ROOT / "docs" / "files" / "I-041"
STRAT, BH, SCALED, SHADE, WIN, LOSS = "#1f5fa8", "#444444", "#999999", "#f2e6c9", "#2e9e44", "#d63031"
GROUPS = {"US broad": "#1f5fa8", "US sectors": "#5aa0d8", "Countries and regions (US-listed)": "#e0a030",
          "Bonds, gold, property": "#8e6cc0", "Europe and UK (local listings)": "#c0504d"}
BOOK_END = date(2017, 12, 31)
SPLIT = date(2018, 1, 1)


def numbers():
    return json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))


def trades(k, rule="30_25"):
    return pl.read_csv(OUT / f"python_{k}_{rule}.csv", try_parse_dates=True)


def bars(k):
    return with_indicators(pl.read_csv(BARS / f"{k}.csv", try_parse_dates=True)).with_columns(
        sma=pl.col("close").rolling_mean(200))


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)


def equity(k, n, path):
    """Growth of 1 (log) for the strategy, buy-and-hold, and buy-and-hold at the strategy's average capital; drawdowns."""
    d = pl.read_csv(OUT / f"daily_{k}.csv", try_parse_dates=True)
    exposure = float(perf.strategy_returns(bars(k), trades(k), n[k]["cost_side"])["invested"].mean())   # whole period
    d = d.with_columns(scaled=pl.col("buy_and_hold") * exposure)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6), dpi=110, sharex=True, gridspec_kw={"height_ratios": [3, 1.3]})
    for col, colour, label in [("strategy", STRAT, "RSI(4) PowerZones 30/25, after costs"),
                               ("buy_and_hold", BH, "buy and hold"),
                               ("scaled", SCALED, f"buy and hold at {exposure:.0%} of capital (the strategy's average)")]:
        w = (1 + d[col]).cum_prod()
        a1.plot(d["date"], w, color=colour, lw=1.4 if col == "strategy" else 1.0, label=label)
        a2.plot(d["date"], (w / w.cum_max() - 1) * 100, color=colour, lw=1.0 if col == "strategy" else 0.8)
    for a in (a1, a2):
        a.axvspan(d["date"][0], BOOK_END, color=SHADE, zorder=0)
        _style(a)
    a1.set_yscale("log")
    a1.set_ylabel("growth of 1 (log scale)")
    a1.set_title(f"I-041 on {k} with dividends: strategy against buy and hold (shaded: the book's years)", fontsize=11)
    a1.legend(frameon=False, fontsize=8.5, loc="upper left")
    a2.set_ylabel("drawdown, %")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def markets(n, path):
    """Average trade after costs, 2018 on, every market, sorted, coloured by group; the dot is to 2017."""
    rows = sorted(((v["periods"]["2018 on"]["30/25"].get("avg_net", np.nan) * 100,
                    v["periods"]["to 2017"]["30/25"].get("avg_net", np.nan) * 100, k, v) for k, v in n.items()),
                  key=lambda r: r[0])
    fig, ax = plt.subplots(figsize=(9, 12), dpi=110)
    y = np.arange(len(rows))
    ax.barh(y, [r[0] for r in rows], color=[GROUPS[r[3]["group"]] for r in rows], height=0.7)
    ax.scatter([r[1] for r in rows], y, color="black", s=10, zorder=3, label="to 2017 (the book's years)")
    ax.set_yticks(y, [f"{r[2]}  {r[3]['market']}" for r in rows], fontsize=7.5)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_xlabel("average trade after costs, %  (bars: 2018 on)")
    ax.set_title("I-041 RSI(4) PowerZones 30/25 on 55 ETFs, with dividends", fontsize=11)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in GROUPS.values()]
    ax.legend(handles + [ax.collections[0]], list(GROUPS) + ["to 2017 (the book's years)"], frameon=False,
              fontsize=8, loc="lower right", bbox_to_anchor=(1, 0.085))      # above Brazil's dot
    _style(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def risk(n, path):
    """2018 on: Sharpe and maximum drawdown of the strategy against buy and hold, market by market."""
    order = sorted(n, key=lambda k: (list(GROUPS).index(n[k]["group"]), k))
    p = lambda k, who, m: (n[k]["periods"]["2018 on"]["portfolio"] or {}).get(who, {}).get(m, np.nan)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 12), dpi=110, sharey=True)
    y = np.arange(len(order))
    for ax, m, scale, label in [(a1, "sharpe", 1, "Sharpe ratio (cash earns nothing)"), (a2, "max_dd", 100, "maximum drawdown, %")]:
        s = [p(k, "strategy", m) * scale for k in order]
        b = [p(k, "buy_and_hold", m) * scale for k in order]
        ax.hlines(y, s, b, color="#cccccc", lw=1)
        ax.scatter(b, y, color=BH, s=14, label="buy and hold", zorder=3)
        ax.scatter(s, y, color=[GROUPS[n[k]["group"]] for k in order], s=18, label="strategy", zorder=3)
        ax.axvline(0, color="black", lw=0.5)
        ax.set_xlabel(label + ", 2018 on")
        _style(ax)
    a1.set_yticks(y, [f"{k}  {n[k]['market']}" for k in order], fontsize=7.5)
    a1.invert_yaxis()
    a1.legend(frameon=False, fontsize=8, loc="lower right")
    fig.suptitle("I-041 against buy and hold of the same ETF, 2018 on (grouped as in Connors' lists)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def fills(k, n, path):
    """The same trades under three fill rules, 2018 on, against the baseline."""
    t = trades(k).filter(pl.col("entry") >= SPLIT)
    b = pl.read_csv(BARS / f"{k}.csv", try_parse_dates=True)
    cost = n[k]["cost_side"]
    rows = [("close in, close out\n(the book)", t["net"].mean()),
            ("next open in,\nnext open out", next_open(b, t, cost)["net"].mean()),
            ("bar high in, bar low out\n(worst of the day)", worst_fills(b, t, cost)["net"].mean())]
    base = n[k]["verdict"]["baseline_mean"]
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    ax.bar([r[0] for r in rows], [r[1] * 100 for r in rows], color=[STRAT, STRAT, LOSS], width=0.55)
    for i, r in enumerate(rows):
        ax.text(i, r[1] * 100, f"{r[1]:+.2%}", ha="center", va="bottom" if r[1] > 0 else "top", fontsize=9)
    ax.axhline(base * 100, color=SCALED, ls="--", lw=1.2, label=f"baseline: an ordinary four-day uptrend hold ({base:+.2%})")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_ylabel("average trade after costs, %")
    ax.set_title(f"I-041 on {k}, 2018 on: how the fill changes the result", fontsize=11)
    ax.legend(frameon=False, fontsize=8.5)
    _style(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _trade_panel(ax, b, r, before=8, after=4, rsi_ax=None):
    ix = {x: i for i, x in enumerate(b["date"].to_list())}
    i0, i1 = max(ix[r["entry"]] - before, 0), min(ix[r["exit"]] + after, b.height - 1)
    w = b.slice(i0, i1 - i0 + 1)
    x = np.arange(w.height)
    ax.vlines(x, w["low"], w["high"], color="#888888", lw=0.8)
    ax.plot(x, w["close"], color="black", lw=0.9)
    ax.plot(x, w["sma"], color="#e0a030", lw=0.8)
    at = lambda d: ix[d] - i0
    ax.scatter([at(r["entry"])], [w["close"][at(r["entry"])]], marker="^", color=WIN, s=28, zorder=3)
    if r["added"] is not None:
        ax.scatter([at(r["added"])], [w["close"][at(r["added"])]], marker="^", color="#1f8a3a", s=28, zorder=3,
                   edgecolor="black", lw=0.5)
    ax.scatter([at(r["exit"])], [w["close"][at(r["exit"])]], marker="v", color=LOSS, s=28, zorder=3)
    ax.axvspan(at(r["entry"]), at(r["exit"]), color=(WIN if r["net"] > 0 else LOSS), alpha=0.08)
    ax.set_xticks([])
    ax.tick_params(labelsize=6)
    if rsi_ax is not None:
        rsi_ax.plot(x, w["rsi"], color=STRAT, lw=0.9)
        for lvl, c in [(30, WIN), (25, "#1f8a3a"), (55, LOSS)]:
            rsi_ax.axhline(lvl, color=c, lw=0.6, ls="--")
        rsi_ax.set_ylim(0, 100)
        rsi_ax.set_xticks([])
        rsi_ax.tick_params(labelsize=6)


def every_trade(k, path, since=SPLIT, cols=10):
    """Every trade from `since`, worst first: price, 200-day average, entry/add (^) and exit (v)."""
    b = bars(k)
    t = trades(k).filter(pl.col("entry") >= since).sort("net")
    rows = int(np.ceil(t.height / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(14, 1.45 * rows + 0.8), dpi=100)
    for ax in axes.flat[t.height:]:
        ax.axis("off")
    for ax, r in zip(axes.flat, t.iter_rows(named=True)):
        _trade_panel(ax, b, r)
        ax.set_title(f"{r['entry']:%d %b %y}  {r['net']:+.1%}", fontsize=7,
                     color=(LOSS if r["net"] <= 0 else "black"))
    fig.suptitle(f"I-041 on {k}: all {t.height} trades from {since:%Y}, worst first. Black: close; orange: 200-day "
                 "average; green ^ buy (dark: second unit); red v sell", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path)
    plt.close(fig)


def worst(keys, path, since=SPLIT, count=6):
    """The worst trades across `keys` from `since`, larger, with RSI(4) and its 30/25/55 lines underneath."""
    pick = (pl.concat([trades(k).filter(pl.col("entry") >= since).with_columns(ticker=pl.lit(k)) for k in keys])
            .sort("net").head(count))
    fig = plt.figure(figsize=(12, 6.5), dpi=110)
    grid = fig.add_gridspec(2 * 2, 3, height_ratios=[2.2, 1] * 2)
    cache = {}
    for i, r in enumerate(pick.iter_rows(named=True)):
        row, col = divmod(i, 3)
        ax, rax = fig.add_subplot(grid[2 * row, col]), fig.add_subplot(grid[2 * row + 1, col])
        b = cache.setdefault(r["ticker"], bars(r["ticker"]))
        _trade_panel(ax, b, r, before=15, after=6, rsi_ax=rax)
        ax.set_title(f"{r['ticker']}  {r['entry']:%d %b %Y} -> {r['exit']:%d %b %Y}  {r['net']:+.1%}  "
                     f"({r['bars']} days, {r['units']} unit{'s' if r['units'] > 1 else ''})", fontsize=8)
    fig.suptitle("I-041: the six worst trades on the five US index ETFs, 2018 on. Below each: RSI(4), "
                 "with the buy (30), add (25) and sell (55) lines", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path)
    plt.close(fig)


def trade_list(n, path):
    """One CSV of every trade, every market, both rules: what readers download."""
    frames = []
    for k, v in n.items():
        for rule in ("30_25", "25_20"):
            frames.append(trades(k, rule).with_columns(ticker=pl.lit(k), market=pl.lit(v["market"]),
                                                       rule=pl.lit(rule.replace("_", "/"))))
    out = pl.concat(frames).select("ticker", "market", "rule", "entry", "added", "exit", "bars", "units",
                                   pl.col("ret").round(5), pl.col("net").round(5))
    out.write_csv(path)


def todo():
    n = numbers()
    return [(IMG / "equity_SPY.png", equity, ("SPY", n)), (IMG / "markets.png", markets, (n,)),
            (IMG / "risk.png", risk, (n,)), (IMG / "fills.png", fills, ("SPY", n)),
            (IMG / "trades_SPY.png", every_trade, ("SPY",)),
            (IMG / "worst.png", worst, (["SPY", "MDY", "DIA", "QQQ", "IWM"],)),
            (FILES / "trades.csv", trade_list, (n,))]


def main(argv):
    jobs = todo()
    if "--live" not in argv:
        print("Would write:", *[str(p.relative_to(ROOT)) for p, _, _ in jobs], "Add --live.", sep="\n  ")
        return
    for path, draw, args in jobs:
        path.parent.mkdir(parents=True, exist_ok=True)
        draw(*args, path)
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
