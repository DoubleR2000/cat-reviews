"""I-041 RSI(4) PowerZones: Wilder RSI, the trade rule and the forward-return table, on built prices."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

# Loaded by path under its own name: other replications also have a `rules` module.
_spec = importlib.util.spec_from_file_location(
    "rsi_powerzones_rules", Path(__file__).resolve().parents[1] / "replications" / "rsi_powerzones" / "rules.py")
rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rules)

DIP = [348, 346, 343, 341, 345, 352, 353]          # after 250 rising closes: RSI(4) 75, 45, 25, 17.9, 53.2, 76.7


def series(closes, start=date(2000, 1, 1)):
    return pl.DataFrame({"date": [start + timedelta(days=i) for i in range(len(closes))],
                         "close": [float(c) for c in closes]})


def rising_then(tail, rising=250):
    return series([100 + i for i in range(rising)] + tail)


def test_wilder_rsi_matches_a_hand_worked_series():
    # changes +1 -1 +2 -1 +2: seed gains .75, losses .5 -> 60; then (.75*3+2)/4 = 1.0625 over .375 -> 73.91
    rsi = rules.wilder_rsi([10, 11, 10, 12, 11, 13], 4)
    assert np.isnan(rsi[:4]).all()
    assert rsi[4] == pytest.approx(60.0)
    assert rsi[5] == pytest.approx(100 - 100 / (1 + 1.0625 / 0.375))


def test_trade_enters_under_30_adds_under_25_on_a_later_bar_and_exits_over_55():
    t = rules.trades(rising_then(DIP), cost_side=0.0005)
    assert t.height == 1
    row = t.row(0, named=True)
    assert row["entry"] == date(2000, 9, 9) and row["exit"] == date(2000, 9, 12)   # 343 in, 352 out
    assert row["units"] == 2 and row["bars"] == 3 and row["added"] == date(2000, 9, 10)     # 341, RSI 17.9
    units = [352 / 343 - 1, 352 / 341 - 1]
    assert row["ret"] == pytest.approx(np.mean(units))
    assert row["unit_sum"] == pytest.approx(sum(units))
    assert row["net"] == pytest.approx(np.mean(units) - 0.001)


def test_rsi_at_53_does_not_exit():
    t = rules.trades(rising_then(DIP))
    assert t["exit"][0] != date(2000, 9, 11)                                         # RSI 53.2 that day


def test_no_entry_below_the_200_day_average():
    falling = series([400 - i for i in range(250)] + [148, 146, 143, 141, 145, 152, 153])
    assert rules.trades(falling).height == 0


def test_no_entry_before_200_bars_exist():
    assert rules.trades(rising_then(DIP, rising=150)).height == 0


def test_an_open_trade_on_the_last_bar_is_left_out():
    assert rules.trades(rising_then(DIP[:5])).height == 0


def test_signal_stats_on_known_returns():
    s = rules.signal_stats([0.02, -0.01, 0.03, -0.02], [0.0, 0.001, -0.001, 0.002] * 10, draws=200)
    assert s["n"] == 4 and s["win_rate"] == 0.5
    assert s["avg_win"] == pytest.approx(0.025) and s["avg_loss"] == pytest.approx(-0.015)
    assert s["win_loss"] == pytest.approx(0.025 / 0.015)
    assert s["mean"] == pytest.approx(0.005) and s["std"] == pytest.approx(np.std([0.02, -0.01, 0.03, -0.02], ddof=1))


def test_permutation_p_is_small_for_the_best_days_and_large_for_the_worst():
    pool = np.linspace(-0.05, 0.05, 1001)
    assert rules.permutation_p(pool[-20:], pool, draws=2000) < 0.001
    assert rules.permutation_p(pool[:20], pool, draws=2000) > 0.999


def test_forward_table_uses_only_signal_days_in_the_window():
    d = rising_then(DIP + [354 + i for i in range(20)])
    table = rules.forward_table(d, [date(2000, 9, 9), date(2000, 9, 10)], date(2000, 1, 1), date(2001, 12, 31),
                                draws=100)
    assert table[1]["n"] == 2
    assert table[1]["mean"] == pytest.approx(np.mean([341 / 343 - 1, 345 / 341 - 1]))


@pytest.mark.parametrize("edge, t, n, expected", [
    (0.002, 2.39, 30, "Tradeable"), (0.0019, 5.0, 30, "Marginal"), (0.002, 2.38, 30, "Marginal"),
    (0.0, 5.0, 30, "Avoid"), (-0.01, -3.0, 100, "Avoid"), (0.01, 5.0, 29, "too few trades")])
def test_verdict_lines(edge, t, n, expected):
    assert rules.verdict(edge, t, n) == expected


def test_judge_baseline_is_uptrend_days_from_the_split_over_the_median_hold():
    # 300 rising days from 2017-06-01, then 60 falling 5 a day: the close ends far under its 200-day average
    closes = [100 + i for i in range(300)] + [399 - 5 * i for i in range(1, 61)]
    d = series(closes, start=date(2017, 6, 1))
    t = pl.DataFrame({"bars": [2, 2, 3], "net": [0.01, 0.02, 0.03]})
    v = rules.judge(d, t, date(2018, 1, 1))
    f = rules.forward(d, 2)
    base = f.filter(pl.col("uptrend") & (pl.col("date") >= date(2018, 1, 1)))["ret"]
    assert v["hold_bars"] == 2
    assert v["baseline_mean"] == pytest.approx(base.mean())
    assert base.len() < f.filter(pl.col("date") >= date(2018, 1, 1)).height       # some days are not uptrend
    assert f.filter(pl.col("uptrend") & (pl.col("date") < date(2018, 1, 1))).height > 0  # and some are before 2018
    assert v["edge"] == pytest.approx(0.02 - base.mean())


def test_concentration_shares_of_the_best_trades_and_the_judged_line_without_them():
    closes = [100 + i for i in range(300)] + [399 - 5 * i for i in range(1, 61)]
    d = series(closes, start=date(2017, 6, 1))
    nets = [0.01, 0.05, -0.02, 0.03, 0.02, 0.04, 0.0, 0.01]
    t = pl.DataFrame({"bars": [2] * len(nets), "net": nets})
    c = rules.concentration(d, t, date(2018, 1, 1))
    logs = sorted(np.log1p(nets), reverse=True)
    assert c["best_share"]["3"] == pytest.approx(sum(logs[:3]) / sum(logs))          # 0.05, 0.04, 0.03
    assert c["best_share"]["10"] == pytest.approx(1.0)                               # fewer than 10 trades: all
    kept = pl.DataFrame({"bars": [2, 2, 2], "net": [0.01, 0.0, -0.02]})               # the 3 left after the best 5
    assert c["without_best_5"] == rules.judge(d, kept, date(2018, 1, 1))


def test_concentration_refuses_trades_that_made_no_profit():
    d = series([100 + i for i in range(300)], start=date(2017, 6, 1))
    with pytest.raises(ValueError):
        rules.concentration(d, pl.DataFrame({"bars": [2, 2], "net": [0.01, -0.02]}), date(2018, 1, 1))


def test_no_lookahead_trades_before_a_cut_do_not_change_when_later_bars_are_removed():
    rng = np.random.default_rng(7)
    d = series(list(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, 1500)))))
    full = rules.trades(d)
    assert full.height > 20
    for cut in d["date"].to_list()[300::60]:
        part = rules.trades(d.filter(pl.col("date") <= cut))
        assert full.filter(pl.col("exit") <= cut).equals(part), cut


def _load(name):
    spec = importlib.util.spec_from_file_location(
        f"shared_{name}", Path(__file__).resolve().parents[1] / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prices, perf = _load("prices"), _load("perf")


def bars_ohlc(closes, real=None, start=date(2020, 1, 1)):
    n = len(closes)
    c = [float(x) for x in closes]
    return pl.DataFrame({"date": [start + timedelta(days=i) for i in range(n)], "open": c, "high": c, "low": c,
                         "close": c, "RealClose": [float(x) for x in (real or closes)]})


def test_total_return_adds_the_dividend_on_its_ex_date_and_keeps_the_last_close():
    d = bars_ohlc([100, 98, 99])                                     # ex-date day 2: price falls 2, dividend 2
    divs = pl.DataFrame({"date": [date(2020, 1, 2)], "div": [2.0]})
    tr = prices.total_return(d, divs)
    assert tr["close"][-1] == pytest.approx(99)
    r = tr["close"] / tr["close"].shift(1) - 1
    assert r[1] == pytest.approx(0.0)                                # 98/100 - 1 + 2/100
    assert r[2] == pytest.approx(99 / 98 - 1)


def test_total_return_divides_the_dividend_by_the_as_traded_close():
    d = bars_ohlc([50, 49], real=[100, 98])                          # a 2:1 split later: close halved, RealClose not
    tr = prices.total_return(d, pl.DataFrame({"date": [date(2020, 1, 2)], "div": [2.0]}))
    assert tr["close"][1] / tr["close"][0] - 1 == pytest.approx(49 / 50 - 1 + 2 / 100)


def test_a_dividend_dated_on_a_day_without_a_bar_moves_to_the_next_bar():
    d = bars_ohlc([100, 98, 97, 99]).filter(pl.col("date") != date(2020, 1, 2))       # no bar on the ex-date
    tr = prices.total_return(d, prices.on_bars(pl.DataFrame({"date": [date(2020, 1, 2)], "div": [3.0]}), d))
    assert tr["close"][1] / tr["close"][0] - 1 == pytest.approx(0.0)                 # 97/100 - 1 + 3/100


def test_one_payment_listed_twice_counts_once_and_dates_outside_the_bars_count_for_nothing():
    d = bars_ohlc([100.0] * 40).filter(pl.col("date") != date(2020, 1, 5))
    twice = pl.DataFrame({"date": [date(2020, 1, 5), date(2020, 1, 20)], "div": [2.0, 2.0]})
    assert prices.on_bars(twice, d).rows() == [(date(2020, 1, 20), 2.0)]
    two_payments = pl.DataFrame({"date": [date(2020, 1, 5), date(2020, 2, 3)], "div": [2.0, 2.0]})
    assert prices.on_bars(two_payments, d).rows() == [(date(2020, 1, 6), 2.0), (date(2020, 2, 3), 2.0)]
    outside = pl.DataFrame({"date": [date(2019, 12, 30), date(2020, 3, 1)], "div": [2.0, 2.0]})
    assert prices.on_bars(outside, d).is_empty()


def test_pence_line_takes_gbp_dividends_times_100_and_refuses_other_currencies():
    divs = pl.DataFrame({"date": [date(2020, 1, 2)], "value": [0.23], "currency": ["GBP"]})
    assert prices.dividends_in_price_units(divs, "GBX")["div"][0] == pytest.approx(23.0)
    assert prices.dividends_in_price_units(divs.with_columns(currency=pl.lit("EUR")), "EUR")["div"][0] == 0.23
    with pytest.raises(ValueError):
        prices.dividends_in_price_units(divs, "USD")


def test_clean_start_skips_a_long_gap_and_thin_years():
    days = [date(2004, 1, 1) + timedelta(days=i) for i in range(0, 8 * 365)]
    weekdays = [x for x in days if x.weekday() < 5]
    thin_2006 = [x for x in weekdays if x.year != 2006 or x.day % 3 == 0]              # 2006 about 87 bars
    d = pl.DataFrame({"date": thin_2006})
    assert prices.clean_start(d) == date(2007, 1, 1)
    gap = pl.DataFrame({"date": [x for x in weekdays if not (date(2009, 3, 1) <= x <= date(2009, 3, 20))]})
    assert prices.clean_start(gap) == date(2009, 3, 23)
    assert prices.clean_start(pl.DataFrame({"date": weekdays})) == weekdays[0]


def test_strategy_returns_earn_half_a_unit_from_the_day_after_entry_to_the_exit_day():
    d = bars_ohlc([100, 100, 110, 121, 121])
    t = pl.DataFrame({"entry": [date(2020, 1, 2)], "added": [date(2020, 1, 3)], "exit": [date(2020, 1, 4)]},
                     schema={"entry": pl.Date, "added": pl.Date, "exit": pl.Date})
    r = perf.strategy_returns(d, t, cost_side=0.001)
    assert r["ret"].to_list() == pytest.approx([0, -0.0005, 0.05 - 0.0005, 0.1 * 1.0 - 0.001, 0])
    assert r["invested"].to_list() == [0, 0, 0.5, 1.0, 0]


def test_stats_on_a_known_series():
    dates = [date(2020, 1, 1) + timedelta(days=i) for i in range(4)]
    s = perf.stats(pl.DataFrame({"date": dates, "ret": [0.0, 0.10, -0.20, 0.05], "invested": [0, 1, 1, 0]}))
    assert s["growth"] == pytest.approx(1.1 * 0.8 * 1.05)
    assert s["max_dd"] == pytest.approx(-0.20)
    assert s["invested"] == 0.5
    downside = np.sqrt(np.mean(np.minimum([0, 0.1, -0.2, 0.05], 0) ** 2))
    assert s["sortino"] == pytest.approx(np.mean([0, 0.1, -0.2, 0.05]) / downside * np.sqrt(252))
    assert s["calmar"] == pytest.approx(s["cagr"] / 0.20)


def test_next_open_fills_buy_and_sell_at_the_following_open():
    d = pl.DataFrame({"date": [date(2020, 1, i) for i in range(1, 7)],
                      "open": [10.0, 11, 12, 13, 14, 15], "close": [10.0, 11, 12, 13, 14, 15]})
    t = pl.DataFrame({"entry": [date(2020, 1, 1)], "added": [date(2020, 1, 2)], "exit": [date(2020, 1, 4)]},
                     schema={"entry": pl.Date, "added": pl.Date, "exit": pl.Date})
    n = rules.next_open(d, t, 0.001)
    assert n["net"][0] == pytest.approx(np.mean([14 / 11 - 1, 14 / 12 - 1]) - 0.002)
    last = t.with_columns(exit=pl.lit(date(2020, 1, 6)))
    assert rules.next_open(d, last, 0.0).height == 0


def test_worst_fills_buy_at_the_bar_high_and_sell_at_the_exit_low():
    d = pl.DataFrame({"date": [date(2020, 1, i) for i in range(1, 5)],
                      "high": [10.5, 11.5, 12.5, 13.5], "low": [9.5, 10.5, 11.5, 12.5]})
    t = pl.DataFrame({"entry": [date(2020, 1, 1)], "added": [date(2020, 1, 2)], "exit": [date(2020, 1, 4)]},
                     schema={"entry": pl.Date, "added": pl.Date, "exit": pl.Date})
    w = rules.worst_fills(d, t, 0.001)
    assert w["net"][0] == pytest.approx(np.mean([12.5 / 10.5 - 1, 12.5 / 11.5 - 1]) - 0.002)


def test_longest_drawdown_counts_calendar_days_and_an_unrecovered_tail():
    perf = _load("perf")
    dates = [date(2020, 1, i) for i in range(1, 8)]
    dd = np.array([0, -0.1, -0.05, 0, -0.02, -0.03, -0.01])   # 2nd -> 4th = 2 days; 5th -> 7th unrecovered = 2 days
    assert perf.longest_drawdown_days(dates, dd) == 2
    assert perf.longest_drawdown_days(dates, np.array([0, -0.1, -0.1, -0.1, -0.1, -0.1, -0.1])) == 5


def test_trade_stats_profit_factor_streak_and_break_even_slip():
    perf = _load("perf")
    s = perf.trade_stats([0.02, -0.01, -0.01, 0.03, -0.005])
    assert s["profit_factor"] == pytest.approx(0.05 / 0.025)
    assert s["max_losing_streak"] == 2
    assert s["worst_trade"] == -0.01
    assert s["break_even_slip"] == pytest.approx(0.025 / 5 / 2)


def test_entry_overlap_counts_the_other_markets_trades_their_weeks_and_those_shared_with_the_anchor():
    perf = _load("perf")
    entries = lambda *days: pl.DataFrame({"entry": list(days)}, schema={"entry": pl.Date})
    trades = {"SPY": entries(date(2020, 1, 7), date(2020, 3, 3)),               # weeks of 6 Jan and 2 Mar
              "QQQ": entries(date(2020, 1, 9), date(2020, 2, 4), date(2017, 5, 1)),  # 2017 is before `since`
              "EWJ": entries(date(2020, 1, 6), date(2020, 3, 6))}
    o = perf.entry_overlap(trades, anchor="SPY", since=date(2018, 1, 1))
    assert o == {"trades": 4, "weeks": 3, "in_anchor_weeks": 0.75}


def test_stats_best_and_worst_calendar_year_and_ulcer():
    perf = _load("perf")
    r = pl.DataFrame({"date": [date(2020, 12, 30), date(2020, 12, 31), date(2021, 1, 4), date(2021, 1, 5)],
                      "ret": [0.0, 0.10, -0.20, 0.0], "invested": [1.0] * 4})
    s = perf.stats(r)
    assert s["best_year"] == pytest.approx(0.10) and s["worst_year"] == pytest.approx(-0.20)
    assert s["ulcer"] == pytest.approx(np.sqrt(2 * 0.2 ** 2 / 4))
