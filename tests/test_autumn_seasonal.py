"""I-037: the autumn window's rule, its judge, the figures beside the verdict and the two-engine comparison, on made-up prices."""
import importlib.util
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "autumn_seasonal"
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


def weekdays(first, last, closed=()):
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    days = [d for d in days if d.weekday() < 5 and not any(a <= d <= b for a, b in closed)]
    return pl.DataFrame({"date": days, "close": [100.0 + i for i in range(len(days))]})


def autumn(study, d):
    return [(str(r["entry"]), str(r["exit"])) for r in study["rules"].window_trades(d, *study["rules"].AUTUMN).iter_rows(named=True)]


def test_the_window_steps_over_weekends_and_holds_from_close_to_close(study):
    d = weekdays(date(2023, 8, 1), date(2023, 11, 30))                    # 16 September 2023 is a Saturday
    t = study["rules"].window_trades(d, *study["rules"].AUTUMN).row(0, named=True)
    at = dict(d.iter_rows())
    assert (t["entry"], t["exit"], t["bars"]) == (date(2023, 9, 15), date(2023, 10, 9), 16)
    assert t["ret"] == pytest.approx(at[date(2023, 10, 9)] / at[date(2023, 9, 15)] - 1)


@pytest.mark.parametrize("first, last, closed, kept", [
    (date(2001, 8, 1), date(2001, 12, 1), [(date(2001, 9, 11), date(2001, 9, 14))], [("2001-09-10", "2001-10-09")]),
    (date(1968, 8, 1), date(1968, 12, 1), [(date(1968, 10, 9), date(1968, 10, 9))], [("1968-09-13", "1968-10-08")]),
    (date(2003, 9, 22), date(2003, 12, 1), [], []),                        # starts inside the window
    (date(2025, 6, 1), date(2025, 9, 30), [], []),                         # ends inside it
    (date(2025, 6, 1), date(2025, 10, 6), [], []),                         # ends three days before the exit
    (date(2016, 6, 1), date(2016, 10, 7), [], [("2016-09-15", "2016-10-07")]),   # a Friday; the 9th is a Sunday
    (date(2010, 6, 1), date(2010, 12, 1), [(date(2010, 10, 1), date(2010, 10, 9))], []),   # no price near the exit
    (date(2012, 6, 1), date(2012, 12, 1), [(date(2012, 9, 5), date(2012, 9, 18))], []),    # ... nor near the entry
    (date(2013, 6, 1), date(2013, 12, 1), [(date(2013, 9, 20), date(2013, 9, 27))], [("2013-09-13", "2013-10-09")])])
def test_a_window_counts_only_when_both_its_ends_are_there(study, first, last, closed, kept):
    assert autumn(study, weekdays(first, last, closed)) == kept


def test_no_trade_uses_a_later_price(study):
    d = weekdays(date(2018, 1, 1), date(2022, 12, 30))
    cut = d.filter(pl.col("date") <= date(2021, 3, 1))
    assert autumn(study, cut) == [t for t in autumn(study, d) if t[1] <= "2021-03-01"]


def test_the_baseline_leaves_out_the_trades_own_days_and_has_their_length(study):
    d = weekdays(date(2018, 1, 1), date(2020, 12, 31))
    trades = study["rules"].window_trades(d, *study["rules"].AUTUMN)
    base, n = study["rules"].ordinary_windows(d, trades)
    assert n == int(trades["bars"].median()) and base.height == d.height - n - trades.height
    assert not set(base["date"]) & set(trades["entry"])


def test_the_judge(study):
    s = study["run"].summary(np.array([0.01, 0.03]), np.array([0.0, 0.01, 0.02]))
    se = np.sqrt(0.0002 / 2 + 0.0001 / 3)
    assert (s["edge"], s["welch_t"], s["smallest_detectable"]) == pytest.approx((0.01, 0.01 / se, 2.84 * se))
    judge = lambda **k: study["run"].verdict({"cases": 46, "edge": 0.02, "welch_t": 2.5} | k)  # noqa: E731
    assert [judge(), judge(welch_t=1.9), judge(edge=0.0), judge(cases=29)] == ["Tradeable", "Marginal", "Avoid", "too few trades"]


def test_a_short_earns_the_fall_less_costs(study):
    assert study["run"].short(pl.DataFrame({"ret": [-0.10, 0.10]})).tolist() == pytest.approx([0.0995, -0.1005])


def test_the_year_end_baseline_stops_with_the_last_finished_window(study):
    d = weekdays(date(2021, 1, 1), date(2024, 12, 4))
    held, s, n = study["run"].year_end(d)
    assert held["year"].to_list() == [2021, 2022, 2023] and s["cases"] == 3
    every = study["rules"].rolling(d, n).filter(~pl.col("date").is_in(held["entry"].to_list()))
    assert s["baseline_mean"] == pytest.approx(every.filter(pl.col("date") < date(2024, 1, 1))["ret"].mean())


def test_the_expiry_week(study):
    assert [str(study["checks"].third_friday(y)) for y in (2006, 2023, 2024)] == ["2006-09-15", "2023-09-15", "2024-09-20"]
    w = study["checks"].expiry_week(weekdays(date(2024, 8, 1), date(2024, 10, 31))).row(0, named=True)
    assert (w["entry"], w["exit"], w["bars"]) == (date(2024, 9, 20), date(2024, 9, 27), 5)


def test_a_day_late_and_the_slide(study):
    d = weekdays(date(2018, 1, 1), date(2021, 12, 31))
    trades = study["rules"].window_trades(d, *study["rules"].AUTUMN)
    at, days = dict(d.iter_rows()), d["date"].to_list()
    late = study["checks"].a_day_late(d, trades)["ret"][0]
    after = lambda day: at[days[days.index(day) + 1]]  # noqa: E731
    assert late == pytest.approx(after(trades["exit"][0]) / after(trades["entry"][0]) - 1)
    slid = study["checks"].slide(d, trades, 5)
    own = trades.filter(pl.col("year") <= 2020)["entry"]
    assert slid[0] == pytest.approx(-np.mean([at[days[days.index(e) + 5]] / at[e] - 1 for e in own])) and len(slid) == 180


def engines(**change):
    py = pl.DataFrame({"entry": [date(2020, 9, 15)], "exit": [date(2020, 10, 9)], "ret": [0.02], "net": [-0.0205]})
    rt = {"DateIn": date(2020, 9, 15), "DateOut": date(2020, 10, 9), "PriceIn": 100.0, "PriceOut": 102.0, "PctGain": "-2.05%",
          "Side": "Short", "Reason": "exit rule"} | change
    return py, pl.DataFrame({k: [v] for k, v in rt.items()})


@pytest.mark.parametrize("change, kinds", [
    ({}, []), ({"PriceOut": 102.02}, ["return before costs"]), ({"PctGain": "-2.00%"}, ["return after costs"]), ({"Side": "Long"}, ["side"]),
    ({"DateOut": date(2020, 10, 8)}, ["exit day"]), ({"DateIn": date(2020, 9, 14)}, ["in one engine only"]),
    ({"Reason": "end of test"}, ["in one engine only"])])
def test_each_kind_of_disagreement_is_found(study, change, kinds):
    _, found = study["compare"].disagreements(*engines(**change), -1)
    assert [k for k, rows in found.items() if rows.height] == kinds
