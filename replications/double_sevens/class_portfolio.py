"""I-073 as a portfolio: every fund on a class's list gets an equal slot; the rule against simply holding the same funds.

    python class_portfolio.py          # prints, writes nothing
    python class_portfolio.py --live   # writes class_portfolio.json beside this file

Exploratory. All returns are over 3-month Treasury bills (DGS3MO, as everywhere in this study), 2008 on, after 0.05% a side for the rule and the trend
holding; plain holding pays nothing, which flatters it a little. `sized` gives each position 10% / its own volatility,
never more than a full slot. Holdings are scaled to the rule's volatility before they are compared with it.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

import classes
import data
import engine as eng

HERE = Path(__file__).resolve().parent
RULE, HOLD, TREND = range(3)
START, SPLIT = np.datetime64("2008-01-01"), classes.SPLIT
TARGET_VOL = 0.10


@lru_cache(None)
def calendar():
    """SPY's trading days since 2008, and the return of bills on each."""
    days = classes.fund("SPY")["date"]
    days = days[days >= START]
    return days, data.bill_returns(days)


def position(f, first, last):
    """Daily profit for each 1 put in at the open of bar `first` and taken out at the open of bar `last`, after costs."""
    worth = np.append(f["close"][first:last], f["open"][last]) / f["open"][first]
    profit = np.diff(worth, prepend=1.0)
    profit[0] -= classes.COST
    profit[-1] -= classes.COST * worth[-1]
    return profit


def trend_spells(on):
    """(i, j): bars where a stretch of `on` days begins, and the first day after it; a spell still open ends two bars
    before the data does, so its exit can be filled."""
    for i in np.flatnonzero(on & ~np.append(False, on[:-1])):
        off = np.flatnonzero(~on[i:])
        j = i + off[0] if len(off) else len(on) - 2
        if j > i and j + 1 < len(on):
            yield i, j


def book(cls, sized=False):
    """Daily returns over bills of the rule, of holding, and of holding above the 200-day average (3 x days)."""
    days, bills = calendar()
    number = {d: k for k, d in enumerate(days.tolist())}
    slots = {y: len(names) for y, names in classes.lists()[0][cls].items()}
    profit, invested = np.zeros((3, len(days))), np.zeros((3, len(days)))
    for tk in classes.members(cls):
        f, on_list, year = classes.fund(tk), classes.listed(tk, cls), classes.years(classes.fund(tk))
        place = np.array([number.get(d, -1) for d in f["date"].tolist()])
        size = np.minimum(1, TARGET_VOL / np.maximum(f["vol"], 1e-6)) if sized else np.ones(len(place))
        share = np.array([slots.get(y, 1) for y in year], float)
        slot = size / share
        held = {RULE: [(i, j) for i, j in f["trades"] if on_list[i]], TREND: list(trend_spells(f["up"] & on_list))}
        for which, spells in held.items():
            for i, j in spells:
                if np.isnan(slot[i]):
                    continue
                at = place[i + 1:j + 2]
                real = at >= 0
                profit[which][at[real]] += slot[i] * position(f, i + 1, j + 1)[real]
                invested[which][at[:-1][at[:-1] >= 0]] += slot[i]
        yesterday = np.nan_to_num(np.append(np.nan, size[:-1]))       # a holding is sized on the day before
        weight = np.where(on_list, yesterday, 0.0) / share
        move = np.append(0.0, f["close"][1:] / f["close"][:-1] - 1)
        real = place >= 0
        profit[HOLD][place[real]] += (weight * move)[real]
        invested[HOLD][place[real]] += weight[real]
    return profit - invested * bills


def left_after(y, others, lags=21):
    """(a year, t) of what `y` earns beyond its exposure to `others` (least squares, Newey-West errors)."""
    z = np.column_stack([np.ones(len(y)), *others])
    b, *_ = np.linalg.lstsq(z, y, rcond=None)
    u = (y - z @ b)[:, None] * z
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    inverse = np.linalg.inv(z.T @ z)
    return float(b[0] * 252), float(b[0] / np.sqrt((inverse @ s @ inverse)[0, 0]))


def line(over, bills):
    wealth = np.cumprod(1 + over + bills)
    peak = np.maximum.accumulate(np.append(1.0, wealth))[1:]
    return {"a_year": float(wealth[-1] ** (252 / len(over)) - 1), "vol": float(over.std(ddof=1) * 252 ** 0.5),
            "sharpe": float(over.mean() / over.std(ddof=1) * 252 ** 0.5), "max_dd": float((wealth / peak - 1).min())}


def compare(returns):
    """The rule beside the two holdings at the rule's own risk, and what is left of it after both."""
    days, bills = calendar()
    rule, hold, trend = returns
    same_risk = lambda x: x * rule.std() / x.std()
    left, t = left_after(rule, [hold, trend])
    halves = {name: left_after(rule[k], [hold[k], trend[k]]) for name, k in (("to_2016", days < SPLIT), ("from_2017", days >= SPLIT))}
    return {"rule": line(rule, bills), "hold": line(same_risk(hold), bills), "trend": line(same_risk(trend), bills),
            "left": left, "left_t": t, **{f"left_{k}": v for k, v in halves.items()}}


def growth(returns):
    """Month-end growth of 1 for the chart: the rule, and the two holdings at its risk."""
    days, bills = calendar()
    month = days.astype("datetime64[M]")
    last = np.flatnonzero(np.append(month[1:] != month[:-1], True))
    rule, hold, trend = returns
    grow = lambda x: np.cumprod(1 + x * rule.std() / x.std() + bills)[last].round(4).tolist()
    return {"month": month[last].astype(str).tolist(), "rule": grow(rule), "hold": grow(hold), "trend": grow(trend)}


def results():
    out = {}
    for name, sized in (("equal", False), ("sized", True)):
        books = {cls: book(cls, sized) for cls in classes.NAMES}
        books["All"] = sum(books.values()) / len(books)
        out[name] = {cls: compare(r) for cls, r in books.items()}
        if not sized:
            out["growth"] = growth(books["All"])
    bills = calendar()[1]
    out["bills"] = float(np.prod(1 + bills) ** (252 / len(bills)) - 1)
    return out


def main(live):
    out = results()
    print(json.dumps({k: v for k, v in out.items() if k != "growth"}, indent=1))
    if live:
        (HERE / "class_portfolio.json").write_text(json.dumps(out) + "\n")
        print("wrote class_portfolio.json")


if __name__ == "__main__":
    main("--live" in sys.argv)
