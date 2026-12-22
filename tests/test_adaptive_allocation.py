"""I-065 Adaptive Asset Allocation: the rules on synthetic prices (no real data)."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

_spec = importlib.util.spec_from_file_location(
    "aaa_rules", Path(__file__).resolve().parents[1] / "replications" / "adaptive_allocation" / "rules.py")
rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rules)


def business_days(n, start=date(2020, 1, 1)):
    days, d = [], start
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def closes_from_returns(returns, start=date(2020, 1, 1)):
    """returns: {ticker: each day's return}; the first day's is ignored (the series starts there)."""
    n = len(next(iter(returns.values())))
    cols = {t: 100 * np.cumprod(1 + np.asarray(r)) for t, r in returns.items()}
    return pl.DataFrame({"date": business_days(n, start), **cols})


def test_signal_dates_are_each_months_last_trading_day():
    c = closes_from_returns({"A": np.zeros(100)})
    s = rules.signal_dates(c["date"])
    assert s[:3] == [date(2020, 1, 31), date(2020, 2, 28), date(2020, 3, 31)]


def test_top_picks_the_best_returns_over_the_lookback_only():
    rng = np.random.default_rng(1)
    base = {t: rng.normal(0, 0.001, 300) for t in "ABCD"}
    base["A"][-126:] += 0.004          # best over the last 126 days
    base["B"][-126:] += 0.002
    base["C"][:100] += 0.02            # huge, but before the lookback
    c = closes_from_returns(base)
    assert rules.top(c, c["date"][-1], n=2, lookback=126) == ["A", "B"]


def test_min_variance_two_uncorrelated_assets_weights_by_inverse_variance():
    cov = np.diag([1.0, 4.0])
    assert rules.min_variance(cov) == pytest.approx([0.8, 0.2], abs=1e-6)


def test_min_variance_is_long_only_and_sums_to_one():
    # B is a noisier copy of A: unconstrained minimum variance would short it.
    cov = np.array([[1.0, 1.2], [1.2, 2.0]])
    w = rules.min_variance(cov)
    assert w.min() >= 0 and w.sum() == pytest.approx(1.0)
    assert w == pytest.approx([1.0, 0.0], abs=1e-6)


def test_inverse_vol_weights_sum_to_one():
    cov = np.diag([1.0, 4.0])
    assert rules.inverse_vol(cov) == pytest.approx([2 / 3, 1 / 3])


def test_one_asset_held_earns_its_return_from_the_day_after_the_trade():
    r = np.array([0.0, 0.10, 0.05, -0.02])
    c = closes_from_returns({"A": r})
    d = c["date"]
    out = rules.backtest(c, {d[1]: {"A": 1.0}}, cost_side=0.0, lag=0)
    # bought at the close of day 1: day 1's +10% is not earned, days 2 and 3 are
    assert out["ret"].to_list() == pytest.approx([0.0, 0.0, 0.05, -0.02])


def test_lag_moves_the_trade_one_close_later():
    c = closes_from_returns({"A": np.array([0.0, 0.10, 0.05, -0.02])})
    d = c["date"]
    out = rules.backtest(c, {d[1]: {"A": 1.0}}, cost_side=0.0, lag=1)
    assert out["ret"].to_list() == pytest.approx([0.0, 0.0, 0.0, -0.02])


def test_cost_is_charged_on_what_changes():
    c = closes_from_returns({"A": np.zeros(4), "B": np.zeros(4)})
    d = c["date"]
    out = rules.backtest(c, {d[0]: {"A": 1.0}, d[2]: {"A": 0.5, "B": 0.5}}, cost_side=0.001, lag=0)
    assert out["ret"].to_list() == pytest.approx([-0.001, 0.0, -0.001, 0.0])
    assert out["turnover"].to_list() == pytest.approx([1.0, 0.0, 1.0, 0.0])


def test_weights_drift_between_rebalances():
    c = closes_from_returns({"A": np.array([0.0, 1.0, 0.0]), "B": np.array([0.0, 0.0, 0.5])})
    d = c["date"]
    out = rules.backtest(c, {d[0]: {"A": 0.5, "B": 0.5}}, cost_side=0.0, lag=0)
    # after A doubles the mix is 2/3 A, 1/3 B, so B's +50% adds 1/6
    assert out["ret"].to_list() == pytest.approx([0.0, 0.5, 0.5 / 3])


def test_no_lookahead_weights_before_a_cut_do_not_change_when_later_prices_are_removed():
    rng = np.random.default_rng(7)
    c = closes_from_returns({t: rng.normal(0.0003, 0.01, 600) for t in "ABCDEFG"})
    full = rules.schedule(c, top_n=3, mom_days=126, cov_days=60, weigher="min_variance")
    cut = c["date"][450]
    part = rules.schedule(c.filter(pl.col("date") <= cut), top_n=3, mom_days=126, cov_days=60,
                          weigher="min_variance")
    early = {k: v for k, v in full.items() if k < cut}
    assert early and all(part[k] == pytest.approx(v) for k, v in early.items())


def test_vol_sized_gives_each_asset_its_share_of_the_daily_risk_and_keeps_the_rest_in_cash():
    cov = np.diag([0.01 ** 2, 0.02 ** 2])          # 1% and 2% a day
    assert rules.vol_sized(cov) == pytest.approx([0.5, 0.25])


def test_vol_sized_never_uses_leverage():
    cov = np.diag([0.005 ** 2, 0.005 ** 2])        # quiet assets would ask for 200%
    assert rules.vol_sized(cov) == pytest.approx([0.5, 0.5])


def test_capped_to_vol_scales_down_never_up():
    loud, quiet = np.array([[0.16 ** 2 / 252]]), np.array([[0.04 ** 2 / 252]])
    assert rules.capped_to_vol(np.array([1.0]), loud, 0.08) == pytest.approx([0.5])
    assert rules.capped_to_vol(np.array([1.0]), quiet, 0.08) == pytest.approx([1.0])


def test_week_ends_are_each_weeks_last_trading_day():
    c = closes_from_returns({"A": np.zeros(12)})   # 2020-01-01 is a Wednesday
    assert rules.week_ends(c["date"])[:2] == [date(2020, 1, 3), date(2020, 1, 10)]


def _two_fund(n=30):
    rng = np.random.default_rng(7)
    return closes_from_returns({"A": rng.normal(0, 0.01, n), "B": rng.normal(0, 0.01, n)})


def test_open_and_worst_fills_equal_the_close_fill_when_the_day_has_one_price():
    c = _two_fund()
    t = {c["date"][5]: {"A": 0.7, "B": 0.3}, c["date"][15]: {"A": 0.2, "B": 0.8}}
    close = rules.backtest(c, t, 0.001)
    assert np.allclose(rules.backtest(c, t, 0.001, opens=c)["ret"], close["ret"])
    assert np.allclose(rules.backtest(c, t, 0.001, worst=(c, c))["ret"], close["ret"])


def test_worst_fill_buys_at_the_high_and_sells_at_the_low():
    c = _two_fund()
    hi = c.with_columns(pl.col("A") * 1.02, pl.col("B") * 1.02)
    lo = c.with_columns(pl.col("A") * 0.97, pl.col("B") * 0.97)
    t = {c["date"][5]: {"A": 1.0}, c["date"][15]: {"B": 1.0}}
    close, bad = rules.backtest(c, t, 0.0), rules.backtest(c, t, 0.0, worst=(hi, lo))
    gap = (close["ret"] - bad["ret"]).to_numpy()
    assert gap[6] == pytest.approx(0.02)              # buy all of A at 2% over the close
    assert gap[16] == pytest.approx(0.03 + 0.02)      # sell all of A 3% under it, buy all of B 2% over it
    assert np.allclose(np.delete(gap, [6, 16]), 0)


def test_open_fill_earns_the_night_on_the_old_weights_and_the_day_on_the_new():
    dates = business_days(4)
    c = pl.DataFrame({"date": dates, "A": [100.0, 100.0, 110.0, 110.0], "B": [100.0, 100.0, 100.0, 100.0]})
    o = pl.DataFrame({"date": dates, "A": [100.0, 100.0, 105.0, 110.0], "B": [100.0, 100.0, 100.0, 100.0]})
    t = {dates[0]: {"A": 1.0}, dates[1]: {"B": 1.0}}  # hold A from day 1's trade, switch to B at day 2's open
    r = rules.backtest(c, t, 0.0, opens=o)["ret"].to_list()
    assert r[2] == pytest.approx(0.05)                # A's night only; B's day is flat
    assert r[3] == pytest.approx(0.0)


def test_weights_before_a_cut_do_not_change_when_later_bars_are_removed():
    rng = np.random.default_rng(3)
    c = closes_from_returns({t: rng.normal(0.0003 * i, 0.01, 400) for i, t in enumerate("ABCDEFG")})
    full = rules.schedule(c, 3, 63, 40, "min_variance", dates=rules.signal_dates(c["date"]))
    cut = rules.signal_dates(c["date"])[12]  # on a signal day: a peek at the next bar finds it missing
    short = rules.schedule(c.filter(pl.col("date") <= cut), 3, 63, 40, "min_variance",
                           dates=[d for d in rules.signal_dates(c["date"]) if d <= cut])
    assert cut in short and all(short[d] == pytest.approx(full[d]) for d in short)


def test_an_asset_not_trading_yet_is_never_ranked_or_held():
    rng = np.random.default_rng(5)
    c = closes_from_returns({t: rng.normal(0.002 if t == "LATE" else 0.0, 0.01, 300) for t in ("A", "B", "C", "LATE")})
    c = c.with_columns(pl.when(pl.int_range(pl.len()) < 200).then(None).otherwise(pl.col("LATE")).alias("LATE"))
    t = rules.schedule(c, 2, 63, 40, "min_variance")
    early = [d for d in t if d < c["date"][200 + 63]]
    assert early and all("LATE" not in t[d] for d in early)
    assert any("LATE" in t[d] for d in t if d >= c["date"][200 + 63])
    assert np.isfinite(rules.backtest(c, t, 0.001)["ret"].to_numpy()).all()


def test_split_covariance_keeps_correlations_and_takes_recent_volatility():
    rng = np.random.default_rng(9)
    calm, wild = rng.normal(0, 0.005, (200, 2)), rng.normal(0, 0.03, (40, 2))
    r = np.vstack([calm, wild])
    c = closes_from_returns({"A": np.r_[0, r[:, 0]], "B": np.r_[0, r[:, 1]]})
    on = c["date"][-1]
    long_cov = rules.covariance(c, on, ["A", "B"], 200)
    split = rules.covariance(c, on, ["A", "B"], 200, vol_days=40)
    corr = lambda m: m[0, 1] / np.sqrt(m[0, 0] * m[1, 1])
    assert corr(split) == pytest.approx(corr(long_cov))
    assert np.sqrt(np.diag(split)) == pytest.approx(r[-40:].std(axis=0, ddof=1))


def _load_script(name, file):
    """Load one of this review's scripts with this review's own rules, run and data, whatever else is cached.

    The scripts import those by bare name, and other reviews have modules of the same names; whatever the suite
    loaded earlier is put back afterwards.
    """
    import sys
    folder = Path(__file__).resolve().parents[1] / "replications" / "adaptive_allocation"
    sys.path[:0] = [str(folder), str(folder.parents[1] / "tools")]
    shared = ("rules", "run", "data", "perf", "proxies", "reproduce_1995", "bar")
    before = {m: sys.modules.pop(m) for m in shared if m in sys.modules}
    try:
        spec = importlib.util.spec_from_file_location(name, folder / file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for m in shared:
            sys.modules.pop(m, None)
        sys.modules.update(before)


def _reproduce_1995():
    return _load_script("aaa_reproduce_1995", "reproduce_1995.py")


def test_a_stand_in_keeps_its_own_returns_and_meets_the_etf_on_its_first_day():
    days = business_days(10)
    stand_in = pl.DataFrame({"date": days, "close": [10.0, 11, 12, 11, 13, 14, 15, 16, 17, 18]})
    etf = pl.DataFrame({"date": days[4:], "close": [52.0, 55, 60, 64, 68, 72]})
    out = _reproduce_1995().splice(etf, stand_in)
    assert out["date"].to_list() == days
    assert out["close"][4:].to_list() == etf["close"].to_list()
    r = lambda c: (c[1:] / c[:-1] - 1).to_numpy()
    assert r(out["close"][:5]) == pytest.approx(r(stand_in["close"][:5]))


def test_mva_gives_varadis_spreadsheet_weights():
    # covariance and final weights from his "Minimum Variance Algorithm" sheet (CSSA, April 2013): DBC EEM EWJ GLD
    cov = np.array([[9.030538145100495e-05, 4.366702818267223e-05, 2.7620976722167358e-05, 3.4321038080896576e-05],
                    [4.366702818267223e-05, 8.365428630110726e-05, 6.781111156752454e-05, 3.922340471495668e-05],
                    [2.7620976722167358e-05, 6.781111156752454e-05, 0.00010055502408695455, 3.577655592301209e-05],
                    [3.4321038080896576e-05, 3.922340471495668e-05, 3.577655592301209e-05, 3.876249684780131e-05]])
    assert rules.mva(cov) == pytest.approx([0.18049577632699745, 0.07409578357166982, 0.06716477478985021,
                                            0.6782436653114824], rel=1e-9)


def test_decay_weighting_leans_on_recent_days():
    rng = np.random.default_rng(3)
    r = np.vstack([rng.normal(0, 0.005, (100, 2)), rng.normal(0, 0.03, (26, 2))])
    c = closes_from_returns({"A": np.r_[0, r[:, 0]], "B": np.r_[0, r[:, 1]]})
    flat = rules.covariance(c, c["date"][-1], ["A", "B"], 126)
    decayed = rules.covariance(c, c["date"][-1], ["A", "B"], 126, mean_age=20)
    assert (np.diag(decayed) > 1.5 * np.diag(flat)).all()
    w = rules.decay_weights(126, 20)
    assert (w * np.arange(125, -1, -1)).sum() / w.sum() == pytest.approx(20, abs=0.5)


def test_cash_earns_its_rate_and_invested_money_does_not():
    c = closes_from_returns({"A": np.full(30, 0.0)})
    half = {c["date"][0]: {"A": 0.5}}
    r = rules.backtest(c, half, 0.0, lag=0, cash=np.full(c.height, 0.0001))["ret"].to_numpy()
    assert r[1:] == pytest.approx(0.5 * 0.0001, rel=1e-2)   # the cash share creeps up as it earns
    full = {c["date"][0]: {"A": 1.0}}
    assert rules.backtest(c, full, 0.0, lag=0, cash=np.full(c.height, 0.0001))["ret"].to_numpy()[1:] == pytest.approx(0)


def _luck():
    return _load_script("aaa_luck", "luck.py")


def test_random_picks_are_five_distinct_funds_repeatable_by_seed_and_start_with_the_rule():
    luck = _luck()
    rng = np.random.default_rng(1)
    c = closes_from_returns({t: rng.normal(0, 0.01, 400) for t in "ABCDEFGHIJ"})
    a = luck.random_targets(c, np.random.default_rng([2026, 7]))
    b = luck.random_targets(c, np.random.default_rng([2026, 7]))
    assert a == b and all(len(w) == 5 for w in a.values())
    assert all(sum(w.values()) == pytest.approx(1) for w in a.values())
    assert min(a) == min(rules.schedule(c, 5, 126, 60, "min_variance"))
    assert len({tuple(sorted(w)) for w in a.values()}) > 1


def _tax():
    return _load_script("aaa_tax", "tax.py")


def test_tax_sells_oldest_lots_first_and_nets_short_against_long_as_us_rules_do():
    from datetime import date as day
    tax = _tax()
    old, new = tax.Lot(day(2010, 1, 4), 1.0), tax.Lot(day(2011, 6, 1), 1.0)
    old.value, new.value = 1.5, 1.2                     # +0.5 on the old lot, +0.2 on the new one
    short, long_ = tax.sell([old, new], 2.0, day(2011, 9, 1))
    assert long_ == pytest.approx(0.5) and short == pytest.approx(0.5 / 1.2 * 0.2)
    assert tax.year_tax(1.0, -0.4, 0.0, (0.37, 0.20)) == pytest.approx((0.6 * 0.37, 0.0))
    assert tax.year_tax(-1.0, 0.4, 0.0, (0.37, 0.20)) == pytest.approx((0.0, 0.6))
    assert tax.year_tax(1.0, 1.0, 0.6, (0.37, 0.20)) == pytest.approx((0.4 * 0.37 + 0.20, 0.0))


def _scrutiny():
    return _load_script("aaa_scrutiny", "scrutiny.py")


def _daily(monthly_returns, start_year=2020):
    """A daily frame with one return a month, so each month's return is exactly the one given."""
    days = [date(start_year + i // 12, i % 12 + 1, 15) for i in range(len(monthly_returns))]
    return pl.DataFrame({"date": days, "ret": [float(r) for r in monthly_returns]})


ALWAYS = (date(2020, 1, 1), date(2030, 1, 1))


def test_edge_pays_the_bill_rate_on_the_share_the_scaled_baseline_leaves_idle():
    run = _load_script("aaa_run", "run.py")
    rule, base = _daily([0.02, 0.03, 0.01]), _daily([0.01, 0.02, 0.03])
    bills = _daily([0.002] * 3)
    plain = run.edge(rule, base, ALWAYS, ratio=0.6)
    paid = run.edge(rule, base, ALWAYS, ratio=0.6, bills=bills)
    assert plain["edge_year"] - paid["edge_year"] == pytest.approx(0.4 * 0.002 * 12)
    assert run.edge(rule, base, ALWAYS, ratio=1.0, bills=bills) == run.edge(rule, base, ALWAYS, ratio=1.0)


def test_sharpe_over_bills_is_zero_for_a_portfolio_that_only_matches_bills_on_average():
    bills = _daily([0.002] * 4)
    assert _scrutiny().sharpe_over_bills(_daily([0.012, -0.008, 0.012, -0.008]), bills, ALWAYS) == pytest.approx(0)


def test_share_of_log_growth_takes_the_best_months_first():
    growth = _daily(np.expm1([0.01, 0.06, 0.03]))
    assert _scrutiny().share_of_log_growth(growth, ALWAYS, 1) == pytest.approx(0.6)


def test_fall_t_compares_two_independent_stretches():
    before, after = np.array([0.02, 0.04]), np.array([0.00, 0.00, 0.03])
    # means 0.03 and 0.01, variances 0.0002 and 0.0003: a pooled variance would give a different t
    assert _scrutiny().fall_t(before, after) == pytest.approx(0.02 / np.sqrt(0.0002 / 2 + 0.0003 / 3))


def test_sharpe_gap_pairs_the_months_and_repeats_by_seed():
    s = _scrutiny()
    rng = np.random.default_rng(5)
    a, common = rng.normal(0.005, 0.02, 120), rng.normal(0, 0.02, 120)
    assert s.sharpe_gap(a, a) == {"gap": 0.0, "se": 0.0}
    assert s.sharpe_gap(a, common) == s.sharpe_gap(a, common)
    near_twin = s.sharpe_gap(a + 0.001, a)
    assert near_twin["gap"] > 0 and near_twin["se"] < s.sharpe_gap(a, common)["se"] / 5
