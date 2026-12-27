"""What the I-037 page reports beside the verdict. None of it is judged.

    python checks.py          # prints everything, writes nothing
    python checks.py --live   # also writes checks.json

- the judged years apart: before the author's sample and after the book.
- the baseline charged the same cost as the trade.
- the same t values with only one ordinary stretch in 17 counted, since neighbouring ones share most of their days.
- how often an ordinary short made money.
- the baseline matched to each trade's own length, 14 to 18 trading days, in place of 17 for all.
- what the index itself did over the window: a holder's side of it, without costs.
- 2001 entered at the first close after the exchange reopened: on 10 September nobody knew it would stay shut.
- the judged years with an S&P 500 future to trade, 1982 on.
- the judged trades entered and left one trading day later.
- the author's years without their two best trades, which are 2008 and 2002.
- cuts made AFTER seeing the data: the window's two halves, the week after September's option expiry, and the book's
  worst week by its dates; then each of them by period.
- the window slid through the author's years: how many other starts did as well as the book's, held as long.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from rules import AUTUMN, rolling
from run import BOOK, COST, in_book, load, outside_book, short, show, summary, with_baseline

HERE = Path(__file__).resolve().parent
LATE_SEPTEMBER = ((9, 16), (9, 30))
EARLY_OCTOBER = ((10, 1), (10, 9))
WORST_WEEK = ((9, 21), (9, 25))                  # the book's
REOPENED = date(2001, 9, 17)                     # the exchange was shut from 11 to 14 September
FIRST_FUTURE = 1982                              # S&P 500 futures opened in April 1982
PERIODS = ((1950, 1969), (1970, 1989), (1950, 1981), (1982, 1989), (2021, 2026))
SLIDE = range(-120, 60)                          # trading days the start is moved by


def against(trades, base):
    return summary(short(trades), short(base, 0))


def third_friday(year):
    first = date(year, 9, 1)
    return first + timedelta(days=(4 - first.weekday()) % 7 + 14)


def expiry_week(daily):
    """Per year: the last close on or before September's third Friday to the last one on or before the next Friday."""
    rows = []
    for year in daily["date"].dt.year().unique().sort():
        entry, exit_ = (daily.filter(pl.col("date") <= third_friday(year) + timedelta(days=d)) for d in (0, 7))
        if entry.is_empty() or daily["date"][-1] < third_friday(year) + timedelta(days=7):
            continue
        rows.append({"year": year, "entry": entry["date"][-1], "exit": exit_["date"][-1], "bars": exit_.height - entry.height,
                     "ret": exit_["close"][-1] / entry["close"][-1] - 1})
    return pl.DataFrame(rows)


def with_own_baseline(daily, trades):
    n = int(trades["bars"].median())
    base = rolling(daily, n).filter(~pl.col("date").is_in(trades["entry"].to_list())).with_columns(year=pl.col("date").dt.year())
    return {"bars": n, "outside the author's years": against(outside_book(trades), outside_book(base)),
            "the author's years": against(in_book(trades), in_book(base)),
            "ordinary shorts that made money": float((short(outside_book(base), 0) > 0).mean()),
            "by period": {f"{a}-{b}": against(*(df.filter(pl.col("year").is_between(a, b)) for df in (trades, base)))
                          for a, b in PERIODS}}


def one_stretch_in(n, s, ordinary):
    """Welch's t again, with the baseline's error as if only every n-th stretch told us something new."""
    trade_part = s["standard_error"] ** 2 - ordinary.var(ddof=1) / len(ordinary)
    return s["edge"] / np.sqrt(trade_part + ordinary.var(ddof=1) / (len(ordinary) / n))


def matched_length(daily, trades, pick):
    """Welch's edge and t with each trade set against ordinary stretches of its own length."""
    chosen, mean, var = pick(trades), 0.0, 0.0
    for n, count in chosen["bars"].value_counts().iter_rows():
        base = rolling(daily, n).filter(~pl.col("date").is_in(trades["entry"].to_list())).with_columns(year=pl.col("date").dt.year())
        x, weight = short(pick(base), 0), count / chosen.height
        mean, var = mean + weight * x.mean(), var + weight ** 2 * x.var(ddof=1) / len(x)
    net = short(chosen)
    return {"edge": net.mean() - mean, "welch_t": (net.mean() - mean) / np.sqrt(net.var(ddof=1) / len(net) + var)}


def reopened_2001(daily, trades):
    close = dict(zip(daily["date"], daily["close"]))
    late = pl.col("year") == REOPENED.year
    return trades.with_columns(ret=pl.when(late).then(pl.col("exit").replace_strict(close) / close[REOPENED] - 1).otherwise("ret"))


def slide(daily, trades, n):
    """Mean short return over the author's years for the window started k trading days away, for each k."""
    closes = daily["close"].to_numpy()
    rows = {d: i for i, d in enumerate(daily["date"])}
    starts = np.array([rows[d] for d in in_book(trades)["entry"]])
    return {k: float(-(closes[starts + k + n] / closes[starts + k] - 1).mean()) for k in SLIDE}


def a_day_late(daily, trades):
    """The same trades, each entered and left at the next day's close. The baseline needs no change: it holds every start day."""
    later = dict(zip(daily["date"], daily["close"].shift(-1)))
    entry, exit_ = (np.array([later[d] for d in trades[c]]) for c in ("entry", "exit"))
    return trades.with_columns(ret=pl.Series(exit_ / entry - 1))


def without(df, years):
    return df.filter(~pl.col("year").is_in(years))


def main(argv):
    daily = load()
    trades, base, n = with_baseline(daily, AUTUMN)
    net = trades.with_columns(net=pl.Series(short(trades)))
    judged, judged_base = outside_book(trades), outside_book(base)
    before, after = (lambda d: d.filter(pl.col("year") < BOOK[0])), (lambda d: d.filter(pl.col("year") > BOOK[1]))
    best = in_book(net).sort("net", descending=True)["year"].head(2).to_list()
    slid = slide(daily, trades, n)
    ordinary = {"judged": short(judged_base, 0), "the author's": short(in_book(base), 0)}
    main_two = {"judged": against(judged, judged_base), "the author's": against(in_book(trades), in_book(base))}
    dated = -in_book(trades)["ret"].mean()
    listed = lambda df: df.filter(pl.col("year") >= FIRST_FUTURE)  # noqa: E731
    result = {
        "before the author's years": against(before(trades), before(base)), "after the book": against(after(trades), after(base)),
        "after the book, by year": {str(y): v for y, v in after(net).select("year", "net").iter_rows()},
        "judged, baseline pays the cost too": summary(short(judged), short(judged_base)),
        f"judged, {FIRST_FUTURE} on": against(listed(judged), listed(judged_base)),
        "t with one stretch in 17 counted": {k: one_stretch_in(n, s, ordinary[k]) for k, s in main_two.items()},
        "ordinary shorts that made money": {k: float((x > 0).mean()) for k, x in ordinary.items()},
        "baseline of each trade's own length": {"judged": matched_length(daily, trades, outside_book),
                                                "the author's": matched_length(daily, trades, in_book)},
        "a holder, judged years": {"mean": judged["ret"].mean(), "up": int((judged["ret"] > 0).sum())},
        "the author's, 2001 entered on 17 September": against(in_book(reopened_2001(daily, trades)), in_book(base)),
        "judged, one day later in and out": against(outside_book(a_day_late(daily, trades)), judged_base),
        "best years of the author's": best,
        "the author's, without the best": against(without(in_book(trades), best[:1]), without(in_book(base), best[:1])),
        "the author's, without the best two": against(without(in_book(trades), best), without(in_book(base), best)),
        "16 to 30 September": with_own_baseline(daily, with_baseline(daily, LATE_SEPTEMBER)[0]),
        "1 to 9 October": with_own_baseline(daily, with_baseline(daily, EARLY_OCTOBER)[0]),
        "week after September expiry": with_own_baseline(daily, expiry_week(daily)),
        "21 to 25 September": with_own_baseline(daily, with_baseline(daily, WORST_WEEK)[0]),
        "best_judged_year": outside_book(net).sort("net")[-1].select("year", "net").row(0),
        "worst_judged_year": outside_book(net).sort("net")[0].select("year", "net").row(0),
        "median_judged": outside_book(net)["net"].median(), "median_in_book": in_book(net)["net"].median(),
        "slide": {"starts": len(slid), "as_good_as_the_dates": sum(v >= slid[0] for v in slid.values()),
                  "the_dates_held_n_bars": slid[0], "the_dated_trades": dated, "beat_the_dated_trades": sum(v > dated for v in slid.values()),
                  "shifts_as_good": sorted(k for k, v in slid.items() if v >= slid[0]),
                  "best_shift": max(slid, key=slid.get)}}
    for name, value in result.items():
        if isinstance(value, dict) and "cases" in value:
            show(name, value)
        elif isinstance(value, dict) and "bars" in value:
            show(f"{name} ({value['bars']} bars)", value["outside the author's years"])
            show("  in the author's years", value["the author's years"])
            print(f"  ordinary shorts as long that made money: {value['ordinary shorts that made money']:.0%}")
            for period, s in value["by period"].items():
                show(f"  {period}", s)
        else:
            print(f"{name}: {value}")
    if "--live" in argv:
        (HERE / "checks.json").write_text(json.dumps(result, indent=2, default=float), encoding="utf-8")
        print("Wrote checks.json.")
    else:
        print("Would write checks.json. Add --live.")


if __name__ == "__main__":
    main(sys.argv[1:])
