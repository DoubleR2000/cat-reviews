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
