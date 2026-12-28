"""Every trade, exhibit by exhibit: one companion page per review, made the same way for every idea.

    C:\\Python311\\python.exe tools\\trade_report.py [I-041 ...]          # prints each exhibit's numbers, writes nothing
    C:\\Python311\\python.exe tools\\trade_report.py [I-041 ...] --live   # writes docs/trades/<id>.md + docs/img/<id>/trades_*.png

Exhibit 1: where the money comes from (trades worst to best, running total).
Exhibit 2: the average trade, day by day (holds of 3 days or more).
Exhibit 3: when it works best (five equal groups by conditions at entry). A description, not a rule.
Exhibit 4: is it fading? (average trade by year, rolling 3-year mean with its 95% band, the baseline).

Each review has an adapter (ADAPTERS) that turns its study's trade file into one shape: market, entry, exit,
net (after costs, in the trade's own direction), plus the market's daily closes and the review's baseline.
"""
import json
import math
import os
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import matplotlib
import matplotlib.ticker
import numpy as np
import polars as pl
from scipy.stats import t as student

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RT = ROOT / "data" / "rt"
REPL = ROOT / "replications"
DOCS = ROOT / "docs"
BLUE, GREY, RED, GREEN, SHADE = "#1f5fa8", "#888888", "#d63031", "#2e9e44", "#f2e6c9"
DAYS = 252
FEWEST_FOR_A_BAND = 10             # with fewer trades a 95% band would look far surer than it is


# ---- the numbers behind each exhibit (pure functions; tested on hand-built trades) ----

def concentration(net):
    """Trades sorted worst to best; the share of the total made by the best 20% and lost by the worst 5%."""
    x = np.sort(np.asarray(net, dtype=float))
    total = float(x.sum())
    top, worst = max(1, round(0.2 * len(x))), max(1, round(0.05 * len(x)))
    return {"sorted": x, "total": total, "n": len(x), "top_n": top, "worst_n": worst,
            "top20_share": float(x[-top:].sum() / total) if total else float("nan"),
            "worst5_share": float(x[:worst].sum() / total) if total else float("nan")}


def path(trades, closes, horizon):
    """Mean return from the entry close, day 0..horizon; a trade is held at its exit value after it closes."""
    rows = []
    for r in trades.iter_rows(named=True):
        c = closes[r["market"]]
        ix = {d: i for i, d in enumerate(c["date"].to_list())}
        px = c["close"].to_numpy()
        i0, i1 = ix[r["entry"]], ix[r["exit"]]
        rows.append(([px[min(i0 + d, i1)] / px[i0] - 1 for d in range(horizon + 1)], r["net"] > 0))
    paths = np.array([p for p, _ in rows])
    win = np.array([w for _, w in rows])
    mean = lambda m: paths[m].mean(axis=0) if m.any() else np.full(horizon + 1, np.nan)
    return pl.DataFrame({"day": list(range(horizon + 1)), "all": paths.mean(axis=0),
                         "winners": mean(win), "losers": mean(~win)})


def conditions(trades, closes):
    """Each trade with its market's state at the entry close, from that close and earlier only:
    vol_20d (annualised volatility of the last 20 daily returns), vs_200d (close / 200-day average - 1),
    prior_5d (close / close 5 bars before - 1)."""
    frames = []
    for m, c in closes.items():
        frames.append(c.sort("date").with_columns(
            vol_20d=(pl.col("close") / pl.col("close").shift(1) - 1).rolling_std(20) * math.sqrt(DAYS),
            vs_200d=pl.col("close") / pl.col("close").rolling_mean(200) - 1,
            prior_5d=pl.col("close") / pl.col("close").shift(5) - 1,
            market=pl.lit(m)).select("market", "date", "vol_20d", "vs_200d", "prior_5d"))
    state = pl.concat(frames)
    return trades.join(state, left_on=["market", "entry"], right_on=["market", "date"], how="left")


def groups(value, net, k=5, baseline=0.0):
    """Trades ranked by `value` and cut into k equal groups: value range, n, mean net, and the t of the mean
    against the review's baseline (an ordinary day or month of the same market), never against zero."""
    value, net = np.asarray(value, dtype=float), np.asarray(net, dtype=float)
    keep = ~np.isnan(value)
    order = np.argsort(value[keep], kind="stable")
    rows = []
    for part in np.array_split(order, k):
        v, x = value[keep][part], net[keep][part]
        sd = x.std(ddof=1) if len(x) > 1 else float("nan")
        rows.append({"lo": float(v.min()), "hi": float(v.max()), "n": len(x), "mean": float(x.mean()),
                     "t": float((x.mean() - baseline) / (sd / math.sqrt(len(x)))) if sd else float("nan")})
    return pl.DataFrame(rows)


def by_year(trades):
    return (trades.group_by(year=pl.col("entry").dt.year()).agg(n=pl.len(), mean=pl.col("net").mean())
            .sort("year"))


def rolling(trades, years=3):
    """For each year from the first full window: mean of the trades entered in the last `years` years, and its 95% range by Student's t
    (no band under FEWEST_FOR_A_BAND trades)."""
    t = trades.with_columns(year=pl.col("entry").dt.year())
    first, last = t["year"].min(), t["year"].max()
    rows = []
    for y in range(first + years - 1, last + 1):
        x = t.filter(pl.col("year").is_between(y - years + 1, y))["net"].to_numpy()
        if len(x) < 2:
            continue
        half = student.ppf(0.975, len(x) - 1) * x.std(ddof=1) / math.sqrt(len(x)) if len(x) >= FEWEST_FOR_A_BAND else None
        rows.append({"year": y, "n": len(x), "mean": float(x.mean()), "lo": None if half is None else float(x.mean() - half),
                     "hi": None if half is None else float(x.mean() + half)})
    return pl.DataFrame(rows, schema={"year": pl.Int64, "n": pl.Int64, "mean": pl.Float64, "lo": pl.Float64,
                                      "hi": pl.Float64})


# ---- each review's trades, in one shape ----

@dataclass
class Study:
    id: str
    title: str
    what: str                 # one line: which trades, which market, costs
    trades: pl.DataFrame      # market, entry, exit, net
    closes: dict              # market -> date, close (daily)
    baseline: float           # the review's baseline per trade (same direction as net)
    sample: tuple | None      # (first, last) date of the author's sample; None when the author never saw these markets
    side: int = 1             # +1 long, -1 short (the path is drawn in the trade's direction)
    starts: str = "the entry close"                  # the price exhibit 2's path starts from
    extra: dict = field(default_factory=dict)       # name -> per-trade values for exhibit 3
    baseline_is: str = ""     # which trades the baseline averages, when they are not all of this page's years
    split_total: bool = False  # exhibit 1's total also apart: the author's sample, and the other years
    pooled: tuple | None = None                     # (label, trades, closes) for exhibit 3 instead of `trades`
    judged_only: bool = False                       # exhibit 3 leaves out the author's sample


def _closes(path, since=None):
    d = pl.read_csv(path, try_parse_dates=True, infer_schema_length=None).rename(str.lower).select("date", "close").sort("date")
    return d if since is None else d.filter(pl.col("date") >= since)


def _i041():
    out, bars = RT / "rsi_out", RT / "rsi_2026-12-05" / "rt"
    n = json.loads((REPL / "rsi_powerzones" / "numbers.json").read_text(encoding="utf-8"))
    read = lambda k: pl.read_csv(out / f"python_{k}_30_25.csv", try_parse_dates=True).with_columns(market=pl.lit(k))
    closes = {k: _closes(bars / f"{k}.csv") for k in n}
    spy = read("SPY").select("market", "entry", "exit", "net")
    every = pl.concat([read(k).select("market", "entry", "exit", "net") for k in n])
    sys.path.insert(0, str(REPL / "rsi_powerzones"))
    from rules import wilder_rsi
    rsi = pl.concat([c.with_columns(rsi=pl.Series(wilder_rsi(c["close"], 4)), market=pl.lit(k)).select("market", "date", "rsi")
                     for k, c in closes.items()])
    with_rsi = lambda t: t.join(rsi, left_on=["market", "entry"], right_on=["market", "date"], how="left")["rsi"]
    return Study("I-041", "RSI(4) PowerZones",
                 "SPY, 30/25, every trade since 1993, dividends in, after 0.05% a side. Exhibit 3 pools all 55 ETFs, all years.",
                 spy, closes, n["SPY"]["verdict"]["baseline_mean"], (date(1993, 1, 29), date(2017, 12, 31)),
                 extra={"RSI(4) at entry": with_rsi(every)}, pooled=("all 55 ETFs, all years", every, closes))


def _i029():
    judged = json.loads((REPL / "month_end_panic" / "numbers.json").read_text(encoding="utf-8"))["windows"]["from_close"]["QQQ, after June 2003"]
    t = pl.read_csv(RT / "month_end_panic_out" / "python_from_close.csv", try_parse_dates=True).filter(pl.col("market") == "QQQ").select("market", "entry", "exit", "net")
    qqq = {"QQQ": _closes(RT / "index_2026-12-05" / "QQQ.csv")}
    book = (date(1999, 3, 10), date(2003, 6, 30))
    return Study("I-029", "End-of-month panic", "QQQ, buy the close of a month's last day that fell 1% or more from the day before, sell the next open, "
                 "after 0.05% round trip. This is the reading the verdict was set on; the review also gives the figures for a fall measured from "
                 "the day's open. Exhibits 1 and 4 show every trade, the 16 of the book's years among them; Exhibit 3 only the 44 since, which the verdict rests on. With eight or nine trades a bar, a t of 2 is weak: read none of its three dark bars as a finding. "
                 "The book's years end in June 2003, though Exhibit 4 shades all of 2003, the one judged trade of that year with it. 'The author's sample' below means the author's "
                 "years: the 16 trades there are ours, not the 13 the book shows by our notes.", t, qqq, judged["baseline_mean"], book, split_total=True,
                 baseline_is="any night of QQQ since June 2003, close to next open, at no cost", judged_only=True)


def _i033():
    from_2004 = json.loads((REPL / "four_down" / "numbers.json").read_text(encoding="utf-8"))["windows"]["fourth_only"]["from 2004, both"]
    t = pl.read_csv(RT / "four_down_out" / "python_fourth_only.csv", try_parse_dates=True).select("market", "entry", "exit", "net")
    closes = {m: _closes(RT / "index_2026-12-05" / f"{m}.csv") for m in ("SPY", "QQQ")}
    return Study("I-033", "Four down closes", "SPY and QQQ, buy the 4th down close in a row and no later one, sell the next close, "
                 "after 0.05% round trip. This is the reading the verdict was set on; the review also gives the figures for 4 or more. "
                 "SPY and QQQ often trade on the same day and move together, so the t values in Exhibit 3 and the band in Exhibit 4 are drawn too kindly. "
                 "The trades include the 91 of 1993–2003, when an ordinary day made +0.03%: matched to each trade's own years, the baseline in Exhibit 3 would be +0.04% and not +0.05%. There the 200-day bars leave out the 6 trades made before a fund had 200 days of "
                 "prices, and the volatility bars 1 made in its first 20. The best trade, SPY bought on 8 April 2025, lifts the last three "
                 "years in Exhibit 4: without it their other 24 trades average −0.19%.",
                 t, closes, from_2004["baseline_mean"], (date(1993, 1, 1), date(2003, 12, 31)), split_total=True,
                 baseline_is="an ordinary day of SPY and QQQ from 2004, at no cost")


def _i037():
    spx = _closes(RT / "sp500_2026-12-05" / "SP500.csv", date(1949, 1, 1))      # a year early: the 1950 trade needs its 200-day average
    judged = json.loads((REPL / "autumn_seasonal" / "numbers.json").read_text(encoding="utf-8"))["windows"]["judged: outside 1990-2020"]
    t = pl.read_csv(RT / "autumn_seasonal_out" / "python_autumn.csv", try_parse_dates=True).select(
        market=pl.lit("S&P 500"), entry="entry", exit="exit", net="net")
    return Study("I-037", "Autumn seasonal", "S&P 500, short from the last close before 16 September to the last "
                 "close on or before 9 October, every year since 1950, after 0.05% round trip.", t, {"S&P 500": spx},
                 judged["baseline_mean"], (date(1990, 1, 1), date(2020, 12, 31)), side=-1, split_total=True,
                 baseline_is="a short of any 17-day stretch in the judged years, at no cost")


def _i039():
    spx = _closes(RT / "sp500_2026-12-05" / "SP500.csv", date(1928, 1, 1))
    month_end = spx.group_by(m=pl.col("date").dt.truncate("1mo")).agg(last=pl.col("date").max()).sort("m")
    nxt = month_end.with_columns(next_last=pl.col("last").shift(-1))
    o = pl.read_csv(RT / "outside_month_out" / "python_trades.csv", try_parse_dates=True)
    t = (o.join(nxt, left_on="date", right_on="m", how="left")
         .select(market=pl.lit("S&P 500"), entry="last", exit="next_last", net="net"))
    n = json.loads((REPL / "outside_month" / "numbers.json").read_text(encoding="utf-8"))
    return Study("I-039", "Outside month", "S&P 500, buy the close of an outside month, sell the next month's close, "
                 "every case since 1962, after 0.1% round trip.", t, {"S&P 500": spx},
                 n["windows"]["out of sample"]["all_months_mean"], (date(1993, 1, 1), date(2003, 12, 31)),
                 baseline_is="an ordinary month outside the book's years")


def _i063():
    sys.path.insert(0, str(REPL / "santa_rally"))
    from run import COST_INDEX, MSCI
    w = pl.read_csv(RT / "santa_out" / "windows.csv", try_parse_dates=True).filter(pl.col("line") == "equities")
    closes = {m: pl.read_csv(RT / "santa_out" / "rt" / f"{m.replace(' ', '_')}.csv", try_parse_dates=True)
              .select(date="Date", close="Close") for m in MSCI.values()}
    t = w.select("market", "entry", "exit", net=pl.col("ret") - COST_INDEX)
    return Study("I-063", "Santa Claus rally", "13 MSCI country indices I hadn't looked at, local currency, from "
                 "the close of the 6th-last trading day of the year to the close of the 2nd January day, 1997-2025, "
                 "after 0.10% round trip. Trades in the same December move together, so the t values in"
                 " Exhibit 3 and the band in Exhibit 4 are drawn too kindly: use them for direction only."
                 " The last three years' own averages were +0.14%, +1.37% and +2.39%.",
                 t, closes, w["base"].mean(), None)


def _i073():
    n = json.loads((REPL / "double_sevens" / "numbers.json").read_text(encoding="utf-8"))
    listed = pl.read_csv(DOCS / "files" / "I-073" / "trades.csv", try_parse_dates=True)
    every = listed.filter(pl.col("fill") == "next open", pl.col("group") != "Europe and UK (local listings)").select(
        market="ticker", entry="entry_signal", exit="exit_signal", net="net")
    closes = {k: pl.read_csv(RT / "d7_rt" / f"{k}.csv", try_parse_dates=True).select(date="Date", close="Close")
              for k in every["market"].unique()}
    return Study("I-073", "Double 7's", "SPY, every trade since 1993, dividends in, filled at the open after each signal, "
                 "after 0.05% a side. Days are counted from the signal's close, so the first one includes a night the trade itself doesn't earn. Exhibit 3 pools all 71 US funds, each from its first year, so it holds more trades than the review's tables of the judged years.",
                 every.filter(pl.col("market") == "SPY"), closes, n["line_1"]["baseline_mean"],
                 (date(1993, 1, 29), date(2007, 12, 31)), pooled=("all 71 US funds", every, closes),
                 starts="the close of the signal day (the fill comes at the next open)")


def _i065():
    listed = pl.read_csv(DOCS / "files" / "I-065" / "trades.csv", try_parse_dates=True)
    sys.path.insert(0, str(REPL / "adaptive_allocation"))
    from data import wide
    prices = wide(pl.read_csv(REPL / "adaptive_allocation" / "markets.csv"))
    closes = {f: prices.select("date", close=pl.col(f)) for f in prices.columns if f != "date"}
    since = listed.filter(pl.col("entry") >= date(2015, 1, 1)).select("entry", "exit").unique().sort("entry")
    at = lambda f, d: closes[f].filter(pl.col("date") == d)["close"][0]  # noqa: E731
    ordinary = float(np.mean([at(f, x) / at(f, e) - 1 for e, x in since.iter_rows() for f in closes]))
    return Study("I-065", "Adaptive Asset Allocation", "One trade is one fund held for one month: entry at the close after a month's end, exit at the close "
                 "after the next. The list is in [trades.csv](../files/I-065/trades.csv). Each trade counts once here, whatever its weight, so a holding of 1% weighs as much as one of 90%: "
                 "these exhibits describe the picks, not the portfolio. The 0.20% round trip is charged on every trade, as if each fund were exited and entered again every month; "
                 "the review charges only what changes. Funds held in the same month move together, so the t values in Exhibit 3 and the band in Exhibit 4 are drawn too kindly.",
                 listed.select(market="fund", entry="entry", exit="exit", net=pl.col("ret") - 0.002), closes, ordinary,
                 (date(2007, 7, 1), date(2014, 12, 31)), split_total=True,
                 baseline_is="any of the ten funds over any of these months since 2015, at no cost")


ADAPTERS = {"I-065": _i065, "I-073": _i073, "I-063": _i063, "I-041": _i041, "I-039": _i039, "I-037": _i037, "I-033": _i033, "I-029": _i029}


def load(idea) -> Study:
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    return ADAPTERS[idea]()


# ---- the exhibits, drawn ----

def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)


def _pct(x, places=2):
    text, zero = f"{x:+.{places}%}", f"{0:.{places}%}"
    return zero if text[1:] == zero else text.replace("-", "−")


def _baseline(s, unit=""):
    return _pct(s.baseline) + unit + (f" ({s.baseline_is})" if s.baseline_is else "")


def exhibit1(s, out):
    c = concentration(s.trades["net"])
    cum = np.cumsum(c["sorted"]) * 100
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    ax.bar(range(c["n"]), c["sorted"] * 100, color=[RED if v <= 0 else BLUE for v in c["sorted"]], width=1.0)
    ax2 = ax.twinx()
    ax2.plot(range(c["n"]), cum, color="black", lw=1.2)
    ax2.set_ylabel("running total, % (black line)")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_xlabel(f"{c['n']} trades, worst to best")
    ax.set_ylabel("each trade, %")
    best, rest = float(c["sorted"][-c["top_n"]:].sum()), float(c["sorted"][:-c["top_n"]].sum())
    ax.set_title(f"Exhibit 1. The best {c['top_n']} trades make {_pct(best, 1)}; the other {c['n'] - c['top_n']} "
                 f"add up to {_pct(rest, 1)}", fontsize=10.5)
    _style(ax)
    ax2.spines[["top"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    win = float((c["sorted"] > 0).mean())
    worst = float(c["sorted"][:c["worst_n"]].sum())
    split = ""
    if s.split_total:
        inside = pl.col("entry").is_between(*s.sample)
        a, b = s.trades.filter(inside)["net"], s.trades.filter(~inside)["net"]
        split = f": {_pct(a.sum(), 1)} from the {a.len()} trades of the author's sample and {_pct(b.sum(), 1)} from the other {b.len()}"
    return (f"{c['n']} trades, {win:.0%} winners, adding up to {_pct(c['total'], 1)} (returns added, not compounded){split}. "
            f"The best {c['top_n']} (a fifth) make {_pct(best, 1)} between them, so the other {c['n'] - c['top_n']} add "
            f"up to {_pct(rest, 1)}, with every losing trade among them; the best single trade made {_pct(c['sorted'][-1], 1)}. The worst {c['worst_n']} (a twentieth) cost {_pct(worst, 1)}.")


def _closed_by(holds, day):
    share = float(np.mean(np.array(holds) <= day))
    return "every trade is closed by then" if share == 1 else f"{int(share * 100)}% of trades are closed by then"


def exhibit2(s, out):
    holds = []
    for m, g in s.trades.group_by("market"):
        ix = {d: i for i, d in enumerate(s.closes[m[0]]["date"].to_list())}
        holds += [ix[x] - ix[e] for e, x in zip(g["entry"], g["exit"])]
    horizon = int(min(np.percentile(holds, 90), 30))
    if np.median(holds) < 3:
        return None
    p = path(s.trades, s.closes, horizon).with_columns([pl.col(c) * s.side for c in ("all", "winners", "losers")])
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    ax.plot(p["day"], p["all"] * 100, color="black", lw=1.6, label="all trades")
    ax.plot(p["day"], p["winners"] * 100, color=GREEN, lw=1.2, label="trades that ended up")
    ax.plot(p["day"], p["losers"] * 100, color=RED, lw=1.2, label="trades that ended down")
    ax.axhline(0, color="black", lw=0.5)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    ax.set_xlabel(f"trading days after {s.starts}; a closed trade stays at its exit value", fontsize=9)
    ax.set_ylabel("return from there, before costs, %")
    ax.set_title("Exhibit 2. The average trade, day by day", fontsize=10.5)
    ax.legend(frameon=False, fontsize=8.5)
    _style(ax)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    d1 = p.filter(pl.col("day") == 1)
    return (f"Median hold {int(np.median(holds))} days. After one day the average trade is at "
            f"{_pct(d1['all'][0])}: the trades that end up are at {_pct(d1['winners'][0])}, the ones that end down at "
            f"{_pct(d1['losers'][0])}. Drawn to day {horizon} ({_closed_by(holds, horizon)}), before costs.")


def exhibit3(s, out):
    everything = ("the trades since the author's sample", s.trades.filter(pl.col("entry") > s.sample[1])) if s.judged_only else ("all of them", s.trades)
    label, trades, closes = s.pooled or (*everything, s.closes)
    c = conditions(trades, closes)
    own = "each fund's own" if s.pooled else "market"
    panels = {f"{own} volatility, last 20 days (annualised)": c["vol_20d"],
              "distance above the 200-day average": c["vs_200d"], "move over the 5 days before": c["prior_5d"]}
    panels.update(s.extra)
    # One panel a row, narrow: on a phone the chart shows near its own width, so the labels stay readable.
    fig, axes = plt.subplots(len(panels), 1, figsize=(5.6, 3.3 * len(panels) + 0.9), dpi=110, sharey=True,
                             squeeze=False, layout="constrained")
    lines, stands_out = [], False
    for ax, (name, v) in zip(axes.flat, panels.items()):
        g = groups(v.to_numpy(), c["net"].to_numpy(), baseline=s.baseline)
        stands_out |= bool((g["t"].fill_nan(0) >= 2).any())
        ax.bar(range(5), g["mean"] * 100, color=[BLUE if s.pooled or t >= 2 else "#9bbbe0" for t in g["t"].fill_nan(0)])
        for i, r in enumerate(g.iter_rows(named=True)):
            ax.text(i, r["mean"] * 100, f"n {r['n']:,}" + ("" if s.pooled else f"\nt {r['t']:.1f}"), ha="center",
                    va="bottom" if r["mean"] >= 0 else "top", fontsize=9)
        fmt = (lambda x: f"{x:.0f}") if "RSI" in name else (lambda x: f"{x:.1%}".replace("-", "−"))
        ax.set_xticks(range(5), [f"{fmt(a)}\nto {fmt(b)}" for a, b in zip(g["lo"], g["hi"])], fontsize=9)
        ax.axhline(0, color="black", lw=0.5)
        ax.axhline(s.baseline * 100, color=GREY, ls="--", lw=1.0)
        ax.margins(y=0.25)
        ax.set_title(name[0].upper() + name[1:], fontsize=11)
        ax.tick_params(axis="y", labelsize=9)
        _style(ax)
        lines.append(f"{name[0].upper() + name[1:]}: lowest fifth {_pct(g['mean'][0])}, highest fifth {_pct(g['mean'][-1])}")
    for row in axes:
        row[0].set_ylabel("average trade after costs, %", fontsize=10)
    key = f"dashed: {s.trades['market'][0]}'s ordinary trade" if s.pooled else "dark: t ≥ 2 above the baseline (dashed)"
    fig.suptitle(f"Exhibit 3. When it works best\n{label}, in five equal groups\n{key}", fontsize=12)
    fig.savefig(out)
    plt.close(fig)
    text = (f"{c.height:,} trades ({label}), average after costs, against a baseline of {_baseline(s)}. "
            + ". ".join(lines) + ".")
    if not s.pooled and not stands_out:
        text += " No bar here is dark: none is two standard errors above the baseline."
    return text


def exhibit4(s, out):
    y, r = by_year(s.trades), rolling(s.trades)
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    if s.sample:
        ax.axvspan(s.sample[0].year - 0.5, s.sample[1].year + 0.5, color=SHADE, label="the author's sample")
    ax.bar(y["year"], y["mean"] * 100, color=[BLUE if v > 0 else RED for v in y["mean"]], width=0.8, alpha=0.55,
           label="average trade, each year")
    if r["lo"].count():
        ax.fill_between(r["year"], r["lo"].to_numpy() * 100, r["hi"].to_numpy() * 100, color=GREY, alpha=0.25, label="95% band")
    ax.plot(r["year"], r["mean"] * 100, color="black", lw=1.4, label="last 3 years' trades")
    ax.axhline(s.baseline * 100, color=GREY, ls="--", lw=1.2, label=f"baseline ({_pct(s.baseline)})")
    ax.axhline(0, color="black", lw=0.5)
    ax.set_ylabel("average trade after costs, %")
    ax.set_title("Exhibit 4. Is it fading? The average trade by year, and over the last three years", fontsize=10.5)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="best")
    _style(ax)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    last = r.tail(1).row(0, named=True) if r.height else None
    if not s.sample:
        text = f"None of these markets is in the book: the average trade was {_pct(s.trades['net'].mean())} ({s.trades.height} trades)"
        return _last_years(text, r) + ". " + _baseline_reading(last, s)
    inside = s.trades.filter(pl.col("entry").is_between(*s.sample))["net"]
    before = s.trades.filter(pl.col("entry") < s.sample[0])["net"]
    after = s.trades.filter(pl.col("entry") > s.sample[1])["net"]
    outside = pl.concat([before, after])
    text = (f"In the author's sample ({s.sample[0].year}–{s.sample[1].year}) the average trade was "
            f"{_pct(inside.mean())} ({inside.len()} trades)")
    for word, x in (("before it", before), ("after it", after)):
        if x.len():
            text += f"; {word}, {_pct(x.mean())} ({x.len()} trades)"
    if before.len() and after.len():
        text += f"; outside it, {_pct(outside.mean())} ({outside.len()} trades)"
    return _last_years(text, r) + ". " + _baseline_reading(last, s)


def _last_years(text, r):
    last = r.tail(1).row(0, named=True) if r.height else None
    if last and last["lo"] is None:
        text += (f". Over the three years to the last trade ({last['year'] - 2}–{last['year']}): {_pct(last['mean'])} on "
                 f"{last['n']} trades, too few for a 95% band")
        if not r["lo"].count():
            text += f". No three years hold {FEWEST_FOR_A_BAND} trades (the most is {r['n'].max()}), so the chart has no band"
    elif last:
        text += (f". Over the last three years ({last['year'] - 2}–{last['year']}): {_pct(last['mean'])}, "
                 f"95% band {_pct(last['lo'])} to {_pct(last['hi'])}")
    return text


def _baseline_reading(last, s):
    text = f"The baseline is {_baseline(s, ' a trade')}."
    if last and last["lo"] is not None and last["lo"] <= s.baseline < last["hi"]:
        text += " The band reaches below the baseline, so these three years alone can't be told from ordinary trades."
    return text


def _how_to_read(s, n):
    if n == 2:
        return EXHIBITS[2][1].format(starts=s.starts)
    if n != 3:
        return EXHIBITS[n][1]
    market = s.trades["market"][0]
    line = POOLED_LINE.format(market=market) if s.pooled else OWN_LINE
    return EXHIBITS[3][1].format(line=line, bars=5 * (3 + len(s.extra)), whose="each fund's own" if s.pooled else "the market's")


def page(s, notes):
    """The companion page's markdown: the exhibits, each with one plain line of what it shows."""
    head = (f"# {s.id} {s.title}: every trade\n\n"
            f"Back to the review: [{s.id} {s.title}](../reviews/{s.id}.md)\n\n"
            f"{s.what} The same four exhibits are made for every review, by "
            "[one tool](https://github.com/DoubleR2000/cat-reviews/blob/main/tools/trade_report.py). They describe "
            "the trades; they don't change the verdict, and a rule read off them would be a new idea to test on its "
            "own. On a phone, tap a chart to see it full size.\n")
    blocks = [head]
    for n, (name, _) in EXHIBITS.items():
        if n not in notes:
            blocks.append(f"## Exhibit {n}. {name}\n\nLeft out: these trades last a day or less, so there is no "
                          "day-by-day path to draw.\n")
            continue
        img, text = notes[n]
        blocks.append(f"## Exhibit {n}. {name}\n\n*How to read it:* {_how_to_read(s, n)}\n\n![Exhibit {n}](../img/{s.id}/{img})\n\n"
                      f"{text}\n")
    return "\n".join(blocks)


OWN_LINE = ("The dashed line is the review's baseline, an ordinary trade in the same market; a dark bar is at least two standard "
            "errors above it (t of 2 or more).")
POOLED_LINE = ("The dashed line is {market}'s ordinary trade, not each fund's own, so a group of wild funds can stand far above it "
               "for being wild, and the volatility groups mostly separate calm funds from wild ones; they don't test nervous markets. Compare the bars with each other, and loosely: many of these trades fall on the same days in "
               "markets that move together, so there are far fewer separate cases than trades.")
EXHIBITS = {
    1: ("Where the money comes from",
        "every trade, worst on the left to best on the right, with the running total in black. An idea that lives "
        "on a few big winners is fragile: miss two of them and the result is gone."),
    2: ("The average trade, day by day",
        "the average path from {starts}, with the trades that ended up and down drawn apart. It shows "
        "how soon the return arrives and how deep the losers go before they are closed."),
    3: ("When it works best",
        "the trades cut into five equal groups by {whose} state on the entry day. {line} "
        "Among {bars} bars one can look striking by chance, so a rule "
        "read off this chart is a new idea, to be tested on its own years."),
    4: ("Is it fading?",
        "the average trade each year, the last three years' average and the baseline dashed. "
        "Where three years hold ten trades or more, a grey band shows the 95% range of their average; when it "
        "reaches down to the baseline, we can't tell those trades from ordinary ones."),
}


def report(idea, live):
    s = load(idea)
    img = DOCS / "img" / s.id
    if live:
        img.mkdir(parents=True, exist_ok=True)
    tmp = img if live else Path(os.environ.get("TEMP", ".")) / f"trade_report_{s.id}"
    tmp.mkdir(parents=True, exist_ok=True)
    notes = {}
    for n, name, draw in ((1, "trades_money.png", exhibit1), (2, "trades_path.png", exhibit2),
                          (3, "trades_when.png", exhibit3), (4, "trades_fading.png", exhibit4)):
        text = draw(s, tmp / name)
        if text is not None:
            notes[n] = (name, text)
        print(f"{s.id} {name}: {text}")
    md = page(s, notes)
    if live:
        (DOCS / "trades").mkdir(exist_ok=True)
        (DOCS / "trades" / f"{s.id}.md").write_text(md, encoding="utf-8", newline="\n")
        print("wrote", f"docs/trades/{s.id}.md and {len(notes)} images")
    else:
        print(f"Would write docs/trades/{s.id}.md and {len(notes)} images (drafts in {tmp}). Add --live.")


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    ideas = [a for a in argv if a.startswith("I-")] or list(ADAPTERS)
    for idea in ideas:
        report(idea, "--live" in argv)


if __name__ == "__main__":
    main(sys.argv[1:])
