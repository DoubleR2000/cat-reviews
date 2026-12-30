"""The I-073 page's own numbers and its downloadable trade list. Reported, not judged: the verdicts are run.py's.

    python page_numbers.py          # prints the numbers, writes nothing
    python page_numbers.py --live   # writes page.json and docs/files/I-073/trades.csv

Next-open fills and 0.05% a side unless a line says otherwise, total-return prices.
"""
import json
import sys
from datetime import date
from statistics import NormalDist
from pathlib import Path

import numpy as np
import polars as pl

import battery
import data
import engine as eng
from run import AFTER, BOOK_END, LINE2, d64, dates, from_, one_line, same_length, trend_on

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TRADES_CSV = ROOT / "docs" / "files" / "I-073" / "trades.csv"
sys.path.insert(0, str(ROOT / "tools"))
import perf  # noqa: E402

BOOK = date(1993, 1, 1)                              # SPY's first year; the book's data ends in 2007
LINE1_BAR = 2.85                                     # PLAN.md
NEAR = 5                                             # bars, as battery.i041_overlap


def spy_trades(lo, hi=None):
    a = battery.arr("SPY")
    return a, battery.kept(from_(eng.trades(a["close"], trend_on(a)), a, lo, hi), a)


def _summary(rows):
    """Edge a trade, its t (a t of the differences), the edge for each day held, over [(net, yardstick, held)]."""
    over = np.concatenate([net - base for net, base, _ in rows])
    held = np.concatenate([h for *_, h in rows])
    return {"n": len(over), "edge": float(over.mean()), "t": float(over.mean() / over.std(ddof=1) * len(over) ** 0.5),
            "a_day": float(over.sum() / held.sum()), "mean_hold": float(held.mean())}


def _fund_trades(tk, lo=AFTER, hi=None, exit_fn=None, n=7):
    a = battery.arr(tk)
    return a, battery.kept(from_(battery.trades_with(a, trend_on(a), exit_fn, n), a, lo, hi), a)


def _fund_rows(tickers, lo=AFTER, hi=None, exit_fn=None, n=7):
    rows = []
    for tk in tickers:
        a, t = _fund_trades(tk, lo, hi, exit_fn, n)
        if t:
            rows.append(same_length(a, t, "next_open", battery.cost(tk), lo, hi))
    return rows


def _exit_on_funds(tickers, exit_fn):
    """_summary, and the t when all the trades that begin in one week count as one."""
    rows, weeks = _fund_rows(tickers, exit_fn=exit_fn), []
    for tk in tickers:
        a, t = _fund_trades(tk, exit_fn=exit_fn)
        weeks += list(eng.iso_week(dates(a)[[i for i, _ in t]]))
    return _summary(rows) | {"t_week": eng.clustered_t(np.concatenate([net - base for net, base, _ in rows]), weeks)}


def same_length_edges():
    """The judged lines, the groups, the 39 settings and the exits, all against stretches of equal length."""
    index = data.arrays(data.sp500())
    t = from_(eng.trades(index["close"], trend_on(index)), index, *LINE2)
    out = {"lines": {"line_1": _summary(_fund_rows(["SPY"])), "line_2": _summary([same_length(index, t, "close", 0.0005, *LINE2)]),
                     "line_3": _summary(_fund_rows(data.EU_UK)), "to 2007": _summary(_fund_rows(["SPY"], BOOK, AFTER))}}
    info = pl.concat([f.select("ticker", "group") for f in (data.MARKETS, data.SECTORS)]).with_columns(
        pl.col("group").replace("Sectors", "US sectors"))
    out["groups"] = {g: _summary(_fund_rows(info.filter(pl.col("group") == g)["ticker"])) for g in info["group"].unique(maintain_order=True)}
    out["groups"]["All US"] = _summary(_fund_rows(info.filter(~pl.col("ticker").is_in(data.EU_UK))["ticker"]))
    out["n"] = {n: {"book_years": _summary(_fund_rows(["SPY"], BOOK, AFTER, n=n)),
                    "after": _summary(_fund_rows(["SPY"], n=n))} for n in range(2, 41)}
    rank = lambda era: np.argsort(np.argsort([-v[era]["a_day"] for v in out["n"].values()])) + 1
    before, after = rank("book_years"), rank("after")
    out["n_ranks"] = {"7_book_years": int(before[5]), "7_after": int(after[5]),
                      "correlation": float(np.corrcoef(before, after)[0, 1])}
    families = battery.exit_families()
    out["exits"] = {name: {"spy": _summary(_fund_rows(["SPY"], exit_fn=fn)), "us47": _exit_on_funds(battery.US, fn),
                           "eu8": _exit_on_funds(data.EU_UK, fn),
                           "book_years": _summary(_fund_rows(["SPY"], BOOK, AFTER, fn))}
                    for name, fn in (families["15a price"] | families["15b protective"]).items()}
    order = lambda era: sorted(out["exits"], key=lambda k: -out["exits"][k][era]["a_day"])
    out["exit_pick"] = {"best_in_book_years": order("book_years")[0],
                        "its_rank_after": order("spy").index(order("book_years")[0]) + 1, "of": len(out["exits"])}
    return out


def closes_later(lo, hi, wait):
    """The rule on the S&P 500 index with every entry and exit `wait` closes after its signal, against ordinary uptrend
    stretches that start as late. An index of shares that hadn't all traded that day moves on paper the day after; a fill
    one close later no longer counts that day. `fair` is the same against stretches of each trade's own length."""
    a = data.arrays(data.sp500())
    trend, years = trend_on(a), (dates(a) >= d64(lo)) & ((dates(a) < d64(hi)) if hi else True)
    later = {**a, "close": a["close"][wait:]}                              # later["close"][k] is the close `wait` days after k
    t = [(i, j) for i, j in from_(eng.trades(a["close"], trend), a, lo, hi) if j < len(later["close"])]
    net = eng.returns(t, later, "close", 0.0005)
    held = np.array([j - i for i, j in t])
    ordinary = {h: eng.baseline(later, trend, h, "close", years) for h in {int(np.median(held)), *held.tolist()}}
    base = ordinary[int(np.median(held))]
    return {"n": len(t), "edge": float(net.mean() - base.mean()), "t": eng.welch_t(net, base),
            "fair": _summary([(net, np.array([ordinary[h].mean() for h in held]), held)])}


def waiting():
    """closes_later for line 2, for all years together, since the book, and by decade; and line 2's two days that a wait changes."""
    spans = {"line_2": LINE2, "1950 on": (LINE2[0], None), "2008 on": (AFTER, None)}
    out = {name: {wait: closes_later(*span, wait) for wait in (0, 1, 2)} for name, span in spans.items()}
    out["decades"] = {f"{y}s": {wait: closes_later(f"{y}-01-01", f"{y + 10}-01-01", wait) for wait in (0, 1)} for y in range(1930, 2030, 10)}
    a = data.arrays(data.sp500())
    next_day = a["close"][1:] / a["close"][:-1] - 1
    t = from_(eng.trades(a["close"], trend_on(a)), a, *LINE2)
    mean = lambda days: float(next_day[days].mean())
    uptrend = np.flatnonzero(trend_on(a) & (dates(a) >= d64(LINE2[0])) & (dates(a) < d64(LINE2[1])))
    return out | {"day_after": {"signal": mean([i for i, _ in t]), "exit": mean([j for _, j in t]), "any_uptrend_day": mean(uptrend)}}


def rsi4_same_length():
    """I-041's own judged trades on SPY (close fills, both units, 0.05% a side, 2018 on) against equal lengths."""
    a, lo, cost = battery.arr("SPY"), "2018-01-01", battery.cost("SPY")
    d = dates(a)
    bar = {x: k for k, x in enumerate(pl.Series(d).to_list())}
    r = battery.I041.trades(pl.DataFrame({"date": d, "close": a["close"]})).filter(pl.col("entry") >= date(2018, 1, 1))
    t = [(bar[e], bar[x]) for e, x in zip(r["entry"], r["exit"])]
    _, base, held = same_length(a, t, "close", cost, lo)
    net = r["ret"].to_numpy() - 2 * cost
    median = eng.baseline(a, trend_on(a), int(np.median(held)), "close", d >= d64(lo)).mean()
    return {"judged_edge": float(net.mean() - median), "median_hold": float(np.median(held)), **_summary([(net, base, held)])}


def any_day_same_exit():
    """Entering on every uptrend day since 2008 with the book's exit, against stretches of equal length."""
    a = battery.arr("SPY")
    ends = eng.book_exit_flags(a["close"], 7)
    t = [(i, eng.first_after(ends, i)) for i in np.flatnonzero(trend_on(a) & (dates(a) >= d64(AFTER)))]
    t = battery.kept([(i, j) for i, j in t if j is not None], a)
    net, base, held = same_length(a, t, "next_open", battery.cost("SPY"), AFTER)
    return {"mean": float(net.mean()), "win": float((net > 0).mean()), **_summary([(net, base, held)])}


def trades_to_settle(s):
    """How many trades would show an edge of s["edge"] 8 times in 10 at line 1's bar (tools/bar.py's rule)."""
    spread = s["edge"] / s["t"] * s["n"] ** 0.5
    return float(((LINE1_BAR + 0.84) * spread / s["edge"]) ** 2)


def power_for_the_book(before, after):
    """Could line 1 have seen the edge the rule had in the book's own years, measured the same way? The chance of a t at
    the bar or above, and the trades it would take to have that chance 8 times in 10."""
    error, edge = after["edge"] / after["t"], before["edge"]
    return {"edge": edge, "chance": 1 - NormalDist().cdf(LINE1_BAR - edge / error),
            "trades_for_8_in_10": float(after["n"] * ((LINE1_BAR + 0.84) * error / edge) ** 2)}


def book_with_own_average():
    """The book's table for SPY with the 200-day average read on SPY itself, and how many of the trades counted in
    run.py begin before SPY has 200 days of its own."""
    a = data.arrays(data.frame("SPY", "as_traded", clean=False).filter(pl.col("date") <= BOOK_END))
    own = eng.trades(a["close"], trend_on(a))
    r = eng.returns(own, a, "close")
    on_index = eng.trades(a["close"], trend_on(a, ref=data.sp500()))
    return {"trades": len(own), "win_rate": float((r > 0).mean()), "avg": float(r.mean()),
            "before_day_200": sum(i < 199 for i, _ in on_index)}


def yardstick_overlap():
    """Line 1's t when the ordinary stretches are not counted as separate."""
    a, t = spy_trades(AFTER)
    net, base, h, _ = one_line(a, trend_on(a), t, "next_open", battery.cost("SPY"), AFTER)
    days = np.flatnonzero(trend_on(a) & (dates(a) >= d64(AFTER)))
    return {"t": eng.overlapping_welch_t(net, base, days[:len(base)], h)}


def deepest_close(a, trades):
    """How far SPY stood below the price paid at the lowest close while a trade was open, for the deepest of the trades:
    the day it was bought, that day, and the fall. No cost taken off. The exit is at an open, so its own day's close is out."""
    day, falls = dates(a), []
    for i, j in trades:
        held = a["close"][i + 1:j + 1] / a["open"][i + 1] - 1
        k = int(np.argmin(held))
        falls.append((float(held[k]), str(day[i + 1]), str(day[i + 1 + k])))
    fall, bought, low = min(falls)
    return {"fall": fall, "bought": bought, "day": low}


def without_the_best(count=5):
    """SPY's edge without its best trades: against the whole baseline, and with the same share of the baseline's best
    stretches removed too. Trimming one side only would punish any rule."""
    a, t = spy_trades(AFTER)
    net = np.sort(eng.returns(t, a, "next_open", battery.cost("SPY")))
    held = int(np.median([j - i for i, j in t]))
    base = np.sort(eng.baseline(a, trend_on(a), held, "next_open", dates(a) >= d64(AFTER)))
    fewer, fair = net[:-count], base[:-round(len(base) * count / len(net))]
    return {"rule_only": float(fewer.mean() - base.mean()), "both": float(fewer.mean() - fair.mean()),
            "both_t": eng.welch_t(fewer, fair)}


def portfolio(lo, hi):
    """tools/perf.stats of the rule on SPY, of holding SPY, and of holding it at the rule's share of the time; then the rule
    and SPY with idle money in bills: the return a year, and the Sharpe ratio of what was earned over bills."""
    a, t = spy_trades(lo, hi)
    held, nights = np.zeros(len(a["close"])), np.zeros(len(a["close"]))
    for i, j in t:
        held[i + 1:j + 1] = 1                        # the day bought (from the open) and the night sold (to the open) make one day
        nights[i + 2:j + 2] = 1                      # bought in the morning, so the night before the money was still in bills
    market = np.r_[0, a["close"][1:] / a["close"][:-1] - 1]
    frame = lambda r, inv: perf.between(pl.DataFrame({"date": dates(a), "ret": r, "invested": inv}), lo, hi)
    rule, hold = frame(battery.daily_pnl(a, t, battery.cost("SPY")), held), frame(market, np.ones(len(held)))
    share = rule["invested"].mean()
    scaled = hold.with_columns(pl.col("ret") * share, pl.col("invested") * share)
    paid_by_bills = data.bill_returns(dates(a))
    bills, idle = (frame(r, held)["ret"] for r in (paid_by_bills, paid_by_bills * (1 - nights)))
    paid = {name: {"cagr": perf.stats(r)["cagr"], "sharpe": perf.stats(r.with_columns(pl.col("ret") - bills))["sharpe"]}
            for name, r in (("strategy", rule.with_columns(pl.col("ret") + idle)), ("buy_and_hold", hold))}
    return {"strategy": perf.stats(rule), "buy_and_hold": perf.stats(hold), "scaled": perf.stats(scaled), "idle_money_in_bills": paid}


def period(lo, hi):
    a, t = spy_trades(lo, hi)
    net = eng.returns(t, a, "next_open", battery.cost("SPY"))
    s = battery.stats(a, trend_on(a), t, battery.cost("SPY"), lo, hi)
    return {"trades": s, "shape": perf.trade_stats(net), "portfolio": portfolio(lo, hi)}


def fade(before, after):
    """How much edge went after the book, and the t of that drop (two independent stretches of trades)."""
    error = lambda s: s["edge"] / s["t"]
    drop = before["edge"] - after["edge"]
    return {"drop": drop, "t": drop / float(np.hypot(error(before), error(after)))}


def overlap_by_chance():
    """Double 7 entries near an I-041 entry, beside the share of all uptrend days that are just as near one."""
    a, t = spy_trades(AFTER)
    d = dates(a)
    closes = pl.DataFrame({"date": d, "close": a["close"]})
    bar = {x: k for k, x in enumerate(closes["date"].to_list())}
    rsi = np.array([bar[e] for e in battery.I041.trades(closes)["entry"].to_list() if e >= AFTER])
    near = lambda i: bool(np.any(np.abs(rsi - i) <= NEAR))
    uptrend = np.flatnonzero(trend_on(a) & (d >= d64(AFTER)))
    return {"near": sum(near(i) for i, _ in t), "entries": len(t),
            "any_uptrend_day": float(np.mean([near(i) for i in uptrend]))}


def reach_the_close():
    """The entry price (lowest of the last 6 closes) is known the evening before, and so is the average of the last 199, which
    the close must beat. An order is set when the first is above the second. How often would it buy when the rule doesn't?"""
    a = battery.arr("SPY")
    trend = trend_on(a)
    out_of_a_trade = np.ones(len(trend), bool)
    for i, j in eng.trades(a["close"], trend):
        out_of_a_trade[i + 1:j + 1] = False
    close = a["close"]
    order = np.zeros(len(close), bool)
    for i in range(199, len(close)):
        order[i] = close[i - 6:i].min() > close[i - 199:i].mean()
    bought = order & eng.at_low(close, 7) & (dates(a) >= d64(AFTER)) & out_of_a_trade
    _, t = spy_trades(AFTER)
    return {"days_an_order_buys": int(bought.sum()), "of_which_the_rule_does_not": np.datetime_as_string(dates(a)[bought & ~trend]).tolist(),
            "open_above_the_buy_close": float(np.mean([a["open"][i + 1] / a["close"][i] - 1 for i, _ in t])),
            "open_above_the_sell_close": float(np.mean([a["open"][j + 1] / a["close"][j] - 1 for _, j in t]))}


def _listed(ticker, market, group, a, t, fill, cost):
    """One row per trade; the fill is the open after each signal, or the signal's own close."""
    d, after = dates(a), 1 if fill == "next open" else 0
    net = eng.returns(t, a, fill.replace(" ", "_"), cost)
    day = lambda k: d[list(k)]
    return pl.DataFrame({"ticker": ticker, "market": market, "group": group, "fill": fill,
                         "entry_signal": day(i for i, _ in t), "entry": day(i + after for i, _ in t),
                         "exit_signal": day(j for _, j in t), "exit": day(j + after for _, j in t),
                         "bars": [j - i for i, j in t], "ret": net + 2 * cost, "net": net})


def trade_list():
    """Every trade of every fund from its 200-day average's start, then Line 2's on the S&P 500 index."""
    out = []
    for r in pl.concat([data.MARKETS.select("ticker", "market", "group"),
                        data.SECTORS.select("ticker", "market", "group")]).iter_rows(named=True):
        a = battery.arr(r["ticker"])
        t = battery.kept(eng.trades(a["close"], trend_on(a)), a)
        out.append(_listed(*r.values(), a, t, "next open", battery.cost(r["ticker"])))
    index = data.arrays(data.sp500())
    t = from_(eng.trades(index["close"], trend_on(index)), index, *LINE2)
    out.append(_listed("SP500", "S&P 500 index, 1950-1992", "Before the book", index, t, "close", 0.0005))
    return pl.concat(out).with_columns(pl.col("ret", "net").round(5), pl.col("group").replace("Sectors", "US sectors"))


def main(live):
    trades = trade_list()
    before, after = period(BOOK, AFTER), period(AFTER, date(2100, 1, 1))
    numbers = {"to 2007": before, "2008 on": after, "fade": fade(before["trades"], after["trades"]),
               "same_length": same_length_edges(), "waiting": waiting(), "trades_to_settle": trades_to_settle(after["trades"]),
               "power": power_for_the_book(before["trades"], after["trades"]), "own_average": book_with_own_average(),
               "yardstick_overlap": yardstick_overlap(),
               "any_day": any_day_same_exit(), "rsi4": rsi4_same_length(), "without_best_5": without_the_best(),
               "deepest_close": {"to 2007": deepest_close(*spy_trades(BOOK, AFTER)), "2008 on": deepest_close(*spy_trades(AFTER, date(2100, 1, 1)))},
               "overlap": overlap_by_chance(), "close": reach_the_close(),
               "trade_list": {"trades": trades.height, "markets": trades["ticker"].n_unique()}}
    print(json.dumps(numbers, indent=1))
    if live:
        (HERE / "page.json").write_text(json.dumps(numbers, indent=1) + "\n")
        TRADES_CSV.parent.mkdir(parents=True, exist_ok=True)
        trades.write_csv(TRADES_CSV)
        print("wrote page.json and", TRADES_CSV.relative_to(ROOT))


if __name__ == "__main__":
    main("--live" in sys.argv)
