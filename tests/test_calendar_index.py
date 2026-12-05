"""I-029 month-end panic, I-033 fourth down close, I-037 autumn window: rules on synthetic daily bars."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import polars as pl
import pytest

# Loaded by path under its own name: other replications also have a `rules` module.
_spec = importlib.util.spec_from_file_location(
    "calendar_index_rules", Path(__file__).resolve().parents[1] / "replications" / "calendar_index" / "rules.py")
rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rules)


def bars(rows):
    """rows: (yyyy-mm-dd, open, close)."""
    return pl.DataFrame({"date": [date.fromisoformat(r[0]) for r in rows],
                         "open": [float(r[1]) for r in rows], "close": [float(r[2]) for r in rows]})


def test_month_end_panic_takes_a_last_day_down_at_least_one_percent():
    d = bars([("2020-01-30", 100, 100), ("2020-01-31", 100, 99),       # Jan: -1.0% exactly -> signal
              ("2020-02-03", 99.5, 101), ("2020-02-28", 101, 100.091),  # Feb: -0.9% -> no signal
              ("2020-03-02", 101, 102), ("2020-03-03", 103, 103)])
    t = rules.month_end_panic(d, drop=-0.01, cost=0.0005)
    assert t["date"].to_list() == [date(2020, 1, 31)]
    assert t["ret"][0] == pytest.approx(99.5 / 99 - 1)
    assert t["net"][0] == pytest.approx(99.5 / 99 - 1 - 0.0005)


def test_fourth_down_close_signals_on_the_fourth_only():
    closes = [100, 99, 98, 97, 96, 95, 96]                               # five down closes, then up
    d = bars([(str(date(2020, 1, 1) + timedelta(days=i)), c, c) for i, c in enumerate(closes)])
    t = rules.fourth_down(d, cost=0.0)
    assert t["date"].to_list() == [date(2020, 1, 5)]                     # 4th down close (97 -> 96)
    assert t["ret"][0] == pytest.approx(95 / 96 - 1)


def test_autumn_window_steps_over_weekends():
    days = [date(2023, 9, 1) + timedelta(days=i) for i in range(61)]
    weekdays = [d for d in days if d.weekday() < 5]                       # 16 Sep 2023 is a Saturday
    d = bars([(str(x), 100 + i, 100 + i) for i, x in enumerate(weekdays)])
    w = rules.window_trades(d, start=(9, 16), end=(10, 9))
    assert (w["entry"][0], w["exit"][0]) == (date(2023, 9, 15), date(2023, 10, 9))
    entry_px, exit_px = 100 + weekdays.index(date(2023, 9, 15)), 100 + weekdays.index(date(2023, 10, 9))
    assert w["ret"][0] == pytest.approx(exit_px / entry_px - 1)
    assert w["bars"][0] == weekdays.index(date(2023, 10, 9)) - weekdays.index(date(2023, 9, 15))


def test_rolling_return_over_n_bars():
    d = bars([("2020-01-01", 1, 100), ("2020-01-02", 1, 110), ("2020-01-03", 1, 121)])
    assert rules.rolling(d, 2)["ret"].drop_nulls().to_list() == pytest.approx([0.21])


def test_month_end_panic_includes_a_drop_exactly_at_the_line():
    d = bars([("2020-01-30", 100, 100), ("2020-01-31", 100, 75), ("2020-02-03", 80, 80)])   # -25% exactly
    assert rules.month_end_panic(d, drop=-0.25, cost=0.0)["date"].to_list() == [date(2020, 1, 31)]


def test_autumn_window_enters_the_day_before_a_weekday_16_september():
    days = [date(2022, 9, 1) + timedelta(days=i) for i in range(61)]
    weekdays = [d for d in days if d.weekday() < 5]                       # 16 Sep 2022 is a Friday
    d = bars([(str(x), 100 + i, 100 + i) for i, x in enumerate(weekdays)])
    w = rules.window_trades(d, start=(9, 16), end=(10, 9))
    assert (w["entry"][0], w["exit"][0]) == (date(2022, 9, 15), date(2022, 10, 7))   # 9 Oct 2022 is a Sunday
