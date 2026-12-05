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


def test_no_lookahead_trades_before_a_cut_do_not_change_when_later_bars_are_removed():
    rng = np.random.default_rng(7)
    d = series(list(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, 1500)))))
    full = rules.trades(d)
    assert full.height > 20
    for cut in d["date"].to_list()[300::60]:
        part = rules.trades(d.filter(pl.col("date") <= cut))
        assert full.filter(pl.col("exit") <= cut).equals(part), cut
