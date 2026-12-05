"""The paper's rules (Zarattini & Antonacci, eq. 3-12) on hand-made prices.

Each test names the rule it pins; each was seen red with that rule sabotaged."""
import numpy as np
import pytest

import backtest
import french
import rules


def flat_then_jump(days=60, jump_day=45, jump=1.10):
    """One asset: a slow decline (never a new high), a jump well above any band,
    then a gentle rise that never touches the stop."""
    t = np.arange(days)
    p = 100 * 0.999 ** t
    p[jump_day:] = p[jump_day - 1] * jump * 1.0005 ** (t[jump_day:] - jump_day)
    return p.reshape(-1, 1)


def first_trade(in_trade):
    start = int(np.argmax(in_trade))
    end = start + int(np.argmin(in_trade[start:])) if not in_trade[start:].all() else len(in_trade)
    return slice(start, end)


def test_entry_on_close_above_previous_upper_band():
    price = flat_then_jump()
    upper, lower = rules.bands(price)
    state = rules.trade_states(price, upper, lower)
    first = int(np.argmax(state.in_trade[:, 0]))
    assert price[first, 0] >= upper[first - 1, 0]
    assert not state.in_trade[:first, 0].any()
    assert first == 45


def test_entry_compares_with_yesterdays_band_not_todays():
    price = np.array([[100.0], [110.0]])
    upper = np.array([[105.0], [200.0]])      # today's band jumped above the close
    lower = np.array([[90.0], [90.0]])
    assert rules.trade_states(price, upper, lower).in_trade[1, 0]


def test_no_entry_without_a_band_cross():
    price = (100 * 0.999 ** np.arange(80)).reshape(-1, 1)      # never a new high
    upper, lower = rules.bands(price)
    assert not rules.trade_states(price, upper, lower).in_trade.any()


def test_stop_never_moves_down():
    price = np.full((30, 1), 100.0)
    upper = np.full((30, 1), 99.0)                              # entry on day 1
    lower = np.concatenate([np.linspace(90, 95, 10), np.linspace(95, 80, 20)]).reshape(-1, 1)
    state = rules.trade_states(price, upper, lower)
    assert state.in_trade[1:, 0].all()
    np.testing.assert_allclose(state.stop[10:, 0], 95.0)        # held at the high-water band
    assert np.all(np.diff(state.stop[1:, 0]) >= 0)


def test_exit_on_close_below_previous_stop():
    price = flat_then_jump(days=120)
    price[100:] *= 0.80                                   # a crash through any stop
    upper, lower = rules.bands(price)
    state = rules.trade_states(price, upper, lower)
    assert state.in_trade[99, 0] and not state.in_trade[100, 0]
    assert price[100, 0] < state.stop[99, 0]


def test_entry_source_is_the_band_that_was_crossed():
    price = flat_then_jump()
    upper, lower = rules.bands(price)
    state = rules.trade_states(price, upper, lower)
    assert state.entries[0]["by"] in ("donchian", "keltner")
    don_up = rules.donchian_up(price, 20)[44, 0]
    kel_up = rules.keltner_up(price, 20, 2)[44, 0]
    assert state.entries[0]["by"] == ("donchian" if don_up <= kel_up else "keltner")


def test_volatility_sizing_and_200pct_cap():
    rng = np.random.default_rng(1)
    returns = rng.normal(0, 0.01, (40, 3))
    in_trade = np.ones((40, 3), dtype=bool)
    w = rules.weights(in_trade, returns, n_assets=3, target=0.015)
    sigma = returns[-14:].std(axis=0, ddof=1)
    expected = (0.015 / 3) / sigma
    expected = expected * min(1.0, 2.0 / expected.sum())
    np.testing.assert_allclose(w[-1], expected, rtol=1e-9)
    w_hot = rules.weights(in_trade, returns * 0.01, n_assets=3, target=0.015)   # tiny vol -> huge raw weights
    assert w_hot[-1].sum() == pytest.approx(2.0)


def test_cap_can_be_switched_off_for_like_for_like_runs():
    returns = np.random.default_rng(1).normal(0, 0.0001, (40, 3))   # tiny vol -> raw weights far above 200%
    in_trade = np.ones((40, 3), dtype=bool)
    w = rules.weights(in_trade, returns, n_assets=3, target=0.015, max_leverage=None)
    sigma = returns[-14:].std(axis=0, ddof=1)
    np.testing.assert_allclose(w[-1], (0.015 / 3) / sigma, rtol=1e-9)
    assert w[-1].sum() > 2.0


def test_no_weight_outside_a_trade():
    returns = np.random.default_rng(2).normal(0, 0.01, (30, 2))
    in_trade = np.zeros((30, 2), dtype=bool)
    in_trade[20:, 0] = True
    w = rules.weights(in_trade, returns, n_assets=2, target=0.015)
    assert (w[:, 1] == 0).all() and (w[:20, 0] == 0).all() and (w[20:, 0] > 0).all()


def test_cash_earns_and_leverage_pays_the_bill_rate():
    asset = np.array([[0.0], [0.01], [0.02]])
    rf = np.array([0.0, 0.001, 0.001])
    out = backtest.portfolio_returns(np.array([[0.5], [1.5], [0.0]]), asset, rf)
    assert out[1] == pytest.approx(0.5 * 0.01 + 0.5 * 0.001)        # half invested, half in bills
    assert out[2] == pytest.approx(1.5 * 0.02 - 0.5 * 0.001)        # 150%: borrow half at bills


def test_no_look_ahead():
    price = flat_then_jump(days=150)
    other = price.copy()
    other[100:] *= np.random.default_rng(3).uniform(0.5, 1.5, (50, 1))  # rewrite the future only
    a, b = (rules.run(p) for p in (price, other))
    np.testing.assert_array_equal(a.in_trade[:100], b.in_trade[:100])
    np.testing.assert_allclose(a.weights[:100], b.weights[:100])


def test_weight_earns_the_next_day_return():
    w = np.array([[1.0], [0.0]])
    asset = np.array([[0.0], [0.05]])
    assert backtest.portfolio_returns(w, asset, np.zeros(2))[1] == pytest.approx(0.05)


def test_data_loader_refuses_inside_tests():
    with pytest.raises(RuntimeError, match="tests"):
        french.load()
