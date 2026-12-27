"""What the I-039 page reports beside the verdict. None of it is judged.

    python checks.py          # prints everything, writes nothing
    python checks.py --live   # also writes checks.json

- ranges: the daily high-low range over the daily move, year by year (it drops for good in 1982).
- the judged years cut at 1982, without the worst months, and against the other months only.
- when each outside month was already outside, and how often one comes before and after 1982.
- the chance of finding an edge as big as the book's gap.
- growth: every trade compounded, the judged ones alone, and the index held.
- SPY, the fund the book used: the same rule on its own highs and lows, filled at the close or at the next open.
"""
import json
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import polars as pl

from rules import cases, months, whole_months
from run import BOOK, COST, TRADEABLE_T, POWER_Z, against_any_month, in_years, load, outside_book

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from prices import need  # noqa: E402

SPY = HERE.parents[1] / "data" / "rt" / "index_2026-12-05" / "SPY.csv"
FIRST_CLEAN_YEAR = 1982
TODAY = 9999
BOOK_GAP = 0.022 - 0.008            # the book: about +2.2% a month against +0.8% for any month


def range_over_move(daily):
    """Mean high-low range over mean absolute close-to-close move, for each year."""
    move = (pl.col("close") / pl.col("close").shift(1) - 1).abs()
    spread = (pl.col("high") - pl.col("low")) / pl.col("close")
    return (daily.sort("date").with_columns(move=move, spread=spread).group_by(year=pl.col("date").dt.year())
            .agg(ratio=pl.col("spread").mean() / pl.col("move").mean()).sort("year"))


def without_worst(trades, n):
    return trades.sort("net").tail(trades.height - n)["net"].mean()


def back_to_back(trades):
    """Outside months whose next month is outside too."""
    return trades.filter(pl.col("date").dt.offset_by("1mo").is_in(trades["date"].implode())).height


def days_left_when_known(daily):
    """For each outside month, the trading days still to come once both the prior high and the prior low were passed."""
    prior = months(daily).select(date=pl.col("date").dt.offset_by("1mo"), prior_high="high", prior_low="low")
    return (daily.sort("date").with_columns(day="date", date=pl.col("date").dt.truncate("1mo")).join(prior, on="date")
            .with_columns(known=((pl.col("high").cum_max() > pl.col("prior_high"))
                                 & (pl.col("low").cum_min() < pl.col("prior_low"))).over("date", order_by="day"))
            .group_by("date").agg(left=pl.col("known").sum().cast(pl.Int64) - 1).filter(pl.col("left") >= 0).sort("date"))


def chance_of_finding(edge, s):
    """How often a true edge of this size gives t of TRADEABLE_T or more, with the test's standard error."""
    return 1 - NormalDist().cdf(TRADEABLE_T - edge / (s["smallest_detectable"] / (TRADEABLE_T + POWER_Z)))


def month_to_month(monthly):
    """Correlation between one month's value and the next: the t takes the months as independent."""
    return pl.DataFrame({"now": monthly, "before": monthly.shift(1)}).select(pl.corr("now", "before")).item()


def at_next_open(bars):
    """The month bars, with next_ret from the open after the signal to the open a month later."""
    return bars.with_columns(next_ret=pl.col("open").shift(-2) / pl.col("open").shift(-1) - 1)


def index_checks(daily):
    bars = months(daily)
    trades = cases(bars, COST)
    judged, judged_bars = outside_book(trades), outside_book(bars)
    left = days_left_when_known(daily).join(trades, on="date", how="semi")["left"]
    early = lambda b: in_years(b, 0, FIRST_CLEAN_YEAR - 1).height
    grow = lambda t: float(np.prod(1 + t["net"].to_numpy()))
    worst = judged.sort("net").row(0, named=True)
    return {"range_over_move": {str(y): r for y, r in range_over_move(daily).iter_rows()},
            "judged to 1981": against_any_month(in_years(judged, 0, FIRST_CLEAN_YEAR - 1), in_years(judged_bars, 0, FIRST_CLEAN_YEAR - 1)),
            "judged from 1982": against_any_month(in_years(judged, FIRST_CLEAN_YEAR, TODAY), in_years(judged_bars, FIRST_CLEAN_YEAR, TODAY)),
            "judged against the other months": against_any_month(judged, judged_bars.filter(~pl.col("outside"))),
            "judged_months_to_1981": early(judged_bars), "judged_months_from_1982": judged_bars["next_ret"].count() - early(judged_bars),
            "outside_before_the_last_day": int((left > 0).sum()), "median_days_left_when_outside": left.median(),
            "chance_of_finding_the_book_gap": chance_of_finding(BOOK_GAP, against_any_month(judged, judged_bars)),
            "worst_judged_month": str(worst["date"]), "worst_judged_net": worst["net"],
            "judged_mean_without_worst": without_worst(judged, 1), "judged_mean_without_worst_two": without_worst(judged, 2),
            "judged_mean_before_costs": judged["next_ret"].mean(), "growth_every_trade": grow(trades),
            "growth_same_months_ordinary": (1 + judged_bars["next_ret"].mean()) ** trades.height,
            "growth_judged": grow(judged), "growth_held": bars["close"][-1] / bars["close"][0], "held_from": str(bars["date"][0]),
            "trades": trades.height, "share_of_months_held": trades.height / bars.height,
            "back_to_back": back_to_back(trades), "month_to_month_return": month_to_month(bars["next_ret"]), "month_to_month_size": month_to_month(bars["next_ret"].abs()),
            "every year": against_any_month(trades, bars), "last_outside_month": str(trades["date"][-1])}


def spy_checks(spy, index):
    bars, index_bars = months(whole_months(spy)), months(index)
    shared = lambda b: set(cases(b, COST).filter(pl.col("date").is_between(bars["date"][0], bars["date"][-2]))["date"])
    since = lambda days: {d for d in days if d.year > BOOK[1]}
    result = {"first_month": str(bars["date"][0]), "last_month": str(bars["date"][-1]), "last_price": str(spy["date"].max()),
              "last_outside_month": str(cases(bars, COST)["date"][-1]),
              "outside_in_either_after_book": len(since(shared(bars) | shared(index_bars))),
              "outside_in_one_only_after_book": len(since(shared(bars) ^ shared(index_bars))),
              "outside_in_one_only_in_book": len((shared(bars) ^ shared(index_bars)) - since(shared(bars) ^ shared(index_bars)))}
    for fill, b in (("at the close", bars), ("at the next open", at_next_open(bars))):
        t = cases(b, COST)
        result[f"book years, {fill}"] = against_any_month(in_years(t, *BOOK), in_years(b, *BOOK))
        result[f"after the book, {fill}"] = against_any_month(in_years(t, BOOK[1] + 1, TODAY), in_years(b, BOOK[1] + 1, TODAY))
    return result


def show(name, value, indent=""):
    if isinstance(value, dict) and "cases" in value:
        print(f"{indent}{name:34} cases {value['cases']:3}  trade {value['trade_mean']:+.2%}  any month "
              f"{value['all_months_mean']:+.2%}  edge {value['edge']:+.2%}  t {value['welch_t']:+.2f}")
    elif isinstance(value, dict):
        print(f"{indent}{name}:")
        for k, v in value.items():
            show(k, v, indent + "  ")
    else:
        print(f"{indent}{name}: {value:.4f}" if isinstance(value, float) else f"{indent}{name}: {value}")


def main(argv):
    index = load()
    spy = pl.read_csv(need(SPY), try_parse_dates=True).rename(str.lower).select(pl.col("date").cast(pl.Date), "open", "high", "low", "close")
    result = {"index": index_checks(index), "spy": spy_checks(spy, index)}
    show("I-039 checks", result)
    if "--live" in argv:
        (HERE / "checks.json").write_text(json.dumps(result, indent=2, default=float), encoding="utf-8")
        print("Wrote checks.json.")
    else:
        print("Would write checks.json. Add --live.")


if __name__ == "__main__":
    main(sys.argv[1:])
