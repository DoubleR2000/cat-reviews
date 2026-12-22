"""evidence.py's own arithmetic, on made-up numbers: no price data."""
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "santa_rally"
STUDY_MODULES = ("run", "rules", "reports", "inference", "evidence", "prices")


@pytest.fixture
def evidence(monkeypatch):
    """The study's modules, loaded from its own folder: other studies also have a run.py and a rules.py."""
    for name in STUDY_MODULES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.syspath_prepend(str(STUDY))
    import evidence
    yield evidence
    for name in STUDY_MODULES:
        sys.modules.pop(name, None)


def test_markets_that_only_copy_the_seen_ones_leave_nothing_over(evidence):
    seen = [0.01, 0.03, -0.02, 0.05, 0.00]
    noise = [0.001, -0.001, 0.0, 0.0, 0.0]
    judged = [2 * s + n for s, n in zip(seen, noise)]
    corr, beta, left_over, t = evidence.regression(judged, seen)
    assert corr > 0.99
    assert beta == pytest.approx(2, abs=0.05)
    assert left_over == pytest.approx(0, abs=0.001)
    assert abs(t) < 2


def test_an_edge_of_their_own_is_left_over(evidence):
    seen = [0.01, 0.03, -0.02, 0.05, 0.00]
    judged = [0.02 + s + n for s, n in zip(seen, [0.001, -0.001, 0.0005, 0.0, -0.0005])]
    _, _, left_over, t = evidence.regression(judged, seen)
    assert left_over == pytest.approx(0.02, abs=0.001)
    assert t > 10


def test_no_judged_line_could_have_detected_an_edge_as_small_as_it_asked_for(evidence):
    for label, edge, t, bar, threshold in evidence.judged_lines():
        detects = (bar + evidence.POWER_Z) * edge / t
        assert detects > threshold, label
