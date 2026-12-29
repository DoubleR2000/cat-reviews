"""I-073 Double 7's: what could the money do on the days the rule is out of SPY? Asked after the judged run, so reported, not judged.

    python idle_days.py          # prints the numbers, writes nothing
    python idle_days.py --live   # writes idle_days.json

The money is in SPY while Double 7's holds it. The rest of the time it is in one other thing, or in Treasury bills. All fills are at
the open and cost 0.05% a side; a filler with a condition is judged at the close and bought at the next open. January 2008 on.
The Sharpe ratio counts only what was earned over bills. Moving in and out of bills is free, as for cash a broker pays interest on;
`checks` has the bills choice with that cost, and the share funds at lower costs.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

import battery
import class_portfolio
import classes
import data
import page_numbers

HERE = Path(__file__).resolve().parent
START, SPLIT, END = date(2008, 1, 1), date(2017, 1, 1), date(2100, 1, 1)
PERIODS = {"all": (START, END), "to 2016": (START, SPLIT), "2017 on": (SPLIT, END)}
COST = classes.COST
FUNDS = ("TLT", "IEF", "AGG", "LQD", "GLD", "DBC", "EFA", "EEM")     # chosen before any result was seen


def after(mask):
    """The nights that follow those days: whoever held at yesterday's close has the night."""
    return np.append(False, mask[:-1])


def moves(opens, closes):
    """(last close to open, open to close) of each day."""
    return np.append(0.0, opens[1:] / closes[:-1] - 1), closes / opens - 1


def together(first, second, bills):
    """Daily returns of money that is in `first`, in `second`, or in bills. Each is (days held from the open, night moves, day moves, costs)."""
    grown, busy = np.ones(len(bills)), np.zeros(len(bills), bool)
    for held, night, day, cost in (first, second):
        grown *= (1 + np.where(after(held), night, 0)) * (1 + np.where(held, day, 0)) - cost
        busy |= after(held)
    return grown * (1 + np.where(busy, 0, bills)) - 1


def switches(held):
    """The cost of each day a position is opened or closed."""
    return COST * (held != after(held))


def on_days(fund, days):
    """(opens, closes) of a fund on SPY's days; a day it has no bar repeats its last close."""
    f = pl.DataFrame({"date": fund["date"], "open": fund["open"], "close": fund["close"]})
    x = pl.DataFrame({"date": days}).join(f, on="date", how="left").sort("date").with_columns(pl.col("close").forward_fill())
    x = x.with_columns(pl.col("open").fill_null(pl.col("close")))
    return x["open"].to_numpy(), x["close"].to_numpy()


def fund_filler(fund, days, free, only_uptrend):
    opens, closes = on_days(fund, days)
    wanted = np.isfinite(opens)
    if only_uptrend:
        up = dict(zip(fund["date"].tolist(), fund["up"]))
        wanted = wanted & after(np.array([up.get(d, False) for d in days.tolist()]))
    held = free & wanted
    night, day = moves(opens, closes)
    return held, np.nan_to_num(night), np.nan_to_num(day), switches(held)


def same_rule_filler(groups, days, free):
    """Double 7's own trades on other funds: every day an equal share in each one that is open, and every change of a share pays."""
    number = {d: k for k, d in enumerate(days.tolist())}
    held, nights, opens_to_close = [], [], []
    for cls in groups:
        for ticker in classes.members(cls):
            if ticker in ("SPY", "IVV", "VOO"):                      # the same fund as SPY under other names
                continue
            f, listed, mine = classes.fund(ticker), classes.listed(ticker, cls), np.zeros(len(days), bool)
            for i, j in f["trades"]:
                first, last = (number.get(f["date"][bar].item()) for bar in (i + 1, j))
                if listed[i] and first is not None and last is not None:
                    mine[first:last + 1] = True
            night, day = moves(*on_days(f, days))
            held.append(mine & free), nights.append(np.nan_to_num(night)), opens_to_close.append(np.nan_to_num(day))
    held = np.array(held)
    share = held / np.maximum(held.sum(axis=0), 1)
    before = np.column_stack([np.zeros(len(share)), share[:, :-1]])
    return held.any(axis=0), (before * nights).sum(axis=0), (share * opens_to_close).sum(axis=0), COST * np.abs(share - before).sum(axis=0)


def rsi4_days(a):
    """Days RSI(4) PowerZones (I-041) holds SPY, bought at the open after its signal."""
    closes = pl.DataFrame({"date": battery.dates(a), "close": a["close"]}).with_columns(pl.col("date").cast(pl.Date))
    bar = {d: k for k, d in enumerate(closes["date"].to_list())}
    held = np.zeros(len(closes), bool)
    for trade in battery.I041.trades(closes).iter_rows(named=True):
        held[bar[trade["entry"]] + 1:bar[trade["exit"]] + 1] = True
    return held


def figures(returns, days, bills):
    out = {}
    for name, (lo, hi) in PERIODS.items():
        cut = page_numbers.perf.between(pl.DataFrame({"date": days, "ret": returns, "over": returns - bills, "invested": 1.0}), lo, hi)
        s = page_numbers.perf.stats(cut.select("date", "ret", "invested"))
        over = cut["over"].to_numpy()
        out[name] = {"a_year": s["cagr"], "vol": s["vol"], "max_dd": s["max_dd"], "sharpe": float(over.mean() / over.std(ddof=1) * 252 ** 0.5)}
    return out


def luck(over, against, draws=2000, block=63):
    """The Sharpe ratio less SPY's, and the range it stays in 95 times in 100 when the days are redrawn in blocks of a quarter."""
    rng, both = np.random.default_rng(0), np.array([over, against])
    size = both.shape[1]
    sharpe = lambda x: x.mean(axis=1) / x.std(axis=1, ddof=1) * 252 ** 0.5
    gaps = []
    for _ in range(draws):
        begin = rng.integers(0, size, size // block + 1)
        at = (begin[:, None] + np.arange(block)).ravel()[:size] % size
        gaps.append(np.subtract(*sharpe(both[:, at])))
    lo, hi = np.percentile(gaps, [2.5, 97.5])
    return {"gap": float(np.subtract(*sharpe(both))), "lo": float(lo), "hi": float(hi)}


def added_to_trend(gain, trades, uptrend, since):
    """What Double 7's adds to holding SPY above its average: all of it comes from trades it keeps when the price dips under."""
    a_year, t = class_portfolio.left_after(gain[since], [])
    each = []
    for i, j in trades:
        under = np.zeros(len(gain), bool)
        under[i + 1:j + 1] = ~uptrend[i + 1:j + 1]
        if under.any():
            each.append(float(gain[under | after(under)].sum()))
    return {"a_year": a_year, "t": t, "trades": len(each), "won": sum(x > 0 for x in each), "best_5": sum(sorted(each)[-5:]), "all": sum(each)}


def beside_rsi4(ours, theirs, holding, days, bills, since):
    """Double 7's and RSI(4) on SPY, alone and with half the money each, idle money in bills; then what Double 7's earns that the other and SPY don't explain."""
    lines = {"i041": theirs, "d7": ours, "half_half": (ours + theirs) / 2, "buy_hold": holding}
    over = lambda returns: (returns - bills)[since]
    a_year, t = class_portfolio.left_after(over(ours), [over(theirs), over(holding)])
    return {**{name: figures(returns, days, bills)["all"] for name, returns in lines.items()}, "left": a_year, "left_t": t}


def results():
    a, trades = page_numbers.spy_trades(START)
    days = battery.dates(a).astype("datetime64[D]")
    since, bills = days >= np.datetime64(START), data.bill_returns(days)
    night, day = moves(a["open"], a["close"])
    held = np.zeros(len(days), bool)
    for i, j in trades:
        held[i + 1:j + 1] = True
    free, nothing = ~held, np.zeros(len(days), bool)
    rule, empty = (held, night, day, switches(held)), (nothing, night, day, 0)
    fillers = {"cash": empty, "bills": empty}
    for ticker in FUNDS:
        for trend in (False, True):
            fillers[ticker + (" in uptrend" if trend else "")] = fund_filler(classes.fund(ticker), days, free, trend)
    rsi4 = rsi4_days(a)
    uptrend = fund_filler(classes.fund("SPY"), days, np.ones(len(days), bool), True)[0]
    for name, groups in (("share funds", ("Equity",)), ("bond funds", ("Bond",)), ("commodity funds", ("Commodity",)), ("all funds", classes.NAMES)):
        fillers[name] = same_rule_filler(groups, days, free)
    holding = np.append(0.0, a["close"][1:] / a["close"][:-1] - 1)
    out = {"SPY": figures(holding, days, bills)}
    for name, filler in fillers.items():
        paid = np.zeros(len(days)) if name == "cash" else bills
        out[name] = {**figures(together(rule, filler, paid), days, bills), "filled": float(filler[0][since & free].mean())}
    in_spy = lambda when: together((when, night, day, switches(when)), empty, bills)     # SPY again: nothing to sell when one rule hands it to the other
    for name, more in (("SPY in uptrend", uptrend), ("RSI(4)", rsi4)):
        out[name] = {**figures(in_spy(held | more), days, bills), "filled": float(more[since & free].mean())}
    out["trend alone"] = figures(in_spy(uptrend), days, bills)                             # without Double 7's
    over = lambda returns: (returns - bills)[since]
    beside_spy = {"SPY in uptrend": luck(over(in_spy(held | uptrend)), over(holding)), "bills": luck(over(in_spy(held)), over(holding)),
                  "trend alone": luck(over(in_spy(uptrend)), over(holding))}
    at_cost = lambda filler, side: figures(together((*rule[:3], rule[3] * side / COST), (*filler[:3], filler[3] * side / COST), bills), days, bills)
    cash = np.zeros(len(days))
    in_trade, half = held | after(held), figures(holding / 2, days, cash)["all"]
    earned = together((held, night, day, switches(held)), empty, cash)[since]
    a_day = earned.sum() / held[since].sum() - holding[since].mean()
    checks = {"share funds before costs": at_cost(fillers["share funds"], 0), "share funds at 0.02%": at_cost(fillers["share funds"], 0.0002)["all"],
              "bills, paid for": figures(together((*rule[:3], 2 * rule[3]), empty, bills), days, bills)["all"],
              "half in SPY": half, "extra_a_day": float(a_day),
              "extra_a_day_t": float(a_day / (earned[in_trade[since]].std(ddof=1) / in_trade[since].sum() ** 0.5))}
    held_days = np.log1p([a["open"][j + 1] / a["open"][i + 1] * (1 - 2 * COST) - 1 for i, j in trades]).sum() / sum(j - i for i, j in trades)
    ideal = {"a_year": float(np.exp(held_days * 252) - 1), "days": int(since.sum())}
    return {"choices": out, "ideal": ideal, "beside_spy": beside_spy, "checks": checks, "beside_rsi4": beside_rsi4(in_spy(held), in_spy(rsi4), holding, days, bills, since), "added_to_trend": added_to_trend(in_spy(held | uptrend) - in_spy(uptrend), trades, uptrend, since), "rsi4": {"days": int((rsi4 & since).sum()), "while_out": int((rsi4 & since & free).sum())},
            "last_day": str(days[-1])}


def main(live):
    found = results()
    for name, r in found["choices"].items():
        print(f"{name:20}" + " | ".join(f"{r[p]['a_year']:+7.1%} dd {r[p]['max_dd']:4.0%} sharpe {r[p]['sharpe']:5.2f}" for p in PERIODS), f"filled {r.get('filled', 1):.0%}")
    print({k: v for k, v in found.items() if k != "choices"})
    if live:
        (HERE / "idle_days.json").write_text(json.dumps(found, indent=1) + "\n")
        print("wrote idle_days.json")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
