"""I-041: the figures reported beside the verdict (checks.py), the cut-date check, and the open trade, on built prices."""
import importlib
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "rsi_powerzones"
SHARED_NAMES = ("rules", "run", "checks", "no_future")          # other studies have modules of the same names


@pytest.fixture(scope="module")
def study():
    before = {n: sys.modules.pop(n, None) for n in SHARED_NAMES}
    sys.path.insert(0, str(STUDY))
    yield {n: importlib.import_module(n) for n in SHARED_NAMES}
    sys.path.remove(str(STUDY))
    for n in SHARED_NAMES:
        sys.modules.pop(n, None)
        if before[n] is not None:
            sys.modules[n] = before[n]


def bars(closes, start=date(2018, 1, 1)):
    c = [float(x) for x in closes]
    return pl.DataFrame({"date": [start + timedelta(days=i) for i in range(len(c))], "open": c, "high": c, "low": c, "close": c})


RISING = [100 + i for i in range(250)]


def test_the_close_that_puts_rsi_on_the_line(study):
    closes = RISING + [345, 341, 338, 344]
    limit = study["checks"].close_for_rsi(closes, 55)
    rsi = lambda last: study["rules"].wilder_rsi(closes[:-1] + [last], 4)[-1]  # noqa: E731
    assert rsi(limit) == pytest.approx(55, abs=1e-6) and rsi(limit - 0.01) < 55 < rsi(limit + 0.01)


def test_two_units_count_twice_per_dollar(study):
    got = study["checks"].per_dollar([0.03, 0.00, 0.01], [1, 2, 2], [0.001, 0.003])
    assert got["mean"] == pytest.approx((0.03 + 0.00 * 2 + 0.01 * 2) / 5) and got["edge"] == pytest.approx(got["mean"] - 0.002)


def test_the_first_unit_alone_uses_the_first_buy_and_the_sale(study):
    d = bars([100, 90, 99])
    t = pl.DataFrame({"entry": [d["date"][0]], "added": [d["date"][1]], "exit": [d["date"][2]], "net": [0.5]})
    assert study["checks"].first_unit_only(d, t, 0.0005)["net"][0] == pytest.approx(-0.01 - 0.001)


def test_two_units_at_once_when_the_first_signal_is_already_deep(study):
    d = bars(RISING + [345, 335, 320, 360])
    every = study["rules"].trades(d)
    assert every.height == 1 and study["rules"].wilder_rsi(d["close"])[-2] < 25
    first = every["entry"][0]
    deep = study["rules"].wilder_rsi(d["close"])[d["date"].to_list().index(first)] < 25
    got = study["checks"].both_units_at_once(d, every, 0.0).row(0, named=True)
    alone = study["checks"].first_unit_only(d, every, 0.0)["net"][0]
    assert got["units"] == 2 and got["net"] == pytest.approx(alone if deep else every["ret"][0])


def test_every_unit_is_set_against_holds_of_its_own_length(study):
    d = bars([100 + i for i in range(300)])
    close = d["close"].to_list()
    row = lambda a, b, c: {"entry": d["date"][a], "added": d["date"][b] if b else None, "exit": d["date"][c], "units": 2 if b else 1, "ret": 0.0, "net": -0.001}  # noqa: E731
    t = pl.DataFrame([row(250, 252, 255), row(260, None, 262)], infer_schema_length=None)
    usual = lambda n: np.mean([close[i + n] / close[i] - 1 for i in range(199, 300 - n)])  # noqa: E731
    want = [close[255] / close[250] - 1 - usual(5), close[255] / close[252] - 1 - usual(3), close[262] / close[260] - 1 - usual(2)]
    assert study["checks"].per_dollar_own_length(d, t, date(2018, 1, 1))["edge"] == pytest.approx(np.mean(want) - 0.001)


def test_overlap_widens_the_t_and_one_day_holds_leave_it_alone(study):
    pool, sample = np.repeat([0.01, -0.01, 0.02, -0.02], 10), np.array([0.03, 0.01, 0.02])
    t = study["checks"].t_with_overlap
    plain = (sample.mean() - pool.mean()) / np.sqrt(sample.var(ddof=1) / 3 + pool.var() / len(pool))
    assert t(sample, pool, 1) == pytest.approx(plain) and 0 < t(sample, pool, 5) < plain


def test_the_shifts_keep_the_signals_spacing(study):
    p = study["checks"].spacing_kept_p
    assert p([True, True, False, False], [2.0, 2.0, 0.0, 0.0]) == pytest.approx(1 / 4)
    assert p([True, False, True, False], [1.0, 0.0, 1.0, 0.0]) == pytest.approx(2 / 4)


def test_mixed_fills_take_the_next_days_open(study):
    d = bars([100, 90, 99, 99]).with_columns(open=pl.Series([100.0, 102.0, 91.0, 97.0]))
    t = pl.DataFrame({"entry": [d["date"][0]], "added": [d["date"][1]], "exit": [d["date"][2]]})
    fill = lambda buy, sell: study["checks"].mixed_fill(d, t, 0.0, buy, sell)  # noqa: E731
    assert fill("close", "close") == pytest.approx(np.mean([99 / 100 - 1, 99 / 90 - 1]))
    assert fill("open", "open") == pytest.approx(np.mean([97 / 102 - 1, 97 / 91 - 1]))


def test_each_trade_against_holds_of_its_own_length(study):
    d = bars([100 * 1.01 ** i for i in range(260)], start=date(2017, 6, 1))
    t = pl.DataFrame({"bars": [1, 3], "net": [0.02, 0.05]})
    assert study["checks"].own_length(d, t, date(2018, 1, 1))["edge"] == pytest.approx(np.mean([0.02 - 0.01, 0.05 - (1.01 ** 3 - 1)]))


def test_the_exit_after_any_uptrend_day_is_a_later_one(study):
    d = bars(RISING + [345, 341, 338, 352, 353])
    got = study["checks"].same_exit(d, d["date"][250], d["date"][254], 0.0)
    assert got.to_list() == pytest.approx([352 / 345 - 1, 352 / 341 - 1, 352 / 338 - 1, 353 / 352 - 1])


def test_idle_cash_earns_the_bill_rate(study):
    day = [date(2020, 1, 2)]
    r = study["checks"].over_bills(pl.DataFrame({"date": day, "ret": [0.01], "invested": [0.5]}), pl.DataFrame({"date": day, "rf": [0.0002]}))
    assert r["with_cash"][0] == pytest.approx(0.0101) and r["excess"][0] == pytest.approx(0.0099)      # the same less the bill rate


def test_fifths_are_lowest_first(study):
    assert study["checks"].fifths([5, 4, 3, 2, 1], [50, 40, 30, 20, 10]) == [10, 20, 30, 40, 50]


def test_the_open_trade_is_listed_only_when_asked(study):
    d = bars(RISING + [345, 341])
    now = study["rules"].trades(d, still_open=True)
    assert study["rules"].trades(d).is_empty() and now.height == 1 and now["exit"][0] is None


def test_the_cut_date_check_catches_a_planted_peek(study):
    rng = np.random.default_rng(7)
    n = study["no_future"]
    d = bars(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, 1500)))).with_columns(RealClose=pl.col("close"))
    none = pl.DataFrame(schema={"date": pl.Date, "div": pl.Float64})
    assert sum(n.changed(d, none, n.honest)) == 0 < sum(n.changed(d, none, n.peeker))
