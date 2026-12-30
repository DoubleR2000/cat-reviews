"""I-073 Double 7's: the trade rule, fills, baseline and the clustered t, on built prices only."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

_spec = importlib.util.spec_from_file_location(
    "double_sevens_engine", Path(__file__).resolve().parents[1] / "replications" / "double_sevens" / "engine.py")
eng = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eng)


def bars(close, open_=None):
    c = np.asarray(close, float)
    o = c.copy() if open_ is None else np.asarray(open_, float)
    return {"open": o, "high": np.maximum(o, c) + 1, "low": np.minimum(o, c) - 1, "close": c}


def reference(c, up, n=7):
    """The loop used for the reproduction in sources.md, written out plainly."""
    out, pos = [], None
    for i in range(n - 1, len(c)):
        w = c[i - n + 1:i + 1]
        if pos is None:
            if up[i] and c[i] <= w.min():
                pos = i
        elif c[i] >= w.max():
            out.append((pos, i))
            pos = None
    return out


def test_buys_the_7_day_low_and_sells_the_7_day_high():
    c = [10, 11, 12, 13, 14, 15, 16, 15, 14, 13, 12, 11, 10, 9, 10, 11, 12, 13, 14, 15, 17]
    t = eng.trades(c, [True] * len(c))
    # bar 9 (13): the last 7 closes are 13 14 15 16 15 14 13, and 13 ties the low: buy.
    # bar 16 (12): the last 7 closes are 12 11 10 9 10 11 12, and 12 ties the high: sell.
    assert t == [(9, 16)]


def test_ties_count_at_both_ends():
    c = [5, 5, 5, 5, 5, 5, 5, 5, 5]
    # every close equals the last 7: bar 6 is a low (enter) and bar 7 is a high (exit).
    assert eng.trades(c, [True] * 9) == [(6, 7)]


def test_equal_closes_tie_after_a_dividend_was_added():
    # 0.1 * 3 and 0.3 differ in the last digit: adding a dividend to equal closes does the same.
    low = [10, 9, 8, 7, 6, 5, 0.3, 4, 4, 4, 4, 4, 0.1 * 3]
    assert eng.entries_ok(low, [True] * 13)[12]
    high = [1, 2, 0.1 * 3 * 10, 1, 1, 1, 1, 1, 0.3 * 10]
    assert high[8] < high[2] and eng.book_exit_flags(high)[8]
    # a close a thousandth of a percent under the high is not a tie
    assert not eng.book_exit_flags([1, 2, 3, 1, 1, 1, 1, 1, 2.99997])[8]


def test_no_exit_on_the_entry_bar_and_no_entry_on_the_exit_bar():
    c = [5] * 12
    t = eng.trades(c, [True] * 12)
    assert all(j > i for i, j in t)
    assert all(t[k + 1][0] > t[k][1] for k in range(len(t) - 1))


def test_trend_filter_blocks_entries():
    c = [10, 11, 12, 13, 14, 15, 16, 15, 14, 13, 12, 11, 10, 9, 10, 11, 12, 13, 14, 15, 17]
    assert eng.trades(c, [False] * len(c)) == []


def test_a_trade_open_on_the_last_bar_is_left_out():
    c = [20, 19, 18, 17, 16, 15, 14, 13, 12]
    assert eng.trades(c, [True] * 9) == []


def test_matches_the_reproduction_loop_on_a_random_walk():
    rng = np.random.default_rng(7)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 3000)))
    up = c > eng.sma(c, 200)
    assert eng.trades(c, up) == reference(c, up)
    assert len(reference(c, up)) > 50


def test_fills():
    c = [10, 11, 12, 13, 14, 15, 16, 15, 14, 13, 12, 11, 10, 9, 10, 11, 12, 13, 14, 15, 17, 18]
    o = [x + 0.5 for x in c]
    b = bars(c, o)
    t = [(12, 20)]
    assert eng.returns(t, b, "close")[0] == pytest.approx(17 / 10 - 1)
    assert eng.returns(t, b, "next_open")[0] == pytest.approx(18.5 / 9.5 - 1)
    assert eng.returns(t, b, "worst")[0] == pytest.approx((17 - 1) / (10.5 + 1) - 1)
    assert eng.returns(t, b, "close", 0.0005)[0] == pytest.approx(17 / 10 - 1 - 0.001)


def test_next_open_drops_a_trade_that_exits_on_the_last_bar():
    c = [10, 11, 12]
    assert len(eng.returns([(0, 2)], bars(c), "next_open")) == 0
    assert len(eng.returns([(0, 2)], bars(c), "close")) == 1


def test_baseline_fills_like_the_trades():
    c = np.arange(1.0, 11.0)
    o = c + 0.5
    b = bars(c, o)
    trend = np.zeros(10, bool)
    trend[2] = True
    assert eng.baseline(b, trend, 3, "close")[0] == pytest.approx(c[5] / c[2] - 1)
    assert eng.baseline(b, trend, 3, "next_open")[0] == pytest.approx(o[6] / o[3] - 1)
    trend[8] = True                              # too late for a 3-bar next-open window: left out
    assert len(eng.baseline(b, trend, 3, "next_open")) == 1


def test_clustered_t_does_not_grow_with_copies_in_the_same_week():
    rng = np.random.default_rng(3)
    e = rng.normal(0.002, 0.02, 300)
    weeks = np.arange(300)
    one = eng.clustered_t(e, weeks)
    eight = eng.clustered_t(np.tile(e, 8), np.tile(weeks, 8))
    naive = np.tile(e, 8).mean() / (np.tile(e, 8).std(ddof=1) / np.sqrt(2400))
    assert eight == pytest.approx(one, rel=0.01)
    assert naive > 2.5 * one


def test_verdict_lines():
    assert eng.verdict(0.003, 3.0, 100, 2.85) == "Tradeable"
    assert eng.verdict(0.003, 2.0, 100, 2.85) == "Marginal"
    assert eng.verdict(0.001, 5.0, 100, 2.85) == "Marginal"
    assert eng.verdict(-0.001, 1.0, 100, 2.85) == "Avoid"
    assert eng.verdict(0.01, 9.0, 29, 2.85) == "too few trades"


def test_wilder_rsi_hand_worked():
    # changes +1 -1 +2 -1 +2, n=4: seed .75/.5 -> 60; then (.75*3+2)/4 = 1.0625 over .375 -> 73.91
    r = eng.wilder_rsi([10, 11, 10, 12, 11, 13], 4)
    assert r[4] == pytest.approx(60.0)
    assert r[5] == pytest.approx(100 - 100 / (1 + 1.0625 / 0.375))


def test_iso_week():
    assert list(eng.iso_week([date(2021, 1, 3), date(2021, 1, 4)])) == ["2020-W53", "2021-W01"]


def test_a_longer_trade_is_compared_with_a_longer_uptrend(monkeypatch):
    """In a market that only rises, a trade has no edge whatever its length; a median-length yardstick says it has."""
    import sys
    folder = str(Path(__file__).resolve().parents[1] / "replications" / "double_sevens")
    monkeypatch.syspath_prepend(folder)
    import page_numbers as pn
    n = 400
    a = {**bars(100 * 1.001 ** np.arange(n)), "date": np.arange("2010-01-01", n, dtype="datetime64[D]")}
    trades = [(250, 252), (260, 262), (270, 300)]                        # median 2 days, average 11.3
    net, base, held = pn.same_length(a, trades, "close", 0.0, date(2010, 1, 1))
    assert list(held) == [2, 2, 30] and net == pytest.approx(base)
    assert net.mean() - eng.baseline(a, [True] * n, 2, "close").mean() > 0.009


def test_a_loss_made_on_the_day_after_the_signal_is_gone_one_close_later(monkeypatch):
    """Every signal is followed by one bad day and nothing else: filled at the close the rule loses, one close later it doesn't."""
    import sys
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "replications" / "double_sevens"))
    import page_numbers as pn
    n = 900
    move = np.where(np.arange(n) % 2 == 0, 0.004, -0.003)
    signals = [(k, k + 7) for k in range(300, 860, 14)]
    for i, j in signals:
        move[i + 1] -= 0.02
        move[j + 1] += 0.02                                             # given back the day after the exit, so waiting gets it and not the loss
    close = 100 * np.cumprod(1 + move)
    a = {**bars(close), "date": np.arange("2010-01-01", n, dtype="datetime64[D]")}
    monkeypatch.setattr(pn.data, "sp500", lambda: None)
    monkeypatch.setattr(pn.data, "arrays", lambda _: a)
    monkeypatch.setattr(pn.eng, "trades", lambda *_: signals)
    monkeypatch.setattr(pn, "trend_on", lambda b: np.arange(n) >= 250)
    by_hand = [np.mean([close[j + w] / close[i + w] - 1 for i, j in signals]) - 0.001
               - np.mean([close[k + w + 7] / close[k + w] - 1 for k in range(250, n) if k + w + 7 < n]) for w in (0, 1)]
    got = [pn.closes_later("2010-01-01", None, w) for w in (0, 1)]
    assert [g["edge"] for g in got] == pytest.approx(by_hand)
    assert got[0]["edge"] < -0.005 < 0 < got[1]["edge"] and got[0]["n"] == len(signals)


def test_overlapping_stretches_count_for_less():
    """Checked against the plain double sum over pairs of stretches that share a day."""
    rng = np.random.default_rng(5)
    days = np.array([0, 1, 2, 3, 7, 8, 9, 20, 21, 22, 23, 24])
    base, net, h = rng.normal(0.001, 0.02, len(days)), rng.normal(0.004, 0.02, 40), 3
    u = base - base.mean()
    shared = sum(u[a] * u[b] for a in range(len(days)) for b in range(len(days)) if abs(days[a] - days[b]) < h)
    expected = (net.mean() - base.mean()) / np.sqrt(net.var(ddof=1) / 40 + shared / len(days) ** 2)
    assert eng.overlapping_welch_t(net, base, days, h) == pytest.approx(expected)


@pytest.fixture
def pn(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "replications" / "double_sevens"))
    import page_numbers
    return page_numbers


def test_idle_money_earns_bills_on_every_night_out_of_the_market(pn, monkeypatch):
    """Flat prices, no costs: the rule earns only its bills. In at the open of day 11, out at the open of day 21."""
    n, bill = 400, 0.0002
    a = {**bars(np.full(n, 100.0)), "date": np.arange("2020-01-01", n, dtype="datetime64[D]")}
    monkeypatch.setattr(pn, "spy_trades", lambda *_: (a, [(10, 20)]))
    monkeypatch.setattr(pn.battery, "cost", lambda _: 0.0)
    monkeypatch.setattr(pn.data, "bill_returns", lambda days: np.full(len(days), bill))
    years = (n - 1) / 365.25
    got = pn.portfolio(date(2020, 1, 1), date(2100, 1, 1))["idle_money_in_bills"]
    assert got["strategy"]["cagr"] == pytest.approx((1 + bill) ** ((n - 10) / years) - 1)
    assert got["buy_and_hold"]["cagr"] == pytest.approx(0)


def test_power_is_the_chance_of_reaching_the_bar(pn):
    after = {"edge": 0.0022, "t": 1.1, "n": 100}                       # an error of 0.002 a trade
    at_the_bar = {"edge": pn.LINE1_BAR * 0.002}
    assert pn.power_for_the_book(at_the_bar, after)["chance"] == pytest.approx(0.5)
    needed = pn.power_for_the_book({"edge": 0.004}, after)["trades_for_8_in_10"]
    longer = {"edge": 0.0022, "t": 1.1 * (needed / 100) ** 0.5, "n": needed}
    assert pn.power_for_the_book({"edge": 0.004}, longer)["chance"] == pytest.approx(0.8, abs=0.001)


def test_trades_before_the_funds_own_200th_day_are_counted(pn, monkeypatch):
    signals = [(120, 125), (198, 205), (199, 206), (250, 255)]
    a = {**bars(100 + np.arange(300.0)), "date": np.arange("2020-01-01", 300, dtype="datetime64[D]")}
    monkeypatch.setattr(pn.data, "frame", lambda *_, **__: pl.DataFrame({"date": [date(2000, 1, 1)]}))
    monkeypatch.setattr(pn.data, "arrays", lambda _: a)
    monkeypatch.setattr(pn.data, "sp500", lambda: None)
    monkeypatch.setattr(pn, "trend_on", lambda *_, **__: None)
    monkeypatch.setattr(pn.eng, "trades", lambda *_: signals)
    assert pn.book_with_own_average()["before_day_200"] == 2


def test_the_deepest_close_counts_every_close_held_and_not_the_exit_day(pn):
    a = {"date": np.array([date(2020, 1, k) for k in range(1, 7)]), "open": np.array([9., 10, 9, 8, 9, 9]),
         "close": np.array([9., 9.5, 8, 9, 9, 1])}
    # signal on the 1st, bought at 10 on the 2nd; signal on the 4th, sold at the open of the 5th
    assert pn.deepest_close(a, [(0, 3)]) == {"fall": pytest.approx(-0.2), "bought": "2020-01-02", "day": "2020-01-03"}
