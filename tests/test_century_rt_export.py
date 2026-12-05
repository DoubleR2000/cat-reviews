"""The RealTest export: returns become a 1,000-based index with equal OHLC; T-bill as annual %."""
import numpy as np
import pytest

import rt_export


def test_index_compounds_and_skips_days_without_data():
    rows = rt_export.index_rows([19260701, 19260702, 19260703], np.array([np.nan, 0.10, -0.50]))
    assert [d for d, _ in rows] == ["1926-07-02", "1926-07-03"]
    assert [p for _, p in rows] == pytest.approx([1100.0, 550.0])


def test_price_csv_has_equal_ohlc():
    line = rt_export.price_csv([("1926-07-02", 1100.0)]).splitlines()[1].split(",")
    assert line[0] == "1926-07-02" and len(set(line[1:5])) == 1 and float(line[4]) == 1100.0


def test_tbill_accrues_the_french_daily_rate_over_calendar_days():
    """RealTest credits day t with the PREVIOUS bar's annual % x calendar days since / 365.25
    (measured: 1926-07-06 got 3 days at 07-02's rate), so each row carries the next day's rate."""
    rows = rt_export.rate_rows([19260701, 19260702, 19260706], np.array([0.0001, 0.0003, 0.0002]))
    credited = [prev / 100 * days / 365.25 for (_, prev), days in zip(rows[:-1], [1, 4])]
    assert credited == pytest.approx([0.0003, 0.0002])


def test_a_zero_tbill_day_stays_positive():
    """RealTest skips a 0 rate and keeps charging the last one (measured in 1943), so floor it."""
    (_, rate), = rt_export.rate_rows([19430326], np.array([0.0]))
    assert 0 < rate < 1e-5


def test_export_refuses_inside_tests():
    with pytest.raises(RuntimeError, match="tests"):
        rt_export.main(["--live"])
