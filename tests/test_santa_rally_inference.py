"""I-063 Line 1 inference checks: each helper gives the known answer on numbers where the answer is known."""
import importlib.util
import math
import statistics
from pathlib import Path

import pytest

REPL = Path(__file__).resolve().parents[1] / "replications"
spec = importlib.util.spec_from_file_location("santa_inference", REPL / "santa_rally" / "inference.py")
inf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inf)


def test_sign_test_matches_the_binomial_tail():
    # P(X >= 23 | n = 29, p = 1/2) = sum C(29, k) / 2^29 for k = 23..29
    expected = sum(math.comb(29, k) for k in range(23, 30)) / 2 ** 29
    assert abs(inf.sign_test_p(23, 29) - expected) < 1e-15
    assert inf.sign_test_p(0, 10) == 1.0


def test_bootstrap_interval_brackets_the_mean_and_narrows_with_more_years():
    short = [0.01, 0.03, -0.01, 0.02, 0.00] * 2
    lo, hi = inf.bootstrap_ci(short, seed=1)
    lo2, hi2 = inf.bootstrap_ci(short * 9, seed=1)
    mean = sum(short) / len(short)
    assert lo < mean < hi
    assert hi2 - lo2 < hi - lo


def test_wild_bootstrap_finds_a_strong_mean_and_not_noise():
    strong = [0.02 + 0.005 * ((-1) ** i) for i in range(29)]       # always positive: no null run gets near it
    assert inf.wild_bootstrap_beats(strong, seed=1) == 0
    noise = [0.01 * ((-1) ** i) for i in range(29)]                 # mean 0 (almost): many null runs beat it
    assert inf.wild_bootstrap_beats(noise, seed=1) > 1000


def test_lag1_autocorrelation_sign():
    assert inf.lag1_autocorrelation([1, 2, 3, 4, 5, 6]) > 0.4
    assert inf.lag1_autocorrelation([1, -1, 1, -1, 1, -1]) < -0.9


def test_newey_west_without_lags_is_the_plain_t_and_linked_years_lower_it():
    alternating = [0.02 + 0.01 * (-1) ** i for i in range(30)]
    assert math.isclose(inf.newey_west_t(alternating, 0), inf._t(alternating))
    in_runs = [0.02 + 0.01 * (-1) ** (i // 5) for i in range(30)]   # five good years, five bad: fewer separate looks
    assert inf.newey_west_t(in_runs, 3) < 0.7 * inf.newey_west_t(in_runs, 0)
    # one lag, by hand: (30 - 29) x 0.01^2 / 29 is left of the variance, so t = 0.02 / 0.01 x sqrt(29 x 30)
    assert math.isclose(inf.newey_west_t(alternating, 1), 2 * math.sqrt(29 * 30), rel_tol=1e-6)


def test_blocks_of_years_widen_the_interval_when_good_years_come_in_runs():
    in_runs = [0.02 + 0.01 * (-1) ** (i // 5) for i in range(30)]
    one_by_one, in_blocks = (inf.block_bootstrap_ci(in_runs, block, runs=4000, seed=1) for block in (1, 5))
    # in theory sqrt(9 / 5) = 1.34 times as wide: a block of five sums to 5, 3, 1, -1 or -3 steps from the mean
    assert in_blocks[1] - in_blocks[0] > 1.2 * (one_by_one[1] - one_by_one[0])


def test_blocks_run_past_the_last_year_into_the_first():
    years = [0.01 * i for i in range(12)]
    lo, hi = inf.block_bootstrap_ci(years, len(years), runs=200, seed=1)       # each draw is all twelve years, rotated
    assert math.isclose(lo, statistics.mean(years)) and math.isclose(hi, statistics.mean(years))


def noisy(level):
    """29 made-up years: `level(i)` plus the same fixed, trendless noise."""
    noise = [0.01, -0.02, 0.015, -0.005, 0.0, 0.02, -0.015, -0.005]
    return [level(i) + noise[i % len(noise)] for i in range(29)]


def test_a_fade_is_rare_in_shuffled_years_and_a_flat_series_is_not():
    fading, flat = noisy(lambda i: 0.04 - 0.002 * i), noisy(lambda i: 0.02)
    assert inf.trend_p(fading, runs=2000, seed=1) < 0.01
    assert inf.trend_p(flat, runs=2000, seed=1) > 0.3


def test_a_break_is_found_wherever_it_falls_and_not_in_a_flat_series():
    for year in (10, 19):
        assert inf.break_p(noisy(lambda i: 0.04 if i < year else 0.0), 7, runs=1000, seed=1) < 0.01
    assert inf.break_p(noisy(lambda i: 0.02), 7, runs=1000, seed=1) > 0.3


def test_the_break_test_pays_for_choosing_its_year():
    """The best cut of trendless years looks significant on its own; allowed for, it must not be: about 1 in 20 at 5%."""
    import random
    rng = random.Random(3)
    found = [inf.break_p([rng.gauss(0.01, 0.02) for _ in range(29)], 7, runs=200, seed=i) for i in range(120)]
    assert sum(p < 0.05 for p in found) <= 13


@pytest.mark.parametrize("cut", [10, 14, 19])       # the first, a middle and the last cut that leave 10 years a side
def test_the_sharpest_break_looks_at_every_cut_its_margin_allows(cut):
    flat = [0.001 * (-1) ** i for i in range(29)]
    broken = [v + (0.04 if i < cut else 0.0) for i, v in enumerate(flat)]
    early, late = broken[:cut], broken[cut:]
    welch = (statistics.mean(early) - statistics.mean(late)) / math.sqrt(
        statistics.variance(early) / len(early) + statistics.variance(late) / len(late))
    assert math.isclose(inf.sharpest_break(broken, 10), welch, rel_tol=1e-6)
