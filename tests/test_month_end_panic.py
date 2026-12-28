"""I-029: the two readings of the end-of-month panic, the judge, the figures beside the verdict and the two-engine comparison, on made-up prices."""
import importlib.util
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

STUDY = Path(__file__).resolve().parents[1] / "replications" / "month_end_panic"
OWN_NAMES = ("rules", "run", "checks", "compare")                # other studies have modules with these names


@pytest.fixture(scope="module")
def study():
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


def bars(*rows):
    """rows: (day, open, close)."""
    return pl.DataFrame({"date": [date.fromisoformat(d) for d, _, _ in rows], "open": [float(o) for _, o, _ in rows], "close": [float(c) for *_, c in rows]})


def january(open_, close, last="2024-01-31", next_day="2024-02-01"):
    return bars(("2024-01-30", 100, 100), (last, open_, close), (next_day, 102, 103))


@pytest.mark.parametrize("daily, from_close, from_open", [
    (january(100, 98), 1, 1),
    (january(98.5, 98), 1, 0),                                      # opened low, so most of the fall came overnight
    (january(101, 99.5), 0, 1),                                     # opened high, and fell from there
    (january(100, 99.01), 0, 0),                                    # 0.99%
    (january(100, 99), 1, 1),                                       # exactly 1%
    (bars(("2024-01-16", 100, 100), ("2024-01-17", 100, 98), ("2024-01-18", 99, 99)), 0, 0),    # not a month's last day
    (january(100, 98, next_day="2024-02-07"), 1, 1),                # the new month's first days are missing
    (january(100, 98, next_day="2025-01-02"), 1, 1),                # the same month, a year later
    (january(100, 98).head(2), 0, 0)])                              # the file ends on the signal: no next open yet
def test_which_nights_are_held(study, daily, from_close, from_open):
    assert [study["rules"].trades(daily, r).height for r in ("from_close", "from_open")] == [from_close, from_open]


def test_a_fall_of_exactly_one_percent_counts_whatever_the_price(study):
    prices = range(1, 2000)                                         # one month for each whole price, falling exactly 1% on its last day
    rows = [(f"{1900 + p // 12}-{p % 12 + 1:02d}-{day}", p, c) for p in prices for day, c in ((27, p), (28, round(p * 0.99, 2)))]
    d = bars(*rows, ("2090-01-02", 1, 1))
    for reading in ("from_close", "from_open"):
        assert study["rules"].trades(d, reading).height == len(prices), reading


def test_a_trade_runs_from_the_close_to_the_next_open(study):
    t = study["rules"].trades(january(100, 96), "from_close").row(0, named=True)
    assert (t["entry"], t["exit"]) == (date(2024, 1, 31), date(2024, 2, 1)) and t["ret"] == pytest.approx(102 / 96 - 1)


def walk(n=1500, seed=29, first=date(2000, 1, 3)):
    rng = np.random.default_rng(seed)
    days = [first + timedelta(days=i) for i in range(int(n * 1.5)) if (first + timedelta(days=i)).weekday() < 5][:n]
    close = 100 * np.cumprod(1 + rng.normal(0, 0.015, n))
    open_ = np.concatenate([[100], close[:-1]]) * (1 + rng.normal(0, 0.005, n))
    return pl.DataFrame({"date": days, "open": open_, "close": close, "high": np.maximum(open_, close) * 1.002, "low": np.minimum(open_, close) * 0.998})


def test_no_signal_uses_a_later_price(study):
    """Cut the file the day after a month's end: every signal up to that month's end is the same."""
    d = walk()
    for cut in [i + 2 for i in range(200, 1400) if d["date"][i].month != d["date"][i + 1].month]:
        whole, part = (study["rules"].signals(x).select("date", "from_close", "from_open") for x in (d, d.head(cut)))
        assert whole.head(cut - 1).equals(part.head(cut - 1))


def test_the_baseline_is_every_night_at_no_cost(study):
    nights = study["rules"].every_night(walk())
    s = study["run"].against_any_night(nights, "from_close")
    assert nights.height == 1499 and s["baseline_mean"] == pytest.approx(nights["ret"].mean())
    assert s["cases"] == nights.filter("from_close").height > 5 and s["trade_mean"] == pytest.approx(nights.filter("from_close")["ret"].mean() - 0.0005)


def test_the_judge(study):
    s = study["run"].summary(np.array([0.01, 0.03]), np.array([0.0, 0.01, 0.02]))
    a, b = 0.0002 / 2, 0.0001 / 3
    assert (s["edge"], s["welch_t"], s["smallest_detectable"]) == pytest.approx((0.01, 0.01 / np.sqrt(a + b), 2.84 * np.sqrt(a + b)))
    assert s["edge_high"] - s["edge"] == pytest.approx(np.sqrt(a + b) * study["run"].student.ppf(0.975, (a + b) ** 2 / (a ** 2 + b ** 2 / 2)))
    judge = lambda **k: study["run"].verdict({"cases": 44, "edge": 0.004, "welch_t": 2.5} | k)  # noqa: E731
    assert [judge(), judge(welch_t=1.9), judge(edge=0.0029), judge(edge=0.0), judge(cases=29)] == [
        "Tradeable", "Marginal", "Marginal", "Avoid", "too few trades"]


def test_the_periods_meet_and_dont_overlap(study):
    days = [date(1999, 3, 9), date(1999, 3, 10), date(2003, 6, 30), date(2003, 7, 1)]
    nights = pl.DataFrame({"entry": days})
    run = study["run"]
    assert [part(nights)["entry"].to_list() for part in (run.before_qqq, run.in_book, run.after_book)] == [days[:1], days[1:3], days[3:]]


def test_leaving_out_the_best_and_the_worst(study):
    nights = study["rules"].every_night(walk())
    rets = np.sort(nights.filter("from_close")["ret"].to_numpy())
    best, worst = study["checks"].without(nights, "from_close", best=2), study["checks"].without(nights, "from_close", worst=2)
    assert best["trade_mean"] == pytest.approx(rets[:-2].mean() - 0.0005) and worst["trade_mean"] == pytest.approx(rets[2:].mean() - 0.0005)


def test_close_calls_sit_on_either_side_of_the_line(study):
    ends = [("2004-01-30", 99.0), ("2004-02-27", 98.95), ("2004-03-31", 98.89), ("2004-04-30", 99.05), ("2004-05-28", 99.15)]
    rows = []
    for d, c in ends:
        rows += [(str(date.fromisoformat(d) - timedelta(days=1)), 100, 100), (d, 100, c)]
    got = study["checks"].close_calls(bars(*rows, ("2004-06-01", 100, 100)), "from_close")
    assert got == {"signals": 3, "signalled_by_less": 2, "missed_by_less": 1}


def later_walk():
    return walk(first=date(2004, 1, 5))


def test_the_harder_comparisons(study):
    d = later_walk()
    nights = study["rules"].every_night(d)
    y = study["checks"].yardsticks(d, "from_close")
    ends = nights.filter("month_end")
    assert y["every month's last night"]["baseline_mean"] == pytest.approx(ends["ret"].mean())
    assert y["the month-ends that did not signal"]["baseline_mean"] == pytest.approx(ends.filter(~pl.col("from_close"))["ret"].mean())
    assert y["every night after a fall of 1%"]["baseline_mean"] == pytest.approx(nights.filter(pl.col("move_from_close") <= -0.01)["ret"].mean())


def test_the_other_fills_move_the_trade_and_the_ordinary_night_alike(study):
    d = later_walk()
    o, c, h, low = (d[k].to_list() for k in ("open", "close", "high", "low"))
    want = {"the next close": c[1] / c[0], "the next open to that day's close": c[1] / o[1], "the day's high to the next day's low": low[1] / h[0]}
    for fill, first in want.items():
        assert study["checks"].other_fill(d, fill)["ret"][0] == pytest.approx(first - 1), fill


def test_the_portfolio_earns_only_on_the_nights_it_holds(study):
    d = later_walk()
    nights = study["rules"].every_night(d)
    p = study["checks"].as_a_portfolio(nights, study["checks"].other_fill(d, "the next close"), "from_close")
    held = nights.filter("from_close")["ret"].to_numpy()
    assert p["nights_held"] == len(held) and p["rule"]["growth"] == pytest.approx(np.prod(1 + held - 0.0005))
    assert p["held"]["growth"] == pytest.approx(d["close"][-1] / d["close"][0])


def test_the_chance_to_pass(study):
    chance = study["checks"].chance_to_pass
    assert chance(0.003, 0.0010) == pytest.approx(0.5)              # on the edge line
    assert chance(0.004, 0.0020) == pytest.approx(0.5)              # on the t line, the higher of the two here
    assert chance(0.0, 0.0010) < 0.01


def engines(**change):
    py = pl.DataFrame({"market": ["QQQ"], "entry": [date(2020, 9, 30)], "exit": [date(2020, 10, 1)], "ret": [0.02], "net": [0.0195]})
    rt = {"Symbol": "QQQ", "DateIn": date(2020, 9, 30), "DateOut": date(2020, 10, 1), "PriceIn": 100.0, "PriceOut": 102.0, "PctGain": "1.95%",
          "Side": "Long", "Reason": "exit rule"} | change
    return py, pl.DataFrame({k: [v] for k, v in rt.items()})


@pytest.mark.parametrize("change, kinds", [
    ({}, []), ({"PriceOut": 102.02}, ["return before costs"]), ({"PctGain": "2.00%"}, ["return after costs"]), ({"Side": "Short"}, ["side"]),
    ({"DateOut": date(2020, 10, 2)}, ["exit day"]), ({"DateIn": date(2020, 9, 29)}, ["in one engine only"]), ({"Symbol": "SPY"}, ["in one engine only"]),
    ({"Reason": "end of test"}, ["in one engine only"])])
def test_each_kind_of_disagreement_is_found(study, change, kinds):
    _, found = study["compare"].disagreements(*engines(**change))
    assert [k for k, rows in found.items() if rows.height] == kinds
