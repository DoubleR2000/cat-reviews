"""What the I-029 page reports beside the verdict. None of it is judged.

    python checks.py          # prints everything, writes nothing
    python checks.py --live   # also writes checks.json

For each reading, on QQQ's trades after June 2003 unless it says otherwise:
- the edge without the best and the worst one and three trades.
- other cut-offs than 1%, and how many month-ends fell close to the line.
- four other yardsticks: every night but the trades, every month's last night, the month-ends that did not signal, and every night after a day that fell as much.
- other fills, each against any night or day filled the same way: the next close, the day after, and the worst price of each day.
- the round-trip cost at which the edge is gone, and dividends added back.
- by period, in the years to 2013 (the paper's last), in the last three years, and how many trades the two readings, and the two funds, share.
- how often the test would have passed had the true edge been the book's.
- what a trader would have had: nights held, growth, worst fall, beside holding the fund.
"""
import json
import sys
from statistics import NormalDist

import numpy as np
import polars as pl

from rules import FALL, FROM_CLOSE, FROM_OPEN, READINGS, every_night, fell, moves
from run import COST, DATA, ETFS, HERE, TRADEABLE_EDGE, TRADEABLE_T, after_book, against_any_night, in_book, load, need, show, summary

import perf  # noqa: E402  run.py puts tools/ on the path
from prices import total_return  # noqa: E402

CUTOFFS = (0.005, 0.009, 0.01, 0.011, 0.015, 0.02)
A_WHISKER = 0.001                                # a last day this close to the line, on either side
PAPER_ENDS = 2013                                # the last year in Etula and co-authors' sample
PERIODS = ((2003, 2009), (2010, 2019), (2020, 2026))
RECENT = (2024, 2026)
BOOK_CLAIM = 0.0132                              # the book's average trade, by our notes; taken as before costs
FILLS = ("the next close", "the next open to that day's close", "the day's high to the next day's low")


def without(nights, reading, best=0, worst=0):
    """The edge once the reading's best or worst trades are left out. The baseline keeps every night."""
    kept = np.sort(nights.filter(reading)["ret"].to_numpy())[worst:]
    return summary(kept[:len(kept) - best] - COST, nights["ret"].to_numpy())


def close_calls(daily, reading):
    """Month-ends after the book's years that signalled, or missed, by less than a tenth of a percent."""
    ends = after_book(moves(daily).with_columns(entry="date").filter("month_end"))
    return {"signals": ends.filter(fell(reading)).height, "signalled_by_less": ends.filter(fell(reading) & ~fell(reading, FALL + A_WHISKER)).height,
            "missed_by_less": ends.filter(~fell(reading) & fell(reading, FALL - A_WHISKER)).height}


def yardsticks(daily, reading):
    """The same trades against four other comparisons, none with a cost."""
    n = after_book(every_night(daily))
    net = n.filter(reading)["ret"].to_numpy() - COST
    against = {"every night but the trades": ~pl.col(reading), "every month's last night": pl.col("month_end"), "the month-ends that did not signal": pl.col("month_end") & ~pl.col(reading),
               "every night after a fall of 1%": fell(reading)}
    return {k: summary(net, n.filter(which)["ret"].to_numpy()) for k, which in against.items()}


def other_fill(daily, fill):
    """Every night filled another way. The signals don't change: only what the trade, and the ordinary one, make."""
    o, h, low, c = (pl.col(p) for p in ("open", "high", "low", "close"))
    ret = {FILLS[0]: c.shift(-1) / c, FILLS[1]: c.shift(-1) / o.shift(-1), FILLS[2]: low.shift(-1) / h}[fill] - 1
    return after_book(every_night(daily).drop("ret").join(daily.sort("date").select(entry="date", ret=ret), on="entry"))


def dividends(name):
    d = pl.read_csv(need(DATA / "dividends" / f"{name}.csv"), try_parse_dates=True).filter(pl.col("type") == "div")
    return d.select(date=pl.col("ex_date").cast(pl.Date), div="value")


def as_a_portfolio(nights, held_nights, reading):
    """All the money in the fund on the nights the rule holds it, in cash without interest on the others; and the fund itself,
    held day and night. `held_nights` carries close-to-close returns."""
    rule = nights.select(date="exit", ret=pl.when(reading).then(pl.col("ret") - COST).otherwise(0.0), invested=pl.col(reading).cast(pl.Float64))
    held = held_nights.select(date="exit", ret="ret", invested=pl.lit(1.0))
    return {"rule": perf.stats(rule), "held": perf.stats(held), "nights": nights.height, "nights_held": nights.filter(reading).height}


def chance_to_pass(edge, standard_error):
    """How often a test with this error would call a true `edge` Tradeable: over both lines, the edge and its t."""
    return 1 - NormalDist(edge, standard_error).cdf(max(TRADEABLE_EDGE, TRADEABLE_T * standard_error))


def listed(trades):
    return [(str(r["entry"]), r["ret"] - COST) for r in trades.iter_rows(named=True)]


def for_reading(reading, qqq, adjusted):
    nights = every_night(qqq)
    later, years = after_book(nights), pl.col("entry").dt.year()
    picked, s = later.filter(reading), against_any_night(later, reading)
    net = picked["ret"].to_numpy() - COST
    book_net = in_book(nights).filter(reading)["ret"].to_numpy() - COST
    book_edge = against_any_night(in_book(nights), reading)["edge"]
    recent = later.filter(years.is_between(*RECENT))
    close_to_close = other_fill(qqq, FILLS[0])
    return {
        "without the best": without(later, reading, best=1), "without the best three": without(later, reading, best=3),
        "without the worst": without(later, reading, worst=1), "without the worst two": without(later, reading, worst=2), "without the worst three": without(later, reading, worst=3),
        "best trades": listed(picked.sort("ret", descending=True).head(3)), "worst trades": listed(picked.sort("ret").head(3)),
        "sum": float(net.sum()), "book years, sum": float(book_net.sum()), "book years, best three": float(np.sort(book_net)[-3:].sum()),
        "median_trade": float(np.median(net)), "median_night": later["ret"].median(), "nights_up": float((later["ret"] > 0).mean()), "trade stats": perf.trade_stats(net),
        "cut-offs": {f"{f:.1%}": against_any_night(after_book(every_night(qqq, f)), reading) for f in CUTOFFS},
        "close calls": close_calls(qqq, reading), "yardsticks": yardsticks(qqq, reading),
        "fills": {f: against_any_night(other_fill(qqq, f), reading) for f in FILLS},
        "cost_that_ends_the_edge": s["edge"] + COST, "dividends added back": against_any_night(after_book(every_night(adjusted)), reading),
        "by period": {f"{a}-{b}": against_any_night(later.filter(years.is_between(a, b)), reading) for a, b in PERIODS},
        "to the end of the paper's years": against_any_night(later.filter(years <= PAPER_ENDS), reading),
        "last three years": against_any_night(recent, reading),
        "portfolio": as_a_portfolio(later, close_to_close, reading),
        "portfolio, book years": as_a_portfolio(in_book(nights), in_book(nights.drop("ret").join(
            qqq.select(entry="date", ret=pl.col("close").shift(-1) / pl.col("close") - 1), on="entry")), reading),
        "chance to pass": {"the book's claim": chance_to_pass(BOOK_CLAIM - COST - s["baseline_mean"], s["standard_error"]),
                           "half the book's claim": chance_to_pass(BOOK_CLAIM / 2 - COST - s["baseline_mean"], s["standard_error"]),
                           "our edge in the book's years": chance_to_pass(book_edge, s["standard_error"]), "our line, 0.30%": chance_to_pass(TRADEABLE_EDGE, s["standard_error"])}}


def shared(bars):
    """Trades the two readings share, and SPY's trades on a day QQQ has one."""
    nights = {m: every_night(d) for m, d in bars.items()}
    later = after_book(nights["QQQ"])
    days = lambda n, r: set(n.filter(r)["entry"])  # noqa: E731
    a, b = pl.col(FROM_CLOSE), pl.col(FROM_OPEN)
    net = lambda which: float(later.filter(which)["ret"].mean() - COST)  # noqa: E731
    return {"both readings, after June 2003": later.filter(a & b).height, "both readings, average": net(a & b),
            "only from the close before": later.filter(a & ~b).height, "only from the close before, average": net(a & ~b),
            "only from the open": later.filter(b & ~a).height, "only from the open, average": net(b & ~a),
            **{f"SPY on a QQQ day, {r}": len(days(nights["SPY"], r) & days(nights["QQQ"], r)) for r in READINGS},
            **{f"SPY on a QQQ day after June 2003, {r}": len(days(after_book(nights["SPY"]), r) & days(later, r)) for r in READINGS}}


def main(argv):
    bars = {m: load(m) for m in ETFS}
    adjusted = {m: total_return(d, dividends(m)) for m, d in bars.items()}
    result = {r: for_reading(r, bars["QQQ"], adjusted["QQQ"]) for r in READINGS}
    result["shared"] = shared(bars)
    later = after_book(every_night(bars["QQQ"]))
    ends = later.filter("month_end")["ret"].to_numpy()
    result["month-end nights, no cost"] = summary(ends, later["ret"].to_numpy())
    result["growth with dividends"] = float((1 + other_fill(adjusted["QQQ"], FILLS[0])["ret"]).product())
    _print("", result)
    if "--live" in argv:
        (HERE / "checks.json").write_text(json.dumps(result, indent=2, default=float), encoding="utf-8")
        print("Wrote checks.json.")
    else:
        print("Would write checks.json. Add --live.")


def _print(name, value):
    if isinstance(value, dict) and "cases" in value:
        show(name[-46:], value)
    elif isinstance(value, dict):
        for k, v in value.items():
            _print(f"{name} / {k}" if name else k, v)
    else:
        print(f"{name}: {value:.5f}" if isinstance(value, float) else f"{name}: {value}")


if __name__ == "__main__":
    main(sys.argv[1:])
