"""I-039 outside month: the rules on synthetic daily prices (no real data)."""
import importlib.util
from datetime import date
from pathlib import Path

import polars as pl
import pytest

# Loaded by path under its own name: century_industry_trends also has a `rules` module on sys.path.
_spec = importlib.util.spec_from_file_location(
    "outside_month_rules", Path(__file__).resolve().parents[1] / "replications" / "outside_month" / "rules.py")
rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rules)


def daily(bars):
    """bars: (yyyy-mm-dd, open, high, low, close)."""
    return pl.DataFrame({"date": [date.fromisoformat(b[0]) for b in bars],
                         "open": [b[1] for b in bars], "high": [b[2] for b in bars],
                         "low": [b[3] for b in bars], "close": [b[4] for b in bars]})


BARS = [
    ("2000-01-03", 100, 105, 95, 100), ("2000-01-20", 100, 104, 96, 101),   # Jan: 105 / 95
    ("2000-02-01", 101, 106, 94, 102), ("2000-02-15", 102, 103, 99, 100),   # Feb: 106 / 94 -> outside
    ("2000-03-01", 100, 104, 96, 103), ("2000-03-20", 103, 105, 97, 110),   # Mar: inside, close 110
    ("2000-04-03", 110, 105, 93, 99),                                        # Apr: high 105 = Mar high -> not outside
    ("2000-05-01", 99, 120, 90, 121),                                        # May: outside (120 > 105, 90 < 93)
    ("2000-06-01", 121, 125, 90, 121),                                       # Jun: low 90 = May low -> not outside, last month
]


def test_month_bars_take_first_open_max_high_min_low_last_close():
    m = rules.months(daily(BARS))
    jan = m.row(0, named=True)
    assert (jan["open"], jan["high"], jan["low"], jan["close"]) == (100, 105, 95, 101)


def test_outside_needs_a_strictly_higher_high_and_lower_low():
    assert rules.months(daily(BARS))["outside"].to_list() == [False, True, False, False, True, False]


def test_next_month_return_is_close_to_close():
    feb = rules.months(daily(BARS)).row(1, named=True)
    assert feb["next_ret"] == pytest.approx(110 / 100 - 1)


def test_cases_are_outside_months_with_a_next_month_net_of_cost():
    cases = rules.cases(rules.months(daily(BARS)), cost=0.001)
    assert cases["date"].to_list() == [date(2000, 2, 1), date(2000, 5, 1)]
    assert cases["net"].to_list() == pytest.approx([0.10 - 0.001, 0.0 - 0.001])
