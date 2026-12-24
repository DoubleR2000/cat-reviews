"""evidence.py's own arithmetic, on made-up numbers: no price data."""
import sys
from pathlib import Path

import polars as pl
import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "santa_rally"
STUDY_MODULES = ("run", "rules", "reports", "inference", "mechanisms", "evidence", "standard", "perf", "prices")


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


def test_a_window_that_straddles_the_join_belongs_to_neither_source(evidence):
    tagged = pl.DataFrame({"year": [2010, 2012, 2014], "entry_source": ["A", "A", "B"], "exit_source": ["A", "B", "B"]})
    by_source = evidence.one_source(tagged)
    assert {tag: w["year"].to_list() for tag, w in by_source.items()} == {"A": [2010], "B": [2014]}


def test_funds_and_indices_are_compared_on_the_market_years_both_have(evidence):
    funds = pl.DataFrame({"market": ["UAE", "Turkey", "Turkey"], "year": [2014, 2014, 2015]})
    indices = pl.DataFrame({"market": ["Turkey", "Turkey", "Norway"], "year": [2015, 2016, 2015]})
    shared = [("Turkey", 2015)]
    assert [w.rows() for w in evidence.matched(funds, indices)] == [shared, shared]


def test_the_worst_prices_are_the_entry_days_high_and_the_exit_days_low(evidence):
    import standard
    windows = pl.DataFrame({"market": ["X", "X"], "year": [2011, 2012], "entry": [1, 3], "exit": [2, 4], "ret": [0.05, 0.10]})
    bars = pl.DataFrame({"market": ["X"] * 4, "date": [1, 2, 3, 4], "high": [None, None, 104.0, 112.0],
                         "low": [None, None, 98.0, 106.08]})
    trades = standard.at_worst_prices(windows, bars)
    assert trades["year"].to_list() == [2012]  # 2011's bars have no high or low
    assert trades["close"][0] == pytest.approx(0.099)
    assert trades["worst"][0] == pytest.approx(106.08 / 104 - 1 - 0.001)


def test_the_ordinary_week_of_the_year_before_uses_no_price_after_the_entry_or_older_than_its_sessions(evidence):
    from datetime import date, timedelta
    days = [date(2020, 1, 1) + timedelta(days=i) for i in range(400)]
    close = [100.0 * 1.001 ** i for i in range(400)]
    windows = pl.DataFrame({"entry": [days[300]], "entry_i": [300], "span": [13]})
    daily = pl.DataFrame({"date": days, "close": close})
    ordinary = evidence.ordinary_before_entry(daily, windows, sessions=250)
    assert ordinary == [pytest.approx(13 / 7 * (1.001 ** 7 - 1))]        # one calendar day a session here
    outside = [c if 50 <= i <= 300 else 999.0 for i, c in enumerate(close)]
    assert evidence.ordinary_before_entry(daily.with_columns(close=pl.Series(outside)), windows, sessions=250) == ordinary
    doubles_at_entry = daily.with_columns(close=pl.Series([200.0 if i == 300 else 100.0 for i in range(400)]))
    stretches = 251 - 7                                                   # one of them ends at the entry, and doubles
    assert evidence.ordinary_before_entry(doubles_at_entry, windows, sessions=250) == [pytest.approx(13 / 7 / stretches)]
