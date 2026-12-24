"""tools/reader.py: ordinary price files read, misleading ones refused in plain words, trades compared with RealTest's."""
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import reader  # noqa: E402


def test_prices_on_two_bases_are_refused(tmp_path):
    (tmp_path / "MIXED.csv").write_text("Date,Open,High,Low,Close\n2025-01-02,100,101,99,50\n")
    with pytest.raises(reader.BadPrices, match="adjusted the same way"):
        reader.read_prices(tmp_path / "MIXED.csv", needed=("open", "close"))


def trades():
    return pl.DataFrame({"rule": ["a", "b"], "market": ["spy", "spy"], "entry": [date(2025, 1, 2)] * 2,
                         "exit": [date(2025, 1, 9)] * 2, "ret": [0.10, -0.10]})


def realtest(path, *changes, reason="exit rule"):
    text = ("Strategy,Symbol,Side,DateIn,PriceIn,DateOut,PriceOut,Reason\n"
            "a,SPY,Long,2025-01-02,100,2025-01-09,110,exit rule\n"
            f"b,SPY,Short,2025-01-02,100,2025-01-09,110,{reason}\n")
    for old, new in changes:
        text = text.replace(old, new)
    path.write_text(text)
    return reader.realtest_trades(path)


def test_long_and_short_trades_are_compared_rule_by_rule(tmp_path):
    assert reader.differences(trades(), realtest(tmp_path / "t.csv")) == []
    assert "exit" in reader.differences(trades(), realtest(tmp_path / "t.csv", ("a,SPY,Long,2025-01-02,100,2025-01-09", "a,SPY,Long,2025-01-02,100,2025-01-10")))[0]
    assert "return" in reader.differences(trades(), realtest(tmp_path / "t.csv", ("Short", "Long")))[0]


@pytest.mark.parametrize("reason", ["end of test", "end of data"])
def test_a_trade_realtest_still_holds_is_left_out(tmp_path, reason):
    assert reader.differences(trades(), realtest(tmp_path / "t.csv", reason=reason)) == ["b SPY 2025-01-02: only in Python"]


@pytest.mark.parametrize("text, order, message", [
    ("Date,Open,Close\n01/31/25,1,1\n", "MDY", "can't read the date"),
    ("Date,Open,Close\n2025-01-02,2,1\n2025-01-03,2,1\n", "YMD", "the opens are mostly"),
    ("Date,Open,High,Low,Close\n2025-01-02,3,2,1,1.5\n", "YMD", "the open is outside"),
    ("Date,Open,Close\n2025-01-02,,1\n", "YMD", "no open on 2025-01-02")])
def test_prices_that_would_mislead_are_refused(tmp_path, text, order, message):
    (tmp_path / "BAD.csv").write_text(text)
    with pytest.raises(reader.BadPrices, match=message):
        reader.read_prices(tmp_path / "BAD.csv", order, ("open", "close"))


def prices(path, n=400, swing=0.08, odd=0, start=date(2024, 1, 1), by=1.05):
    """Opens at the previous close, in a market that moves by `swing` a day; the first `odd` opens above the high."""
    close = 100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, swing, n)))
    opened = np.r_[100, close[:-1]]
    high, low = np.maximum(opened, close), np.minimum(opened, close)
    opened[:odd] = high[:odd] * by
    pl.DataFrame({"Date": [start + timedelta(days=i) for i in range(n)], "Open": opened, "High": high, "Low": low,
                  "Close": close}).write_csv(path)
    return path


def test_a_wild_market_or_an_odd_open_is_still_read(tmp_path, capsys):
    for swing in (0.05, 0.08, 0.12):
        assert reader.read_prices(prices(tmp_path / "ALT.csv", swing=swing), needed=("open", "close")).height == 400
    assert capsys.readouterr().out == ""
    assert reader.read_prices(prices(tmp_path / "OLD.csv", odd=2), needed=("open", "close")).height == 400
    assert "the open is outside the day's high and low on 2024-01-01 and 1 other days" in capsys.readouterr().out
    with pytest.raises(reader.BadPrices, match="adjusted the same way"):
        reader.read_prices(prices(tmp_path / "BAD.csv", odd=20), needed=("open", "close"))
    with pytest.raises(reader.BadPrices, match="adjusted the same way"):
        reader.read_prices(prices(tmp_path / "FAR.csv", odd=1, by=1.5), needed=("open", "close"))


def opens_on_another_basis(path, factor, newest_first):
    d = pl.read_csv(prices(path, n=2500, swing=0.01)).select("Date", pl.col("Open") * pl.Series(factor), "Close")
    d.sort("Date", descending=newest_first).write_csv(path)
    return path


@pytest.mark.parametrize("newest_first", [False, True])
@pytest.mark.parametrize("where", ["oldest", "newest"])
def test_opens_on_another_basis_for_part_of_the_file_are_refused(tmp_path, newest_first, where):
    """The oldest 30% only shows in the oldest year; the newest 70% only in the whole file."""
    old = np.arange(2500) < 750
    factor = np.where(old if where == "oldest" else ~old, 1.1, 1.0)
    with pytest.raises(reader.BadPrices, match="opens are mostly"):
        reader.read_prices(opens_on_another_basis(tmp_path / "X.csv", factor, newest_first), needed=("open", "close"))


def test_a_short_wild_file_is_not_called_another_basis(tmp_path):
    for seed in range(30):
        opened = 100 * np.exp(np.random.default_rng(seed).normal(0, 0.08, 20))
        pl.DataFrame({"Date": [date(2024, 1, 1) + timedelta(days=i) for i in range(20)], "Open": opened,
                      "Close": np.full(20, 100.0)}).write_csv(tmp_path / "NEW.csv")
        assert reader.read_prices(tmp_path / "NEW.csv", needed=("open", "close")).height == 20


def test_prices_before_1900_are_left_out(tmp_path, capsys):
    d = reader.read_prices(prices(tmp_path / "DOW.csv", start=date(1899, 12, 1)))
    assert d["date"][0] == date(1900, 1, 1) and "31 rows before 1900" in capsys.readouterr().out
    (tmp_path / "HOLE.csv").write_text("Date,Open,Close\n1899-12-29,,1\n1900-01-02,1,1\n")
    assert reader.read_prices(tmp_path / "HOLE.csv", needed=("open", "close")).height == 1


def test_rows_without_a_close_are_left_out_and_counted(tmp_path, capsys):
    (tmp_path / "SPY.csv").write_text("Date,Close\n2025-01-02,1\n2025-01-03,\n2025-01-06,null\n2025-01-07,2\n")
    assert reader.read_prices(tmp_path / "SPY.csv")["date"].to_list() == [date(2025, 1, 2), date(2025, 1, 7)]
    assert "SPY.csv: rows left out for having no close: 2, the first on 2025-01-03" in capsys.readouterr().out


def test_the_first_row_without_a_close_is_the_earliest_and_a_row_of_spaces_is_no_row(tmp_path, capsys):
    (tmp_path / "SPY.csv").write_text("Date,Close\n2025-01-07,2\n2025-01-06,\n2025-01-03,\n2025-01-02,1\n , \n")
    assert reader.read_prices(tmp_path / "SPY.csv").height == 2
    assert "no close: 2, the first on 2025-01-03" in capsys.readouterr().out


def test_two_files_for_one_market_are_refused(tmp_path):
    for name in ("BRK B.csv", "brk_(b.csv"):
        (tmp_path / name).write_text("Date,Close\n2025-01-02,1\n")
    with pytest.raises(reader.BadPrices, match="two files for"):
        reader.read_markets(reader.price_files([tmp_path]), "YMD", ("close",))


def test_the_made_up_prices_give_way_to_the_readers_own(tmp_path, capsys):
    for name in ("MADE_UP_1.csv", "SPY.csv"):
        (tmp_path / name).write_text("Date,Close\n2025-01-02,1\n")
    assert [f.name for f in reader.price_files([tmp_path])] == ["SPY.csv"]
    assert "Move them out" in capsys.readouterr().out


@pytest.mark.parametrize("column", ["Adj Close", "adj_close", "Adjusted Close"])
def test_what_the_reader_must_know_is_said(tmp_path, capsys, column):
    (tmp_path / "SPY.csv").write_text(f"Date,Close,{column}\n2025-01-02,100,50\n2025-02-03,101,101\n")
    reader.read_markets(reader.price_files([tmp_path]), "YMD", ("close",))
    said = capsys.readouterr().out
    assert f"leaves {column} out" in said and "RealTest may use it" in said and "no prices between 2025-01-02 and 2025-02-03" in said
