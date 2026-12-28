"""tools/trade_report.py: each exhibit's numbers on hand-built trades whose answers are known by hand."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("trade_report", ROOT / "tools" / "trade_report.py")
tr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tr)


def test_concentration_top_fifth_and_worst_twentieth():
    net = [0.05, 0.04] + [0.01] * 16 + [-0.02, -0.03]      # 20 trades, sum 0.20
    c = tr.concentration(net)
    assert c["total"] == pytest.approx(0.20)
    assert c["top20_share"] == pytest.approx((0.05 + 0.04 + 0.01 + 0.01) / 0.20)   # best 4 of 20
    assert c["worst5_share"] == pytest.approx(-0.03 / 0.20)                        # worst 1 of 20
    assert list(c["sorted"]) == sorted(net)


def test_path_holds_each_trade_at_its_exit_and_splits_winners():
    days = [date(2020, 1, 1) + timedelta(days=i) for i in range(6)]
    closes = {"X": pl.DataFrame({"date": days, "close": [100.0, 110, 120, 90, 95, 100]})}
    trades = pl.DataFrame({"market": ["X", "X"], "entry": [days[0], days[2]], "exit": [days[2], days[4]],
                           "net": [0.2, -0.2]})
    p = tr.path(trades, closes, horizon=3)
    # winner: 0, +10%, +20%, +20% (held at exit); loser from 120: 0, -25%, -20.83%, -20.83%
    assert p["winners"].to_list() == pytest.approx([0, 0.10, 0.20, 0.20])
    assert p["losers"].to_list() == pytest.approx([0, -0.25, 95 / 120 - 1, 95 / 120 - 1])
    assert p["all"].to_list() == pytest.approx([(a + b) / 2 for a, b in zip(p["winners"], p["losers"])])


def test_conditions_at_entry_use_only_the_past():
    days = [date(2020, 1, 1) + timedelta(days=i) for i in range(260)]
    close = np.linspace(100, 200, 260)
    closes = {"X": pl.DataFrame({"date": days, "close": close})}
    trades = pl.DataFrame({"market": ["X"], "entry": [days[250]], "exit": [days[255]], "net": [0.01]})
    c = tr.conditions(trades, closes)
    assert c["prior_5d"][0] == pytest.approx(close[250] / close[245] - 1)
    assert c["vs_200d"][0] == pytest.approx(close[250] / close[51:251].mean() - 1)
    rets = close[231:251] / close[230:250] - 1
    assert c["vol_20d"][0] == pytest.approx(rets.std(ddof=1) * np.sqrt(252))
    later = closes["X"].with_columns(pl.when(pl.col("date") > days[250]).then(999.0).otherwise(pl.col("close")).alias("close"))
    assert tr.conditions(trades, {"X": later}).equals(c)        # bars after the entry change nothing


def test_groups_split_by_rank_into_equal_fifths_with_n_mean_and_t():
    value = list(range(10))
    net = [0.0, 0.02, 0.01, 0.03, 0.02, 0.04, 0.03, 0.05, 0.04, 0.06]
    g = tr.groups(value, net, k=5)
    assert g["n"].to_list() == [2] * 5
    assert g["mean"].to_list() == pytest.approx([0.01, 0.02, 0.03, 0.04, 0.05])
    assert g["t"][0] == pytest.approx(0.01 / (np.std([0.0, 0.02], ddof=1) / np.sqrt(2)))
    b = tr.groups(value, net, k=5, baseline=0.005)  # t against the review's baseline, not zero
    assert b["mean"].to_list() == pytest.approx([0.01, 0.02, 0.03, 0.04, 0.05])
    assert b["t"][0] == pytest.approx(0.005 / (np.std([0.0, 0.02], ddof=1) / np.sqrt(2)))


def test_by_year_and_rolling_band():
    trades = pl.DataFrame({"entry": [date(2000, 5, 1), date(2001, 3, 1), date(2001, 6, 1), date(2002, 1, 5),
                                     date(2003, 2, 2)],
                           "net": [0.10, 0.01, 0.03, -0.01, 0.02]})
    y = tr.by_year(trades)
    assert y["year"].to_list() == [2000, 2001, 2002, 2003]
    assert y["mean"].to_list() == pytest.approx([0.10, 0.02, -0.01, 0.02])
    last = tr.rolling(trades, years=3).filter(pl.col("year") == 2003)
    assert last["mean"][0] == pytest.approx(np.mean([0.01, 0.03, -0.01, 0.02])) and last["lo"][0] is None


def test_the_band_starts_at_ten_trades():
    x = np.array([0.01, 0.03, -0.01, 0.02, 0.0, 0.05, -0.04, 0.01, 0.02, 0.03])
    band = lambda n: tr.rolling(pl.DataFrame({"entry": [date(2001 + i % 3, 1, 1 + i) for i in range(n)], "net": x[:n]}), years=3)
    assert band(10)["hi"][0] - band(10)["mean"][0] == pytest.approx(2.262 * x.std(ddof=1) / np.sqrt(10), rel=1e-3)      # Student's t, 9 degrees of freedom
    assert band(9)["n"][0] == 9 and band(9)["hi"][0] is None


def test_a_tiny_loss_is_printed_as_zero_without_a_sign():
    assert (tr._pct(-0.00004), tr._pct(-0.0001)) == ("0.00%", "−0.01%")


def test_real_data_is_never_read_inside_the_tests(monkeypatch):
    monkeypatch.setenv("RESEARCH_TESTS", "1")
    with pytest.raises(RuntimeError):
        tr.load("I-041")


def test_exhibit4_without_an_author_sample_reports_all_trades(tmp_path):
    trades = pl.DataFrame({"market": ["A"] * 4, "entry": [date(2000, 12, 22), date(2001, 12, 21),
                                                           date(2002, 12, 23), date(2003, 12, 22)],
                           "exit": [date(2001, 1, 3)] * 4, "net": [0.02, 0.04, -0.01, 0.03]})
    s = tr.Study("I-000", "t", "t", trades, {}, 0.005, None)
    text = tr.exhibit4(s, tmp_path / "f.png")
    assert text.startswith("None of these markets is in the book: the average trade was +2.00% (4 trades)")
    assert "author's sample" not in text and "on 3 trades, too few for a 95% band" in text
    assert "No three years hold 10 trades (the most is 3), so the chart has no band" in text


@pytest.mark.parametrize("lo, hi, said", [(0.003, 0.02, True), (-0.02, 0.003, True), (0.006, 0.02, False)])
def test_a_band_that_reaches_the_baseline_is_read_for_the_reader(lo, hi, said):
    last = {"year": 2025, "mean": (lo + hi) / 2, "lo": lo, "hi": hi}
    s = tr.Study("I-000", "t", "t", None, {}, 0.005, None, baseline_is="an ordinary month")
    assert ("can't be told from ordinary trades" in tr._baseline_reading(last, s)) == (said and hi > 0.005)
    assert tr._baseline_reading(last, s).startswith("The baseline is +0.50% a trade (an ordinary month).")


def test_the_day_by_day_exhibit_says_how_many_trades_are_closed():
    assert tr._closed_by([7, 7, 7], 7) == "every trade is closed by then"
    assert tr._closed_by([5] * 9 + [12], 7) == "90% of trades are closed by then"


def test_double_sevens_lists_signal_days_and_leaves_europe_and_close_fills_out(tmp_path, monkeypatch):
    study, files, prices = tmp_path / "repl" / "double_sevens", tmp_path / "docs" / "files" / "I-073", tmp_path / "rt" / "d7_rt"
    for folder in (study, files, prices):
        folder.mkdir(parents=True)
    (study / "numbers.json").write_text('{"line_1": {"baseline_mean": 0.003}}')
    head = "ticker,market,group,fill,entry_signal,entry,exit_signal,exit,bars,ret,net\n"
    row = "{},m,{},{},2001-01-02,2001-01-03,2001-01-08,2001-01-09,4,0.011,0.01\n".format
    europe = "Europe and UK (local listings)"
    (files / "trades.csv").write_text(head + row("SPY", "US broad", "next open") + row("XLK", "US sectors", "next open")
                                      + row("L100", europe, "next open") + row("SP500", "Before the book", "close"))
    for ticker in ("SPY", "XLK"):
        (prices / f"{ticker}.csv").write_text("Date,Open,High,Low,Close,Volume\n2001-01-02,1,1,1,1,1\n")
    for name, folder in (("REPL", tmp_path / "repl"), ("DOCS", tmp_path / "docs"), ("RT", tmp_path / "rt")):
        monkeypatch.setattr(tr, name, folder)
    s = tr._i073()
    assert s.trades.rows() == [("SPY", date(2001, 1, 2), date(2001, 1, 8), 0.01)]
    assert sorted(s.pooled[1]["market"]) == ["SPY", "XLK"]
    assert s.baseline == 0.003


@pytest.mark.parametrize("best, said", [(0.0, True), (0.5, False), (-0.5, True)])
def test_exhibit3_says_when_no_bar_stands_out(tmp_path, best, said):
    days = [date(2000, 1, 3) + timedelta(days=i) for i in range(400)]
    closes = pl.DataFrame({"date": days, "close": [100 + (i * 7919 % 13) + i / 10 for i in range(400)]})
    entries = days[250:300]
    net = [0.01 * (-1) ** i + (best if i < 25 else 0) for i in range(50)]
    trades = pl.DataFrame({"market": ["A"] * 50, "entry": entries, "exit": days[251:301], "net": net})
    text = tr.exhibit3(tr.Study("I-000", "t", "t", trades, {"A": closes}, 0.0, None), tmp_path / "f.png")
    assert ("No bar here is dark: none is two standard errors above the baseline." in text) == said


def test_funds_set_against_one_market_get_no_t_and_the_right_number_of_bars(tmp_path):
    """SPY's calm baseline can't say how sure a wild fund's bar is."""
    trades = pl.DataFrame({"market": ["SPY"], "entry": [date(2020, 1, 2)], "exit": [date(2020, 1, 9)], "net": [0.01]})
    alone = tr.Study("I-000", "t", "t", trades, {}, 0.005, None)
    pooled = tr.Study("I-000", "t", "t", trades, {}, 0.005, None, pooled=("all funds", trades, {}), extra={"RSI": None})
    assert "t of 2 or more" in tr._how_to_read(alone, 3) and "Among 15 bars" in tr._how_to_read(alone, 3)
    assert "SPY's ordinary trade" in tr._how_to_read(pooled, 3) and "t of 2" not in tr._how_to_read(pooled, 3)
    assert "Among 20 bars" in tr._how_to_read(pooled, 3)
    assert "from the entry close" in tr._how_to_read(alone, 2)
