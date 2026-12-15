"""I-063 Santa Claus rally: window dates, closed-day removal and the span-matched baseline, on synthetic bars."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import polars as pl
import pytest

# Loaded by path under its own name: other replications also have a `rules` module.
_spec = importlib.util.spec_from_file_location(
    "santa_rules", Path(__file__).resolve().parents[1] / "replications" / "santa_rally" / "rules.py")
rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rules)


def calendar(start, end, weekend=(5, 6), closed=()):
    """Daily bars on every day except the weekend (Python weekday numbers) and the closed dates; close = 100 + n."""
    days, d = [], date.fromisoformat(start)
    while d <= date.fromisoformat(end):
        if d.weekday() not in weekend and d.isoformat() not in closed:
            days.append(d)
        d += timedelta(days=1)
    return pl.DataFrame({"date": days, "open": [100.0 + i for i in range(len(days))],
                         "close": [100.0 + i for i in range(len(days))]})


def test_hirsch_window_is_sixth_last_close_to_second_january_close():
    d = calendar("2021-12-01", "2022-01-31", closed=("2021-12-24", "2021-12-31"))  # NYSE-like: Christmas Eve, NYE shut
    w = rules.hirsch_windows(d)
    assert w.height == 1
    row = w.row(0, named=True)
    # Trading days at the end of 2021 (Mon-Fri, minus 24 and 31 Dec): ... 22, 23, 27, 28, 29, 30 -> 6th-last is 22 Dec
    assert row["entry"] == date(2021, 12, 22)
    assert row["exit"] == date(2022, 1, 4)          # 3 Jan (Mon) is the 1st, 4 Jan the 2nd
    assert row["bars"] == 7
    assert row["span"] == 13


def test_year_end_on_a_weekend_still_counts_trading_days():
    d = calendar("2022-12-01", "2023-01-31", closed=("2022-12-26", "2023-01-02"))  # 31 Dec 2022 is a Saturday
    row = rules.hirsch_windows(d).row(0, named=True)
    assert row["entry"] == date(2022, 12, 22)       # 22, 23, 27, 28, 29, 30 are the last six
    assert row["exit"] == date(2023, 1, 4)


def test_friday_saturday_weekend_uses_the_market_own_days():
    # Sunday-Thursday market (Gulf, before 2022): weekday 4 = Fri, 5 = Sat are shut
    d = calendar("2019-12-01", "2020-01-31", weekend=(4, 5))
    row = rules.hirsch_windows(d).row(0, named=True)
    # Last days of 2019 Sun-Thu: 24 (Tue), 25 (Wed), 26 (Thu), 29 (Sun), 30 (Mon), 31 (Tue) -> 6th-last is 24 Dec
    assert row["entry"] == date(2019, 12, 24)
    assert row["exit"] == date(2020, 1, 2)          # 1 Jan (Wed) is the 1st trading day, 2 Jan the 2nd


def test_a_year_without_its_january_is_skipped():
    d = calendar("2021-11-01", "2021-12-31")
    assert rules.hirsch_windows(d).height == 0


def test_closed_days_are_rows_with_an_unchanged_close():
    d = calendar("2021-12-20", "2021-12-31")
    stale = d.with_columns(close=pl.when(pl.col("date") == date(2021, 12, 24)).then(pl.col("close").shift(1))
                           .otherwise(pl.col("close")))
    kept = rules.drop_closed_days(stale)
    assert date(2021, 12, 24) not in kept["date"].to_list()
    assert kept.height == d.height - 1


def test_danw_window_is_first_day_on_or_after_24_dec_to_first_on_or_after_5_jan():
    d = calendar("2021-12-01", "2022-01-31", closed=("2021-12-24",))
    row = rules.dated_windows(d, start=(12, 24), end=(1, 5)).row(0, named=True)
    assert row["entry"] == date(2021, 12, 27)       # 24 Dec shut, 25-26 weekend
    assert row["exit"] == date(2022, 1, 5)


def test_span_baseline_is_the_mean_7_bar_return_per_calendar_day():
    d = pl.DataFrame({"date": [date(2021, 1, 1) + timedelta(days=i) for i in range(30)],
                      "close": [100.0 * 1.001 ** i for i in range(30)]})
    per_day = rules.per_calendar_day(d)
    # Every 7-bar window spans 7 calendar days and returns 1.001^7 - 1
    assert per_day == pytest.approx((1.001 ** 7 - 1) / 7)


def test_yearly_edge_pools_countries_within_a_year():
    w = pl.DataFrame({"market": ["A", "B", "A"], "year": [2020, 2020, 2021], "edge": [0.01, 0.03, -0.02]})
    yearly = rules.yearly_edges(w, min_markets=1)
    assert yearly.sort("year")["edge"].to_list() == pytest.approx([0.02, -0.02])
    assert rules.yearly_edges(w, min_markets=2)["year"].to_list() == [2020]


def test_futures_contract_is_the_nearest_delivering_25_days_after_exit():
    months = [date(2022, 1, 1), date(2022, 2, 1), date(2022, 3, 1), date(2022, 6, 1)]
    assert rules.contract_for(date(2022, 1, 4), months) == date(2022, 2, 1)     # Feb begins 28 days later
    assert rules.contract_for(date(2022, 1, 8), months) == date(2022, 3, 1)     # Feb only 24 days: too close
    assert rules.contract_for(date(2022, 1, 4), months[2:]) == date(2022, 3, 1)  # quarterly: Jan absent
    assert rules.contract_for(date(2022, 6, 1), months) is None


def test_delivery_month_is_read_from_the_file_name():
    assert rules.delivery_month("ZNH00.csv") == date(2000, 3, 1)
    assert rules.delivery_month("HEF68.csv") == date(1968, 1, 1)
    assert rules.delivery_month("E6Z25.csv") == date(2025, 12, 1)
    assert rules.delivery_month("notes.txt") is None


def test_turn_window_at_31_dec_is_hirsch():
    d = calendar("2020-11-01", "2023-02-28", closed=("2021-12-24", "2022-12-26", "2023-01-02"))
    a, b = rules.turn_windows(d, 12, 31), rules.hirsch_windows(d)
    assert a.select("entry", "exit").rows() == b.select("entry", "exit").rows()


def test_turn_window_at_a_uk_tax_year_end():
    d = calendar("2022-03-01", "2022-04-30")
    row = rules.turn_windows(d, 4, 5).row(0, named=True)
    # 5 Apr 2022 is a Tuesday: the 6th-last trading day up to it is Tue 29 Mar; the 2nd after it is Thu 7 Apr
    assert row["entry"] == date(2022, 3, 29)
    assert row["exit"] == date(2022, 4, 7)
