"""I-063 Line 1 inference checks: each helper gives the known answer on numbers where the answer is known."""
import importlib.util
import math
from pathlib import Path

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
