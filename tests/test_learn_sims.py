"""Each teaching simulation must find the answer we built into it (learn/sims.py)."""
import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("sims", Path(__file__).resolve().parents[1] / "learn" / "sims.py")
sims = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sims)


def test_dead_strategies_clear_t2_about_one_time_in_forty_four():
    assert sims.t_value(runs=4000)["share_t2"] == pytest.approx(0.0228, abs=0.008)


def test_a_rule_picked_on_noise_looks_good_in_sample_and_not_after():
    r = sims.out_of_sample(runs=1000)
    assert r["share_t2_in"] > 0.08 and r["share_t2_out"] == pytest.approx(0.0228, abs=0.015)


def test_random_entries_in_a_rising_market_beat_zero_but_not_the_baseline():
    r = sims.baseline(runs=400)
    assert r["share_t2_vs_zero"] > 0.5 and r["share_t2_vs_baseline"] < 0.06


def test_the_best_of_fifty_dead_ideas_clears_2_often_and_the_bonferroni_bar_one_time_in_twenty():
    r = sims.rising_bar(runs=2000)
    assert r["share_best_t2"] == pytest.approx(1 - 0.9772 ** 50, abs=0.04)
    assert r["share_best_bar"] == pytest.approx(0.05, abs=0.015)


def test_power_matches_its_formula():
    r = sims.power(runs=4000)
    assert r["share_clears"] == pytest.approx(r["formula"], abs=0.02)


def test_overlap_fools_the_plain_t_and_newey_west_mends_most_of_it():
    r = sims.overlap(runs=300)
    assert r["share_naive"] > 0.25 and r["share_nw"] < 0.12


def test_worst_fills_cost_about_the_average_bar_range():
    r = sims.worst_fills(runs=1)
    assert r["edge_close"] == pytest.approx(r["true_edge"], abs=0.002) and r["edge_worst"] < 0


def test_one_lucky_trade_carries_the_profit():
    r = sims.concentration()
    assert r["share_best_1"] > 0.5 and r["t_without_best"] < r["t_all"]


def test_the_simulations_repeat_exactly():
    assert sims.t_value(runs=200) == sims.t_value(runs=200)
