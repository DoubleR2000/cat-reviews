"""tools/home_figures.py on hand-built data: the average trade (or month) on each side, after costs."""
import sys
from datetime import date, timedelta
from pathlib import Path

import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import home_figures  # noqa: E402


def _closes(first, last, jump_on, jump):
    """A flat market at 100, every calendar day a trading day, that steps up once by `jump`."""
    days = [first + timedelta(d) for d in range((last - first).days + 1)]
    return pl.DataFrame({"date": days, "close": [100.0 * (1 + jump) if d >= jump_on else 100.0 for d in days]})


def test_santa_takes_the_cost_off_both_sides_and_only_the_judged_line():
    sp500 = _closes(date(2000, 12, 1), date(2001, 1, 31), date(2001, 1, 1), 0.02)  # one window, +2%
    trades = pl.DataFrame({"line": ["equities", "equities", "bonds"], "return_before_costs": [0.01, 0.03, 0.90]})
    got = home_figures.santa_figures(sp500, trades)
    assert (got["in_book"], got["after"]) == (pytest.approx(0.019), pytest.approx(0.019))
    assert (got["in_book_trades"], got["after_trades"]) == (1, 2)


def test_santa_leaves_out_the_years_before_the_almanacs_table():
    sp500 = pl.concat([_closes(date(1967, 12, 1), date(1968, 1, 31), date(1968, 1, 1), 0.50),
                       _closes(date(2000, 12, 1), date(2001, 1, 31), date(2001, 1, 1), 0.02)])
    trades = pl.DataFrame({"line": ["equities"], "return_before_costs": [0.01]})
    assert home_figures.santa_figures(sp500, trades)["in_book"] == pytest.approx(0.019)


def test_allocation_averages_compounded_months_split_at_the_books_end():
    daily = pl.DataFrame({"date": [date(2007, 5, 31), date(2014, 12, 30), date(2014, 12, 31), date(2015, 1, 2),
                                   date(2015, 2, 2), date(2026, 12, 1)],
                          "ret": [0.50, 0.10, 0.10, 0.01, 0.03, 0.50]})
    got = home_figures.allocation_figures(daily)
    assert got["in_book"] == pytest.approx(0.21) and got["in_book_months"] == 1
    assert got["after"] == pytest.approx(0.02) and got["after_months"] == 2
