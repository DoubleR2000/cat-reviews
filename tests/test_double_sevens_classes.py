"""I-073's baskets and portfolio: each yardstick against a plain loop, on built prices only."""
import importlib
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
import pytest

CODE = Path(__file__).resolve().parents[1] / "replications" / "double_sevens"
OWN = ("data", "engine", "classes", "class_portfolio")


@pytest.fixture(scope="module")
def code():
    """classes.py and class_portfolio.py on three built funds, A and B on the list every year, C only from 2009."""
    before = {name: sys.modules.pop(name, None) for name in OWN}
    sys.path.insert(0, str(CODE))
    classes, portfolio = (importlib.import_module(name) for name in ("classes", "class_portfolio"))
    days = np.arange(np.datetime64("2007-01-01"), np.datetime64("2011-01-01"))
    days = days[np.is_busday(days)]
    rng = np.random.default_rng(1)
    funds = {}
    for k, tk in enumerate("ABC"):
        close = 100 * np.exp(np.cumsum(rng.normal(0.0012, 0.01, len(days))))
        open_ = close * np.exp(rng.normal(0, 0.003, len(days)))
        funds[tk] = {"date": days, "open": open_, "high": np.maximum(open_, close), "low": np.minimum(open_, close),
                     "close": close, "volume": np.ones(len(days))}
    years = range(2008, 2012)
    known = {tk: {"ticker": tk} for tk in "ABC"}
    classes.lists = lambda: ({"Equity": {y: ["A", "B"] + ["C"] * (y > 2008) for y in years}}, known)
    classes.data.class_frame = lambda f: f["ticker"]
    classes.data.arrays = lambda tk: dict(funds[tk])
    yield classes, portfolio, funds
    sys.path.remove(str(CODE))
    for name in OWN:
        sys.modules.pop(name, None)
        if before[name] is not None:
            sys.modules[name] = before[name]


def uptrend(f, i):
    return i >= 199 and f["close"][i] > f["close"][i - 199:i + 1].mean()


def test_each_yardstick_is_the_plain_average_it_claims_to_be(code):
    classes, _, funds = code
    t = classes.trades("Equity")
    row = t.filter((t["fund"] == "C")).row(3, named=True)
    f, i, h = funds["C"], row["signal"], row["held"]
    stretch = lambda g, d: g["open"][d + 1 + h] / g["open"][d + 1] - 1
    listed = [d for d in range(len(f["close"]) - 1 - h) if f["date"][d] >= np.datetime64("2009-01-01") and uptrend(f, d)]
    assert row["gross"] == pytest.approx(stretch(f, i))
    assert row["same_length"] == pytest.approx(np.mean([stretch(f, d) for d in listed]))
    ends = classes.eng.book_exit_flags(f["close"])
    leave = lambda d: next((j for j in range(d + 1, len(f["close"]) - 1) if ends[j]), None)
    any_day = [f["open"][leave(d) + 1] / f["open"][d + 1] - 1 for d in range(len(f["close"]))
               if f["date"][d] >= np.datetime64("2009-01-01") and uptrend(f, d) and leave(d)]
    assert row["any_day_win_gross"] == pytest.approx(np.mean([r > 0 for r in any_day]))
    assert row["any_day_win"] == pytest.approx(np.mean([r > 2 * classes.COST for r in any_day]))
    peers = [stretch(funds[tk], i) for tk in "AB" if uptrend(funds[tk], i)]
    assert peers and row["others"] == pytest.approx(np.mean(peers))


def test_each_half_is_measured_against_its_own_years(code, monkeypatch):
    """The built prices end in 2010, so the halves are cut at 2009-07 here."""
    classes, _, funds = code
    cut = np.datetime64("2009-07-01")
    monkeypatch.setattr(classes, "SPLIT", cut)
    row = classes.trades("Equity").filter(pl.col("fund") == "A").row(-1, named=True)
    f, h = funds["A"], row["held"]
    late = [d for d in range(len(f["close"]) - 1 - h) if f["date"][d] >= cut and uptrend(f, d)]
    assert np.datetime64(row["entry"]) >= cut
    assert row["same_half"] == pytest.approx(np.mean([f["open"][d + 1 + h] / f["open"][d + 1] - 1 for d in late]))
    assert row["same_half"] != pytest.approx(row["same_length"])


def test_neighbours_are_counted_once_a_signal_day(code):
    """Two funds signal on one day and one on another: each day weighs the same."""
    classes, _, funds = code
    t = classes.trades("Equity")
    lower = lambda tk, i: funds[tk]["close"][i] < funds[tk]["close"][i - 5]
    by_day = {}
    for r in t.iter_rows(named=True):
        i = r["signal"]
        names = [x for x in "ABC" if uptrend(funds[x], i) and (x != "C" or funds[x]["date"][i] >= np.datetime64("2009-01-01"))]
        if len(names) > 1:
            by_day.setdefault(i, []).append(np.mean([lower(x, i) for x in names if x != r["fund"]]))
    assert max(len(v) for v in by_day.values()) > 1
    assert classes.neighbours_down("Equity", t)["signal_days"] == pytest.approx(np.mean([np.mean(v) for v in by_day.values()]))


def test_bills_earn_the_yield_known_the_day_before(code):
    days = np.array(["2020-01-03", "2020-01-06", "2020-01-07"], "datetime64[D]")
    quoted = np.array(["2020-01-02", "2020-01-06", "2020-01-07"], "datetime64[D]")
    earned = code[0].data.accrued(days, quoted, [3.65, 7.30, 99.0])
    assert earned.tolist() == pytest.approx([0, 0.0365 * 3 / 365, 0.0730 / 365])


def test_a_fund_trades_only_while_it_is_on_the_list(code):
    t = code[0].trades("Equity")
    assert t.filter(t["fund"] == "C")["entry"].to_list()[0] >= date(2009, 1, 1)
    assert t.filter(t["fund"] == "A")["entry"].to_list()[0] < date(2009, 1, 1)


def test_costs_are_charged_to_the_rule_twice(code):
    classes = code[0]
    s = classes.steps(classes.trades("Equity"), 0.001)
    assert s["costs"][0] == pytest.approx(s["time"][0] - 0.002)
    assert s["later"] is None                        # the built prices end in 2010


def test_a_position_earns_its_open_to_open_return_less_costs(code):
    classes, portfolio, funds = code
    f = funds["A"]
    worth = f["open"][320] / f["open"][300]
    assert portfolio.position(f, 300, 320).sum() == pytest.approx(worth - 1 - classes.COST * (1 + worth))


def test_trend_spells_enter_and_leave_on_the_signal_bars(code):
    on = np.array([0, 1, 1, 0, 0, 1, 1, 1, 1], bool)
    assert list(code[1].trend_spells(on)) == [(1, 3), (5, 7)]


def test_overlap_t_counts_trades_of_one_month_as_one_draw(code):
    eng = code[0].eng
    months = np.array(["2010-01-05", "2011-01-05", "2012-01-05", "2013-01-05", "2014-01-05", "2015-01-05"], "datetime64[D]")
    x = np.array([1.0, 2.0, -1.0, 3.0, 0.5, 1.5])
    once = eng.overlap_t(x, months)
    assert eng.overlap_t(np.repeat(x, 50), np.repeat(months, 50)) == pytest.approx(once)
    assert once == pytest.approx(x.mean() / x.std() * 6 ** 0.5)          # months far apart: the ordinary t


def test_left_after_finds_nothing_in_a_scaled_holding(code):
    hold = np.random.default_rng(2).normal(0.0004, 0.01, 900)
    assert code[1].left_after(0.4 * hold + 0.0002, [hold])[0] == pytest.approx(0.0002 * 252)


def test_a_dividend_on_a_day_without_a_bar_goes_to_the_next_bar(code):
    days = pl.DataFrame({"date": [date(2016, 4, 1), date(2016, 4, 5), date(2016, 4, 6), date(2016, 5, 2)]})
    divs = pl.DataFrame({"date": [date(2016, 4, 4), date(2016, 4, 6), date(2016, 4, 16), date(2016, 5, 2), date(2016, 6, 1)],
                         "div": [1.0, 0.5, 0.25, 0.25, 9.0]})
    # 4 April had no bar; 16 April is a second copy of the 2 May payment; 1 June is after the last bar
    assert code[0].data.on_bars(divs, days).rows() == [(date(2016, 4, 5), 1.0), (date(2016, 4, 6), 0.5), (date(2016, 5, 2), 0.25)]


def test_the_prices_studied_include_a_dividend_dated_on_a_day_without_a_bar(code, tmp_path):
    bars = pl.DataFrame({"date": [date(2016, 4, 1), date(2016, 4, 5)], **{c: [100.0, 99.0] for c in ("open", "high", "low", "close", "RealClose")}})
    paid = tmp_path / "paid.csv"
    paid.write_text("ex_date,pay_date,value,currency,type\n2016-04-04,,1.0,USD,div\n", encoding="utf-8")
    closes = code[0].data._with_dividends(bars, paid, "USD")["close"]
    assert closes[1] / closes[0] == pytest.approx(1.0)                  # the fall of 1 is the dividend, not a loss


def test_the_before_cost_win_rates_leave_the_costs_out(code, monkeypatch):
    classes, _, _ = code
    monkeypatch.setattr(classes, "SPLIT", np.datetime64("2010-01-01"))         # the built prices end in 2010
    t = classes.trades("Equity")
    s = classes.summary(t, 0.002)
    assert s["win_gross"] == pytest.approx(sum(g > 0 for g in t["gross"]) / t.height)
    assert s["any_day_win_gross"] == pytest.approx(sum(t["any_day_win_gross"]) / t.height)
    assert s["win_gross"] != s["win"] and s["any_day_win_gross"] != s["any_day_win"]
