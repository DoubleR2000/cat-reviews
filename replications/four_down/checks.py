"""What the I-033 page reports beside the verdict. None of it is judged.

    python checks.py          # prints everything, writes nothing
    python checks.py --live   # also writes checks.json

For each reading, on the trades from 2004 unless it says otherwise:
- one case a day: SPY and QQQ often signal together, so each day's trades are averaged before the t is worked out.
- the same edge with the days of one month allowed to move together, and against ordinary days without the signal days.
- a run of signals held through, with one round trip of costs.
- the edge without the best one and two trades, and how much of the total the best ones make.
- the round-trip cost at which the edge is gone, and how often a rise or fall under 0.1% decided the signal.
- other fills: the next open in and out, the next open to that day's close, and the worst price of each day.
- dividends: signals and returns on prices with every dividend added back, and how many signals had an ex-dividend day.
- the calmer and the more volatile half of the days, and signal days with more or less volume than usual.
- by period, in the last three years, and at the fifth down close of a run or later.
- what a trader would have had: days held, growth, worst fall, beside holding the fund.
"""
import json
import sys
from datetime import date

import numpy as np
import polars as pl

from rules import FOUR_OR_MORE, FOURTH_ONLY, READINGS, every_day
from run import BOOK_END, COST, DATA, ETFS, HERE, after_book, against_any_day, both_etfs, load, need, show, summary

import perf  # noqa: E402  run.py puts tools/ on the path
from prices import total_return  # noqa: E402

A_WHISKER = 0.001                                # a last day decided by less than this
VOL_DAYS = 20
PERIODS = ((2004, 2009), (2010, 2019), (2020, 2026))
RECENT = (2024, 2026)
BIG_DAY = date(2025, 4, 8)
FILLS = ("next open to the open after", "next open to that day's close", "the day's high to the next day's low")


def one_case_a_day(days, reading):
    """Welch's edge and t with the funds' trades of one day averaged into one, and so are all their ordinary days."""
    daily = lambda d: d.group_by("entry").agg(pl.col("ret").mean())["ret"].to_numpy()  # noqa: E731
    return summary(daily(days.filter(reading)) - COST, daily(days))


def grouped_t(days, reading, group):
    """The same edge, its standard error allowing the days of one group (a day, a month) to move together."""
    x = days.with_columns(picked=pl.col(reading), group=pl.col("entry").dt.strftime(group))
    bought, ordinary = x.filter("picked")["ret"].mean(), x["ret"].mean()
    pull = pl.when("picked").then((pl.col("ret") - bought) / x["picked"].sum()).otherwise(0.0) - (pl.col("ret") - ordinary) / x.height
    se = float(np.sqrt((x.group_by("group").agg(pull.sum().alias("pull"))["pull"] ** 2).sum()))
    edge = bought - COST - ordinary
    return {"edge": edge, "t": edge / se, "edge_low": edge - 1.96 * se, "edge_high": edge + 1.96 * se}


def held_through(days, reading):
    """The reading's edge when a run of signals is one holding: bought once, sold once, so the cost falls on its first and last day."""
    x = days.sort("market", "entry").with_columns(first=~pl.col(reading).shift(1).over("market").fill_null(False),
                                                  last=~pl.col(reading).shift(-1).over("market").fill_null(False)).filter(reading)
    halves_paid = x["first"].cast(pl.Float64) + x["last"].cast(pl.Float64)
    s = summary((x["ret"] - halves_paid * COST / 2).to_numpy(), days["ret"].to_numpy())
    trips = float(halves_paid.sum() / 2)
    return s | {"round_trips": trips, "cost_that_ends_the_edge": (x["ret"].mean() - days["ret"].mean()) * x.height / trips}


def without_best(days, reading, n):
    """The edge once the reading's n best trades are left out. The baseline keeps every day."""
    kept = days.filter(reading).sort("ret").head(-n)
    return summary(kept["ret"].to_numpy() - COST, days["ret"].to_numpy())


def share_of_best(days, reading, n):
    """What the n best trades make, and all of them together: log returns after costs, which add up."""
    logs = np.sort(np.log1p(days.filter(reading)["ret"].to_numpy() - COST))
    return {"best": float(logs[-n:].sum()), "all": float(logs.sum())}


def close_calls(bars):
    """Signals of `fourth_only` decided by a fall under a tenth of a percent, and days that missed one by as little."""
    fell = near = 0
    for d in bars.values():
        move = pl.col("close") / pl.col("close").shift(1) - 1
        three = pl.all_horizontal([(move < 0).shift(k) for k in (1, 2, 3)]) & (move.shift(4) >= 0)
        x = d.with_columns(move=move, three=three).filter(pl.col("three") & (pl.col("date") > BOOK_END) & (pl.col("date") < d["date"][-1]))
        fell += x.filter(pl.col("move").is_between(-A_WHISKER, 0, closed="none")).height
        near += x.filter(pl.col("move").is_between(0, A_WHISKER, closed="left")).height
    return {"signals_that_fell_by_less": fell, "days_that_missed_by_less": near}


def other_fill(bars, fill):
    """Every day filled another way. The signals don't change: only what the trade, and the ordinary day, make."""
    o, h, low, c = (pl.col(p) for p in ("open", "high", "low", "close"))
    ret = {FILLS[0]: o.shift(-2) / o.shift(-1), FILLS[1]: c.shift(-1) / o.shift(-1), FILLS[2]: low.shift(-1) / h}[fill] - 1
    frames = [every_day(d).drop("ret").join(d.sort("date").select(entry="date", ret=ret), on="entry").filter(pl.col("ret").is_not_null())
              for d in bars.values()]
    return after_book(pl.concat(frames))


def dividends(name):
    d = pl.read_csv(need(DATA / "dividends" / f"{name}.csv"), try_parse_dates=True).filter(pl.col("type") == "div")
    return d.select(date=pl.col("ex_date").cast(pl.Date), div="value")


def with_an_ex_day(bars, paid, reading):
    """How many of each fund's signals from 2004 have an ex-dividend day among their last four days, and how many days in all do."""
    out = {}
    for name, d in bars.items():
        x = every_day(d.sort("date").with_columns(ex=pl.any_horizontal([pl.col("date").is_in(paid[name]["date"].implode()).shift(k) for k in range(4)])))
        x = after_book(x)
        out[name] = {"signals": x.filter(reading).height, "with_one": x.filter(pl.col(reading) & pl.col("ex")).height, "of_any_day": x["ex"].mean()}
    return out


def conditions(bars):
    """Every day, with its fund's 20-day volatility and that day's volume against its own 20-day average."""
    move = pl.col("close") / pl.col("close").shift(1) - 1
    return after_book(pl.concat([every_day(d.sort("date").with_columns(
        vol=move.rolling_std(VOL_DAYS), busy=pl.col("volume") / pl.col("volume").cast(pl.Float64).rolling_mean(VOL_DAYS))) for d in bars.values()]))


def halves(days, reading):
    """The trades split at a level of the ordinary days, each half against the ordinary days of the same half. Each fund is cut at
    its own middle volatility: at one level for both, the volatile half would mostly be QQQ."""
    mid = pl.col("vol").median().over("market")
    return {"calm": against_any_day(days.filter(pl.col("vol") <= mid), reading), "volatile": against_any_day(days.filter(pl.col("vol") > mid), reading),
            "volume above its average": against_any_day(days.filter(pl.col("busy") > 1), reading),
            "volume below its average": against_any_day(days.filter(pl.col("busy") <= 1), reading)}


def as_a_portfolio(days, name, reading):
    """All the money in the fund on the days the rule holds it, in cash without interest on the others; and the fund itself."""
    d = days.filter(pl.col("market") == name)
    rule = d.select(date="exit", ret=pl.when(reading).then(pl.col("ret") - COST).otherwise(0.0), invested=pl.col(reading).cast(pl.Float64))
    held = d.select(date="exit", ret="ret", invested=pl.lit(1.0))
    return {"rule": perf.stats(rule), "held": perf.stats(held), "days": d.height, "days_held": d.filter(reading).height}


def for_reading(reading, bars, days, adjusted, paid):
    from_2004 = after_book(days)
    picked = from_2004.filter(reading)
    net = picked["ret"].to_numpy() - COST
    spy, qqq = (picked.filter(pl.col("market") == m)["ret"].to_numpy() for m in ETFS)
    spy_quiet = picked.filter((pl.col("market") == "SPY") & (pl.col("entry") != BIG_DAY))["ret"].to_numpy()
    years = pl.col("entry").dt.year()
    recent = from_2004.filter(years.is_between(*RECENT))
    usual = conditions(bars)
    s = against_any_day(from_2004, reading)
    per_year = picked.group_by(years).len()["len"]
    return {
        "one case a day": one_case_a_day(from_2004, reading), "book years, one case a day": one_case_a_day(days.filter(pl.col("entry") <= BOOK_END), reading),
        "same month counted together": grouped_t(from_2004, reading, "%Y%m"), "same day counted together": grouped_t(from_2004, reading, "%Y%m%d"),
        "ordinary days without the signals": summary(net, from_2004.filter(~pl.col(reading))["ret"].to_numpy()), "held through a run": held_through(from_2004, reading),
        "days_with_a_trade": picked["entry"].n_unique(), "days_with_two": picked.height - picked["entry"].n_unique(),
        "without the best": without_best(from_2004, reading, 1), "without the best two": without_best(from_2004, reading, 2),
        "without the best five": without_best(from_2004, reading, 5),
        "best trades": [(r["market"], str(r["entry"]), r["ret"] - COST) for r in picked.sort("ret", descending=True).head(5).iter_rows(named=True)],
        "worst trades": [(r["market"], str(r["entry"]), r["ret"] - COST) for r in picked.sort("ret").head(5).iter_rows(named=True)],
        "share": {str(n): share_of_best(from_2004, reading, n) for n in (1, 3, 5, 10)},
        "median_trade": float(np.median(net)), "trade stats": perf.trade_stats(net),
        "cost_that_ends_the_edge": s["edge"] + COST, "cost of 0.10%": against_any_day(from_2004, reading, 0.001),
        "fills": {f: against_any_day(other_fill(bars, f), reading) for f in FILLS},
        "dividends added back": against_any_day(after_book(both_etfs(adjusted)), reading), "ex_days": with_an_ex_day(bars, paid, reading),
        "dividends added back, without the best": without_best(after_book(both_etfs(adjusted)), reading, 1),
        "dividends added back, by fund": {m: against_any_day(after_book(every_day(adjusted[m])), reading) for m in ETFS},
        "halves": halves(usual, reading),
        "by period": {f"{a}-{b}": against_any_day(from_2004.filter(years.is_between(a, b)), reading) for a, b in PERIODS},
        "last three years": against_any_day(recent, reading), "last three years without the best": without_best(recent, reading, 1),
        "SPY less QQQ": summary(spy, qqq), "SPY less QQQ, without 8 April 2025": summary(spy_quiet, qqq),
        "trades_a_year": picked.height / ((days["exit"].max() - BOOK_END).days / 365.25), "fewest_in_a_year": int(per_year.min()), "most_in_a_year": int(per_year.max()),
        "portfolio": {m: as_a_portfolio(from_2004, m, reading) for m in ETFS},
        "portfolio, book years": {m: as_a_portfolio(days.filter(pl.col("entry") <= BOOK_END), m, reading) for m in ETFS}}


def main(argv):
    bars = {m: load(m) for m in ETFS}
    paid = {m: dividends(m) for m in ETFS}
    adjusted = {m: total_return(d, paid[m]) for m, d in bars.items()}
    days = both_etfs(bars)
    result = {r: for_reading(r, bars, days, adjusted, paid) for r in READINGS}
    later = after_book(days).with_columns(later=pl.col(FOUR_OR_MORE) & ~pl.col(FOURTH_ONLY))
    result["the fifth down close or later"] = against_any_day(later, "later")
    result["the fifth or later, one case a day"] = one_case_a_day(later, "later")
    crash = pl.col("entry").dt.strftime("%Y%m") == "200810"
    result["the fifth or later, without October 2008's trades"] = summary(later.filter(pl.col("later") & ~crash)["ret"].to_numpy() - COST, later["ret"].to_numpy())
    result["close calls"] = close_calls(bars)
    wide = after_book(days).pivot(on="market", index="entry", values="ret").drop_nulls()
    result["SPY and QQQ move together"] = float(np.corrcoef(wide["SPY"], wide["QQQ"])[0, 1])
    result["growth with dividends"] = {m: after_book(every_day(adjusted[m])).select((1 + pl.col("ret")).product()).item() for m in ETFS}
    _print("", result)
    if "--live" in argv:
        (HERE / "checks.json").write_text(json.dumps(result, indent=2, default=float), encoding="utf-8")
        print("Wrote checks.json.")
    else:
        print("Would write checks.json. Add --live.")


def _print(name, value):
    if isinstance(value, dict) and "cases" in value:
        show(name[-42:], value)
    elif isinstance(value, dict):
        for k, v in value.items():
            _print(f"{name} / {k}" if name else k, v)
    else:
        print(f"{name}: {value:.5f}" if isinstance(value, float) else f"{name}: {value}")


if __name__ == "__main__":
    main(sys.argv[1:])
