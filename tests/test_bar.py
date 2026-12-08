"""The Tradeable bar: never below 2, rises with every idea tested, matches Bonferroni."""
import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("bar", Path(__file__).resolve().parents[1] / "tools" / "bar.py")
bar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bar)


def test_never_below_two():
    assert bar.tradeable_t(1) == 2.0 and bar.tradeable_t(2) == 2.0


def test_known_values():
    assert bar.tradeable_t(10) == pytest.approx(2.576, abs=1e-3)
    assert bar.tradeable_t(50) == pytest.approx(3.090, abs=1e-3)


def test_rises_with_every_idea_tested():
    ts = [bar.tradeable_t(k) for k in range(1, 201)]
    assert all(b >= a for a, b in zip(ts, ts[1:])) and ts[-1] > ts[9]


def test_k_must_count_this_idea():
    with pytest.raises(ValueError):
        bar.tradeable_t(0)


def test_detectable_edge_reaches_the_bar_eight_times_in_ten():
    # the true edge whose t lands on the bar 80% of the time sits 0.84 standard errors above it
    assert bar.detectable_edge(0.01, 1) == pytest.approx((2.0 + 0.8416) * 0.01, abs=1e-5)
    assert bar.detectable_edge(0.01, 50) > bar.detectable_edge(0.01, 1)


def test_cases_needed_is_the_fewest_that_detect_the_edge():
    n = bar.cases_needed(sd=0.03, edge=0.005, k=64)
    assert bar.detectable_edge(0.03 / n ** 0.5, 64) <= 0.005 < bar.detectable_edge(0.03 / (n - 1) ** 0.5, 64)


@pytest.mark.parametrize("call", [lambda: bar.detectable_edge(0.0, 5), lambda: bar.cases_needed(0.03, 0.0, 5),
                                  lambda: bar.cases_needed(-0.03, 0.005, 5)])
def test_power_refuses_a_spread_or_edge_that_is_not_positive(call):
    with pytest.raises(ValueError):
        call()
