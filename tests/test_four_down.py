"""I-033: the two readings of four down closes, the judge, the figures beside the verdict and the two-engine comparison, on made-up prices."""
import importlib.util
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "four_down"
OWN_NAMES = ("rules", "run", "checks", "compare")                # other studies have modules with these names


@pytest.fixture(scope="module")
def study():
    before = {n: sys.modules.pop(n, None) for n in OWN_NAMES}
    sys.path.insert(0, str(STUDY))
    loaded = {}
    for name in OWN_NAMES:
        spec = importlib.util.spec_from_file_location(name, STUDY / f"{name}.py")
        loaded[name] = sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded[name])
    yield loaded
    sys.path.remove(str(STUDY))
    for name, module in before.items():
        sys.modules.pop(name, None)
        if module:
            sys.modules[name] = module


def bars(*closes, first=date(2024, 1, 1)):
    return pl.DataFrame({"date": [first + timedelta(days=i) for i in range(len(closes))], "close": [float(c) for c in closes]})


def bought_on(study, daily, reading):
    return [(t - daily["date"][0]).days for t in study["rules"].trades(daily, reading)["entry"]]


@pytest.mark.parametrize("closes, only, more", [
    ((9, 10, 9, 8, 7, 6, 7), [5], [5]),                     # four falls, then a rise
    ((9, 10, 9, 8, 7, 6, 5, 4, 5), [5], [5, 6, 7]),         # six falls: one trade, or three on days in a row
    ((9, 10, 9, 8, 7, 8, 7), [], []),                       # three falls only
    ((9, 10, 9, 8, 8, 7, 6, 7), [], []),                    # an equal close ends the run
    ((9, 9, 8, 7, 6, 5, 6), [5], [5]),                      # an equal close before it starts one
    ((10, 9, 8, 7, 6, 5, 6), [], [4, 5]),                   # the file opens inside a run: its first day is not seen
    ((9, 10, 9, 8, 7, 6), [], [])])                         # a signal on the last day has no next close yet
def test_which_closes_are_bought(study, closes, only, more):
    d = bars(*closes)
    assert bought_on(study, d, "fourth_only") == only and bought_on(study, d, "four_or_more") == more


def test_a_trade_runs_from_one_close_to_the_next(study):
    t = study["rules"].trades(bars(9, 10, 9, 8, 7, 6, 7.5), "fourth_only").row(0, named=True)
    assert (t["exit"] - t["entry"]).days == 1 and t["ret"] == pytest.approx(0.25)


def falls_and_rises(n=400, seed=33):
    moves = np.random.default_rng(seed).choice([-0.01, -0.005, 0.0, 0.012], n, p=[0.35, 0.25, 0.05, 0.35])
    return bars(*(100 * np.cumprod(1 + moves)))


def test_no_signal_uses_a_later_price(study):
    d = falls_and_rises()
    whole, cut = (study["rules"].signals(x) for x in (d, d.head(250)))
    assert whole.head(250).equals(cut)


def test_the_narrow_reading_is_part_of_the_wide_one(study):
    s = study["rules"].signals(falls_and_rises())
    assert s.filter(pl.col("fourth_only") & ~pl.col("four_or_more")).is_empty() and s["four_or_more"].sum() > s["fourth_only"].sum() > 0


def test_the_baseline_is_every_day_at_no_cost(study):
    days = study["rules"].every_day(falls_and_rises())
    s = study["run"].against_any_day(days, "four_or_more")
    assert s["baseline_mean"] == pytest.approx(days["ret"].mean()) and days.height == 399
    assert s["trade_mean"] == pytest.approx(days.filter("four_or_more")["ret"].mean() - 0.0005)


def test_the_judge(study):
    s = study["run"].summary(np.array([0.01, 0.03]), np.array([0.0, 0.01, 0.02]))
    se = np.sqrt(0.0002 / 2 + 0.0001 / 3)
    assert (s["edge"], s["welch_t"], s["smallest_detectable"]) == pytest.approx((0.01, 0.01 / se, 2.84 * se))
    judge = lambda **k: study["run"].verdict({"cases": 243, "edge": 0.003, "welch_t": 2.5} | k)  # noqa: E731
    assert [judge(), judge(welch_t=1.9), judge(edge=0.0019), judge(edge=0.0), judge(cases=29)] == [
        "Tradeable", "Marginal", "Marginal", "Avoid", "too few trades"]


def test_the_books_years_end_with_2003(study):
    days = study["rules"].every_day(bars(*range(10, 20), first=date(2003, 12, 28)))
    assert study["run"].in_book(days)["entry"].max() == date(2003, 12, 31) and study["run"].after_book(days)["entry"].min() == date(2004, 1, 1)


def two_funds(study):
    return study["run"].both_etfs({m: falls_and_rises(seed=s).with_columns(market=pl.lit(m)) for m, s in (("SPY", 1), ("QQQ", 2))})


def test_one_case_a_day_averages_the_two_funds(study):
    days = two_funds(study)
    one = study["checks"].one_case_a_day(days, "four_or_more")
    picked = days.filter("four_or_more")
    assert one["cases"] == picked["entry"].n_unique() < picked.height
    by_hand = np.mean([part["ret"].mean() for _, part in picked.group_by("entry")]) - 0.0005
    assert one["trade_mean"] == pytest.approx(by_hand)


def test_a_run_held_through_pays_once(study):
    d = bars(9, 10, 9, 8, 7, 6, 5, 4, 5).with_columns(market=pl.lit("SPY"))
    days = study["run"].both_etfs({"SPY": d})
    s = study["checks"].held_through(days, "four_or_more")
    assert s["cases"] == 3 and s["round_trips"] == 1.0
    assert s["trade_mean"] == pytest.approx((5 / 6 + 4 / 5 + 5 / 4 - 3 - 0.0005) / 3)


def test_grouping_days_changes_the_error_and_not_the_edge(study):
    days = two_funds(study)
    plain, day, whole = (study["run"].against_any_day(days, "fourth_only"), *(study["checks"].grouped_t(days, "fourth_only", g) for g in ("%Y%m%d", "%Y%m")))
    assert day["edge"] == pytest.approx(plain["edge"]) == whole["edge"] and day["t"] != whole["t"]
    one = days.filter(pl.col("market") == "SPY")                # one fund, each day its own group: nearly Welch's
    assert study["checks"].grouped_t(one, "fourth_only", "%Y%m%d")["t"] == pytest.approx(study["run"].against_any_day(one, "fourth_only")["welch_t"], rel=0.1)


def test_without_the_best_drops_the_best(study):
    days = two_funds(study)
    rets = np.sort(days.filter("fourth_only")["ret"].to_numpy())
    s = study["checks"].without_best(days, "fourth_only", 2)
    assert s["cases"] == len(rets) - 2 and s["trade_mean"] == pytest.approx(rets[:-2].mean() - 0.0005)


def test_the_other_fills_move_the_trade_and_the_ordinary_day_alike(study):
    d = falls_and_rises(60).with_columns(market=pl.lit("SPY"), open=pl.col("close") * 1.001, high=pl.col("close") * 1.01, low=pl.col("close") * 0.99)
    o, c, h, low = (d[k].to_list() for k in ("open", "close", "high", "low"))
    want = {"next open to the open after": o[2] / o[1], "next open to that day's close": c[1] / o[1],
            "the day's high to the next day's low": low[1] / h[0]}
    for fill, first in want.items():
        assert study["checks"].other_fill({"SPY": d}, fill)["ret"][0] == pytest.approx(first - 1), fill


def test_the_portfolio_earns_only_on_the_days_it_holds(study):
    days = two_funds(study)
    p = study["checks"].as_a_portfolio(days, "SPY", "fourth_only")
    held = days.filter((pl.col("market") == "SPY") & pl.col("fourth_only"))["ret"].to_numpy()
    assert p["days_held"] == len(held) and p["rule"]["growth"] == pytest.approx(np.prod(1 + held - 0.0005))


def engines(**change):
    py = pl.DataFrame({"market": ["SPY"], "entry": [date(2020, 9, 14)], "exit": [date(2020, 9, 15)], "ret": [0.02], "net": [0.0195]})
    rt = {"Symbol": "SPY", "DateIn": date(2020, 9, 14), "DateOut": date(2020, 9, 15), "PriceIn": 100.0, "PriceOut": 102.0, "PctGain": "1.95%",
          "Side": "Long", "Reason": "exit rule"} | change
    return py, pl.DataFrame({k: [v] for k, v in rt.items()})


@pytest.mark.parametrize("change, kinds", [
    ({}, []), ({"PriceOut": 102.02}, ["return before costs"]), ({"PctGain": "2.00%"}, ["return after costs"]), ({"Side": "Short"}, ["side"]),
    ({"DateOut": date(2020, 9, 16)}, ["exit day"]), ({"DateIn": date(2020, 9, 11)}, ["in one engine only"]), ({"Symbol": "QQQ"}, ["in one engine only"]),
    ({"Reason": "end of test"}, ["in one engine only"])])
def test_each_kind_of_disagreement_is_found(study, change, kinds):
    _, found = study["compare"].disagreements(*engines(**change))
    assert [k for k, rows in found.items() if rows.height] == kinds
