"""Table 1 statistics on series whose answer is known by hand."""
import numpy as np
import pytest

import stats


def test_max_drawdown():
    r = np.array([0.10, -0.50, 0.20, 1.0])      # 1.1 -> 0.55 -> 0.66 -> 1.32
    assert stats.max_drawdown(r) == pytest.approx(0.5)


def test_irr_over_calendar_years():
    dates = np.array([20000101, 20010101, 20020101])
    r = np.array([0.0, 0.10, 0.10])               # 1.21 over two years
    assert stats.irr(r, dates) == pytest.approx(0.10, abs=1e-3)


def test_period_returns_compound_within_each_month():
    r = np.array([0.10, 0.10, -0.50])
    keys = np.array([200001, 200001, 200002])
    np.testing.assert_allclose(stats.period_returns(r, keys), [0.21, -0.5])


def test_beta_and_alpha_recovered():
    rng = np.random.default_rng(0)
    mkt = rng.normal(0.0004, 0.01, 20000)
    rf = np.full(20000, 0.0001)
    r = rf + 0.0002 + 0.5 * (mkt - rf) + rng.normal(0, 0.002, 20000)
    alpha, alpha_t, beta, _ = stats.alpha_beta(r, mkt, rf)
    assert beta == pytest.approx(0.5, abs=0.01)
    assert alpha == pytest.approx(0.0002 * 252, abs=0.01) and alpha_t > 5
