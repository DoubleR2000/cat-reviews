"""I-039: the figures beside the verdict, and the two-engine comparison, on made-up numbers."""
import importlib.util
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "outside_month"
OWN_NAMES = ("rules", "run", "compare", "checks")                # other studies have modules with these names


@pytest.fixture(scope="module")
def study():
    """The study's modules, loaded together under their own names, with sys.modules put back afterwards."""
    before = {n: sys.modules.pop(n, None) for n in OWN_NAMES}
    sys.path.insert(0, str(STUDY))
    loaded = {}
    for name in OWN_NAMES:
        spec = importlib.util.spec_from_file_location(name, STUDY / f"{name}.py")
        loaded[name] = sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded[name])
    yield loaded
    sys.path.remove(str(STUDY))
    for name, module in before.items():
        sys.modules.pop(name, None)
        if module:
            sys.modules[name] = module


def test_the_range_and_the_smallest_detectable_edge_come_from_the_standard_error(study):
    s = study["run"].summary(np.array([0.01, 0.03]), np.array([0.0, 0.01, 0.02]))
    se = np.sqrt(0.0002 / 2 + 0.0001 / 3)
    assert s["edge"] == pytest.approx(0.01) and s["welch_t"] == pytest.approx(0.01 / se)
    assert (s["edge_low"], s["edge_high"]) == pytest.approx((0.01 - 1.96 * se, 0.01 + 1.96 * se))
    assert s["smallest_detectable"] == pytest.approx(2.84 * se)


def test_range_over_move(study):
    d = pl.DataFrame({"date": [date(2020, 1, d) for d in (1, 2, 3)], "close": [100.0, 110.0, 99.0],
                      "high": [102.0, 112.2, 100.98], "low": [98.0, 107.8, 97.02]})
    assert study["checks"].range_over_move(d)["ratio"][0] == pytest.approx(0.04 / 0.10)


def test_worst_months_and_months_in_a_row(study):
    t = pl.DataFrame({"date": [date(2019, 12, 1), date(2020, 1, 1), date(2020, 5, 1)], "net": [-0.5, 0.1, 0.3]})
    assert study["checks"].without_worst(t, 1) == pytest.approx(0.2)
    assert study["checks"].back_to_back(t) == 1


@pytest.mark.parametrize("first, last, kept", [
    (date(2020, 1, 2), date(2020, 3, 31), [1, 2, 3]), (date(2020, 1, 6), date(2020, 3, 31), [2, 3]),
    (date(2020, 1, 4), date(2020, 3, 31), [1, 2, 3]), (date(2020, 1, 5), date(2020, 3, 31), [2, 3]),
    (date(2020, 1, 2), date(2020, 3, 30), [1, 2])])
def test_months_cut_short_at_either_end_are_left_out(study, first, last, kept):
    d = pl.DataFrame({"date": [first, date(2020, 1, 31), date(2020, 2, 28), last]})
    assert study["rules"].whole_months(d)["date"].dt.month().unique().sort().to_list() == kept


def test_both_engines_start_at_the_same_day_of_the_month(study):
    script = (STUDY / "rt" / "your_prices.rts").read_text(encoding="utf-8")
    assert f"Day <= {study['rules'].LATEST_FIRST_DAY}" in script


def test_the_days_left_once_a_month_is_outside(study):
    """A touch is not a pass: February is outside on the 4th, two trading days before its end, March only on its last day."""
    days = [date(2020, 1, 30), *(date(2020, 2, d) for d in (3, 4, 5, 6)), date(2020, 3, 2), date(2020, 3, 3), date(2020, 4, 1)]
    d = pl.DataFrame({"date": days, "open": 5.0, "high": [6.0, 6, 7, 5, 5, 8, 8, 6], "low": [4.0, 3, 3, 4, 4, 3, 2, 4], "close": 5.0})
    assert study["checks"].days_left_when_known(d).rows() == [(date(2020, 2, 1), 2), (date(2020, 3, 1), 0)]


def test_the_chance_of_finding_an_edge(study):
    s = {"smallest_detectable": 0.0284}                                       # a standard error of 1%
    assert study["checks"].chance_of_finding(0.02, s) == pytest.approx(0.5)
    assert study["checks"].chance_of_finding(0.0284, s) == pytest.approx(0.80, abs=0.001)


def test_a_price_file_with_capitals_and_times_in_its_dates_is_read(study, tmp_path, monkeypatch):
    (tmp_path / "SP500.csv").write_text("Date,Open,High,Low,Close\n" + "".join(
        f"{d} 00:00:00,1,2,1,1\n" for d in ("1962-01-02", "1962-01-31", "1962-02-28")))
    monkeypatch.delenv("RESEARCH_TESTS", raising=False)
    monkeypatch.setattr(study["run"], "DATA", tmp_path)
    assert study["run"].load()["date"].to_list() == [date(1962, 1, 2), date(1962, 1, 31), date(1962, 2, 28)]


def test_next_open_fills_use_the_two_opens_after(study):
    daily = pl.DataFrame({"date": [date(2020, m, 1) for m in range(1, 6)], "open": [1.0, 2.0, 4.0, 5.0, 9.0]})
    assert study["checks"].at_next_open(daily)["next_ret"].to_list()[:3] == pytest.approx([1.0, 0.25, 0.8])


def engines(**change):
    py = pl.DataFrame({"date": [date(2020, 2, 1)], "close": [100.0], "next_ret": [0.10], "net": [0.099]})
    rt = {"DateIn": date(2020, 2, 28), "PriceIn": 100.0, "PriceOut": 110.0, "PctGain": "9.90%", "Bars": 1,
          "Reason": "outside_month exit"} | change
    return py, pl.DataFrame({k: [v] for k, v in rt.items()})


@pytest.mark.parametrize("change, kind", [
    ({}, None), ({"PriceOut": 110.02}, "return before costs"), ({"PctGain": "10.00%"}, "return after costs"),
    ({"Bars": 2}, "not held one bar"), ({"DateIn": date(2020, 3, 31)}, "in one engine only")])
def test_each_kind_of_disagreement_is_found(study, change, kind):
    _, found = study["compare"].disagreements(*engines(**change))
    assert [k for k, rows in found.items() if rows.height] == ([kind] if kind else [])


@pytest.mark.parametrize("reason", ["end of test", "end of data"])
def test_a_trade_realtest_closed_because_the_prices_ended_is_not_a_difference(study, reason):
    py, rt = engines()
    still_open = engines(DateIn=date(2020, 4, 30), Bars=0, Reason=reason)[1]
    _, found = study["compare"].disagreements(py, pl.concat([rt, still_open]))
    assert not any(rows.height for rows in found.values())


def test_the_correlation_of_one_month_with_the_next(study):
    assert study["checks"].month_to_month(pl.Series([1.0, -1.0, 1.0, -1.0, None])) == pytest.approx(-1)


def test_the_growth_chart_reads_only_this_study(study, tmp_path, monkeypatch):
    import review_charts
    (tmp_path / "outside_month_out").mkdir()
    (tmp_path / "outside_month_out" / "python_trades.csv").write_text("date,net\n2020-02-01,0.01\n")
    monkeypatch.setattr(review_charts, "RT", tmp_path)
    arguments = {path.parent.name: args for path, _, args in review_charts.charts()}
    assert arguments["I-039"]()[0].height == 1
    with pytest.raises(FileNotFoundError):
        arguments["I-033"]()
