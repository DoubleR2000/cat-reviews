"""I-073 step by step: each trade of Double 7's against ever harder yardsticks, on five baskets of funds.

SPY, the 30 most traded US-listed funds of each class (shares, bonds, commodities; the list rebuilt every January), and
the eight European and UK funds.

    python classes.py          # prints the results, writes nothing
    python classes.py --live   # writes classes.json beside this file

Exploratory: run after the judged lines, so reported and never judged. Entries 2008 on, filled at the next open, dividends
in, 0.05% a side (0.10% in Europe). The yardsticks are the columns of TRADE, the steps of the page are STEPS.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import polars as pl

import data
import engine as eng

HERE = Path(__file__).resolve().parent
NAMES = ("Equity", "Bond", "Commodity")              # the classes held as a portfolio in class_portfolio.py
BASKETS = ("SPY", *NAMES, "Europe")
PEERS = {"SPY": "Equity"}                            # SPY's "other funds the same day" are the 30 share funds
COST = data.COST["USD"]
COSTS = dict.fromkeys(BASKETS, COST) | {"Europe": data.COST["EUR"]}
STEPS = ("raw", "exit", "time", "others", "costs", "later")
SPLIT = np.datetime64("2017-01-01")                  # the two halves: 2008-2016 and 2017 on
LAST_DAY = int(np.datetime64("2030-01-01").astype("datetime64[D]").astype(int))     # size of the by-day tables
SHIFTS = [sign * k for k in range(15, 251, 2) for sign in (1, -1)]
TRADE = ("fund", "entry", "held", "gross",           # gross: open after the entry signal to open after the exit signal
         "any_day",                                  # average of the same exit after an entry on any uptrend day
         "any_day_win",                              # how often that ended higher after costs
         "any_day_win_gross",                        # and before them
         "same_length",                              # average uptrend stretch of the same fund and the same length
         "same_half",                                # the same, from days in the same half (SPLIT) as the entry only
         "others",                                   # the class's other uptrend funds over the same days
         "signal")                                   # index of the signal bar


@lru_cache(None)
def lists():
    by_class, funds = data.class_lists()
    every_year = lambda names: {y: names for y in by_class["Equity"]}
    return by_class | {"SPY": every_year(["SPY"]), "Europe": every_year(data.EU_UK)}, funds


def years(a):
    return a["date"].astype("datetime64[Y]").astype(int) + 1970


@lru_cache(None)
def fund(ticker):
    """Bars, uptrend days, the next exit bar after every day (-1: none), trades and volatility of one fund."""
    known = lists()[1].get(ticker)
    a = data.arrays(data.class_frame(known) if known else data.frame(ticker))
    a["date"] = a["date"].astype("datetime64[D]")
    c = a["close"]
    up = c > eng.sma(c, 200)
    ends = eng.book_exit_flags(c)
    following = np.full(len(c), -1)
    for i in range(len(c) - 2, -1, -1):
        following[i] = i + 1 if ends[i + 1] else following[i + 1]
    following[following + 1 >= len(c)] = -1
    squares = np.diff(np.log(c)) ** 2
    vol = np.full(len(c), np.nan)
    vol[63:] = np.sqrt(eng.sma(squares, 63)[62:] * 252)
    return {**a, "up": up, "exit": following, "vol": vol, "trades": [(i, j) for i, j in eng.trades(c, up) if j + 1 < len(c)]}


@lru_cache(None)
def listed(ticker, cls):
    """Days on which the fund is on its class's list."""
    on = {y for y, names in lists()[0][cls].items() if ticker in names}
    return np.isin(years(fund(ticker)), list(on))


def members(cls):
    return sorted({t for names in lists()[0][cls].values() for t in names})


def stretches(opens, days, h):
    """Open-to-open returns over h bars, entered the morning after each of `days`."""
    days = days[days + 1 + h < len(opens)]
    return opens[days + 1 + h] / opens[days + 1] - 1


@lru_cache(None)
def _same_day(cls, h):
    """(sum, count) by day number of h-bar returns from the next open, over every listed uptrend fund of the class."""
    total, count = np.zeros(LAST_DAY), np.zeros(LAST_DAY, int)
    for tk in members(cls):
        f = fund(tk)
        days = np.flatnonzero(f["up"] & listed(tk, cls))
        days = days[days + 1 + h < len(f["open"])]
        number = f["date"][days].astype(int)
        total[number] += stretches(f["open"], days, h)
        count[number] += 1
    return total, count


def _others(cls, day, h, own):
    total, count = (x[day.astype(int)] for x in _same_day(cls, h))
    return (total - own) / (count - 1) if count > 1 else np.nan


def trades(cls):
    """One row per trade of the basket since 2008, with its yardsticks, all before costs (any_day_win is after)."""
    rows, cost = [], COSTS[cls]
    for tk in members(cls):
        f = fund(tk)
        o, up = f["open"], f["up"] & listed(tk, cls)
        mine = [(i, j) for i, j in f["trades"] if up[i]]
        if not mine:
            continue
        days = np.flatnonzero(up & (f["exit"] >= 0))
        any_day = o[f["exit"][days] + 1] / o[days + 1] - 1
        length = {h: stretches(o, np.flatnonzero(up), h).mean() for h in {j - i for i, j in mine}}
        late = f["date"] >= SPLIT
        in_half = {(h, half): stretches(o, np.flatnonzero(up & (late == half)), h).mean() for h, half in {(j - i, late[i]) for i, j in mine}}
        for i, j in mine:
            gross, h = o[j + 1] / o[i + 1] - 1, j - i
            rows.append((tk, f["date"][i], h, gross, any_day.mean(), (any_day > 2 * cost).mean(), (any_day > 0).mean(), length[h], in_half[h, late[i]],
                         _others(PEERS.get(cls, cls), f["date"][i], h, gross), i))
    return pl.DataFrame(rows, schema=TRADE, orient="row")


def moved_copies(cls, t):
    """The average extra of the same trades moved together by each of SHIFTS bars: what luck with the dates can do."""
    by_fund = [(tk, g["signal"].to_numpy(), g["held"].to_numpy()) for (tk,), g in t.group_by("fund", maintain_order=True)]
    usual = {tk: _usual(tk, cls) for tk, *_ in by_fund}
    out = []
    for shift in SHIFTS:
        extra = []
        for tk, signal, held in by_fund:
            f = fund(tk)
            k = signal + shift
            ok = (k >= 0) & (k + 1 + held < len(f["open"]))
            k, h = k[ok], held[ok]
            on = (f["up"] & listed(tk, cls))[k]
            k, h = k[on], h[on]
            extra.append(f["open"][k + 1 + h] / f["open"][k + 1] - 1 - usual[tk][h])
        out.append(np.concatenate(extra).mean())
    return np.array(out)


def _usual(tk, cls, longest=250):
    days = np.flatnonzero(fund(tk)["up"] & listed(tk, cls))
    by_length = [stretches(fund(tk)["open"], days, h) for h in range(longest + 1)]
    return np.array([r.mean() if len(r) else 0.0 for r in by_length])


def excesses(t, cost):
    """{step: (return of each trade beyond that step's yardstick, entry day)}. `costs` charges the rule and not the holder,
    who owns the fund anyway; `later` is `costs` on entries from 2017, against stretches from those years only."""
    extra, day = (t["gross"] - t["same_length"]).to_numpy(), t["entry"].to_numpy()
    series = {"raw": t["gross"].to_numpy(), "exit": (t["gross"] - t["any_day"]).to_numpy(), "time": extra,
              "others": (t["gross"] - t["others"]).to_numpy(), "costs": extra - 2 * cost,
              "later": (t["gross"] - t["same_half"]).to_numpy() - 2 * cost}
    out = {}
    for name in STEPS:
        keep = np.isfinite(series[name]) & (day >= SPLIT if name == "later" else True)
        out[name] = series[name][keep], day[keep]
    return out


def steps(t, cost):
    """The average trade against each yardstick in turn: {step: (value, t)}."""
    return {name: (float(x.mean()), eng.overlap_t(x, day)) if len(x) else None for name, (x, day) in excesses(t, cost).items()}


def neighbours_down(cls, t, bars=5):
    """The share of the basket's other uptrend funds lower than `bars` days before: the average signal day (each day counts
    once, however many funds signal on it), and the average day."""
    down, count, own = np.zeros(LAST_DAY), np.zeros(LAST_DAY, int), {}
    for tk in members(cls):
        f = fund(tk)
        days = np.flatnonzero(f["up"] & listed(tk, cls))
        days = days[days >= bars]
        lower, number = f["close"][days] < f["close"][days - bars], f["date"][days].astype(int)
        down[number] += lower
        count[number] += 1
        own[tk] = dict(zip(number.tolist(), lower))
    some = count > 1
    at = [(int(d.astype(int)), own[tk]) for tk, d in zip(t["fund"], t["entry"].to_numpy().astype("datetime64[D]"))]
    others = {}
    for d, mine in at:
        if some[d]:
            others.setdefault(d, []).append((down[d] - mine.get(d, False)) / (count[d] - 1))
    return {"signal_days": float(np.mean([np.mean(x) for x in others.values()])), "any_day": float((down[some] / count[some]).mean())}


def summary(t, cost, copies=None):
    """Everything the page prints about one basket; returns in fractions."""
    net, extra = t["gross"].to_numpy() - 2 * cost, (t["gross"] - t["same_length"]).to_numpy()
    day = t["entry"].to_numpy()
    of_fund = t.with_columns(extra=extra).group_by("fund").agg(pl.col("extra").mean(), pl.len()).filter(pl.col("len") >= 10)
    own_half = (t["gross"] - t["same_half"]).to_numpy()
    half = lambda keep: (float(own_half[keep].mean()), eng.overlap_t(own_half[keep], day[keep]))
    return {"trades": len(net), "funds": t["fund"].n_unique(), "days": len(np.unique(day)), "win": float((net > 0).mean()),
            "any_day_win": float(t["any_day_win"].mean()), "win_gross": float((t["gross"] > 0).mean()),
            "any_day_win_gross": float(t["any_day_win_gross"].mean()), "net": float(net.mean()), "avg_win": float(net[net > 0].mean()),
            "avg_loss": float(net[net <= 0].mean()), "worst": float(net.min()), "held": float(t["held"].mean()),
            "break_even": float(extra.mean() / 2), "steps": steps(t, cost), "to_2016": half(day < SPLIT), "from_2017": half(day >= SPLIT),
            "t_counted_by": {"trade": float(extra.mean() / extra.std(ddof=1) * len(extra) ** 0.5),
                             "week": eng.clustered_t(extra, eng.iso_week(day)), "month and overlap": eng.overlap_t(extra, day)},
            "funds_above_zero": [int((of_fund["extra"] > 0).sum()), of_fund.height],
            "copies_beaten": None if copies is None else float((copies < extra.mean()).mean())}


def results():
    by = {cls: trades(cls) for cls in BASKETS}
    out = {cls: summary(t, COSTS[cls], moved_copies(cls, t)) for cls, t in by.items()}
    out["Equity"]["neighbours_down"] = neighbours_down("Equity", by["Equity"])
    out["All"] = summary(pl.concat([by[c] for c in NAMES]), COST)
    return out


def main(live):
    out = results()
    print(json.dumps(out, indent=1))
    if live:
        (HERE / "classes.json").write_text(json.dumps(out, indent=1) + "\n")
        print("wrote classes.json")


if __name__ == "__main__":
    main("--live" in sys.argv)
