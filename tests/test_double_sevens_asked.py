"""I-073's seven later questions: each function against a plain loop on built prices, and the page's sentences against asked.json."""
import importlib
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "replications" / "double_sevens"
OWN = ("data", "engine", "classes", "asked", "page_tables")


@pytest.fixture(scope="module")
def asked():
    before = {name: sys.modules.pop(name, None) for name in OWN}
    sys.path.insert(0, str(CODE))
    yield importlib.import_module("asked")
    sys.path.remove(str(CODE))
    for name in OWN:
        sys.modules.pop(name, None)
        if before[name] is not None:
            sys.modules[name] = before[name]


def walk(n=900, seed=3, drift=0.0004):
    return 100 * np.exp(np.cumsum(np.random.default_rng(seed).normal(drift, 0.01, n)))


def test_a_side_of_the_average_is_a_plain_comparison_from_day_200(asked):
    c = walk()
    above, below, none = asked.side_of(c, 50), asked.side_of(c, 50, False), asked.side_of(c, 0)
    for k in range(len(c)):
        average = c[max(0, k - 49):k + 1].mean()
        assert above[k] == (k >= 199 and c[k] > average)
        assert below[k] == (k >= 199 and c[k] < average)
        assert none[k] == (k >= 199)


def test_the_mirror_sells_at_the_7_day_high_and_buys_back_at_the_7_day_low(asked):
    c = walk()
    state = asked.side_of(c, 200, False)
    expected, k = [], 6
    while k < len(c):
        if state[k] and c[k] == c[k - 6:k + 1].max():
            out = next((j for j in range(k + 1, len(c)) if c[j] == c[j - 6:j + 1].min()), None)
            if out is None:
                break
            expected.append((k, out))
            k = out
        k += 1
    assert expected and asked.positions(c, state, short=True) == expected


def test_a_short_position_gains_what_the_price_loses_and_pays_the_cost_twice(asked):
    price = np.array([100.0, 90.0, 99.0, 99.0])
    net, edge = asked.against_stretches([(0, 1)], price, np.array([0, 1]), sign=-1, cost=0.001)
    assert net[0] == pytest.approx(0.10 - 0.002)
    assert edge[0] == pytest.approx(0.098 - np.mean([0.10, -0.10]))         # the usual one-bar short: +10%, then -10%


def test_a_basket_is_the_rule_at_the_next_open_against_stretches_from_its_own_side(asked):
    c, days = walk(1200, 5), np.arange(np.datetime64("2007-01-01"), np.datetime64("2007-01-01") + 1200)
    fund = {"date": days, "open": c * 1.001, "close": c}
    asked.classes.members, asked.classes.fund = (lambda cls: ["A"]), (lambda tk: fund)
    got = asked.basket("SPY", 200, above=False)
    state, o = asked.side_of(c, 200, False), fund["open"]
    on = state & (days >= np.datetime64("2008-01-01"))
    t = [(i, j) for i, j in asked.positions(c, state) if on[i] and j + 1 < len(c)]
    net = [o[j + 1] / o[i + 1] - 1 - 0.001 for i, j in t]
    usual = lambda h: np.mean([o[d + 1 + h] / o[d + 1] - 1 for d in np.flatnonzero(on) if d + 1 + h < len(o)])
    assert got["n"] == len(t) > 5
    assert got["mean"] == pytest.approx(np.mean(net)) and got["worst"] == pytest.approx(min(net))
    assert got["edge"] == pytest.approx(np.mean([r - usual(j - i) for r, (i, j) in zip(net, t)]))


def test_the_week_of_a_meeting_runs_monday_to_sunday_and_splits_years_correctly(asked):
    a, b, c = asked.weeks(["2024-12-30", "2025-01-03", "2025-01-06"])
    assert a == b != c


def test_a_decision_day_is_the_open_to_open_that_holds_the_announcement(asked):
    days, opens = np.arange(np.datetime64("2024-01-01"), np.datetime64("2024-01-08")), np.array([1.0, 2, 4, 4, 8, 8, 8])
    got = asked.open_days([(0, 2), (3, 5)], opens, days, [np.datetime64("2024-01-02")])
    assert got == ([1.0], [0.0, 0.0, 0.0], [2], [2])


def test_a_foreign_buyer_pays_dollars_at_the_last_known_rate(asked):
    fx = pl.DataFrame({"date": ["2024-01-02", "2024-01-04"], "EURUSD": [1.25, 1.0], "USDJPY": [100.0, 150.0]}).with_columns(pl.col("date").str.to_date())
    days = np.array(["2024-01-02", "2024-01-03", "2024-01-04"], "datetime64[D]")
    assert asked.rate(fx, "EURUSD", days).tolist() == [0.8, 0.8, 1.0]
    assert asked.rate(fx, "USDJPY", days).tolist() == [100, 100, 150]


def test_one_close_later_moves_both_fills_and_nothing_else(asked):
    c, days = walk(), np.arange(np.datetime64("2000-01-01"), np.datetime64("2000-01-01") + 900)
    state = asked.side_of(c, 200)
    got = asked.at_the_close(c, days, state, "2000-01-01", "2010-01-01")
    t = asked.positions(c, state)
    assert got["wait 0"]["mean"] == pytest.approx(np.mean([c[j] / c[i] - 1 - 0.001 for i, j in t]))
    assert got["wait 1"]["mean"] == pytest.approx(np.mean([c[j + 1] / c[i + 1] - 1 - 0.001 for i, j in t if j + 1 < len(c)]))


def test_the_mix_is_the_average_move_of_the_shares_that_traded(asked):
    shares = pl.DataFrame({"date": ["1962-01-02", "1962-01-03", "1962-01-04"] * 2, "ticker": ["A"] * 3 + ["B"] * 3,
                           "close": [10.0, 11.0, 11.0, 20.0, 20.0, 30.0], "volume": [5.0, 5.0, 0.0, 5.0, 5.0, 5.0]}).with_columns(pl.col("date").str.to_date())
    _, level = asked.equal_mix(shares)
    assert level[1] / level[0] == pytest.approx(1.05) and level[2] / level[1] == pytest.approx(1.5)


def test_a_day_decided_early_uses_only_earlier_closes_and_the_price_then(asked):
    c = walk()
    early = c * np.exp(np.random.default_rng(9).normal(0, 0.002, len(c)))
    into, leave, up = asked.decided_early(c, early)
    for k in range(200, len(c)):
        is_up = early[k] > (c[k - 199:k].sum() + early[k]) / 200
        assert up[k] == is_up and into[k] == (is_up and early[k] <= c[k - 6:k].min()) and leave[k] == (early[k] >= c[k - 6:k].max())
    into, leave, _ = asked.decided_early(c, c)                               # seeing the close itself is the rule
    assert (into[200:] == (asked.eng.at_low(c) & asked.side_of(c, 200))[200:]).all()


def test_the_result_file_holds_the_judged_rule_as_the_rest_of_the_study_has_it():
    found, page = (json.loads((CODE / f).read_text()) for f in ("asked.json", "page.json"))
    one = page["same_length"]["lines"]["line_1"]
    close_to = lambda x: pytest.approx(x, abs=1e-5)               # SPY sits in two dated copies, a hair apart
    for same in (found["averages"]["SPY"]["200"]["above"], found["currencies"]["US dollar"]):
        assert same["n"] == one["n"] and same["edge"] == close_to(one["edge"])
    before = page["same_length"]["lines"]["to 2007"]
    assert found["averages"]["SPY to 2007"]["200"]["above"]["edge"] == close_to(before["edge"])
    fed = found["fed"]["SPY"]
    assert fed["fed week"]["n"] + fed["other week"]["n"] == one["n"]


def test_the_meetings_are_the_scheduled_ones():
    days = (CODE / "fed_meetings.csv").read_text().split()[1:]
    per_year = {y: sum(d.startswith(str(y)) for d in days) for y in range(2008, 2027)}
    assert days == sorted(set(days)) and per_year.pop(2020) == 7 and per_year.pop(2026) == 7     # March 2020 cancelled; prices end 1 December
    assert set(per_year.values()) == {8} and all(np.datetime64(d).astype(object).weekday() < 5 for d in days)


def test_the_pages_sentences_quote_the_result_file(asked):
    tables = importlib.import_module("page_tables")
    pct, num = tables.pct, tables.num
    words = " ".join((ROOT / "docs" / "reviews" / "I-073.md").read_text(encoding="utf-8").split())
    found = json.loads((CODE / "asked.json").read_text())
    spy, shares, early = (found["averages"][k] for k in ("SPY", "Equity", "SPY to 2007"))
    a, b, none, short = spy["200"]["above"], spy["200"]["below"], spy["0"]["above"], found["mirror"]["SPY"]["below"]
    middle = [spy[n]["above"]["edge"] for n in ("100", "150", "200", "250", "300")]
    fed, old, close = found["fed"], found["before_1993"], found["close"]
    late = {k: v["wait 0"]["edge"] for k, v in old["1982 to 1992"].items()}
    for sentence in (
            f"adds between {pct(min(middle))} and {pct(max(middle))}", f"The 20-day average has a t of {num(spy['20']['above']['t'])}",
            f"{pct(early['20']['above']['edge'])} with 20 days and {pct(early['250']['above']['edge'])} with 250",
            f"The gain falls to {pct(none['edge'])}, and the worst trade goes from {pct(a['worst'], 1)} to {pct(none['worst'], 1)}",
            f"{pct(b['mean'])} a trade on SPY, against {pct(a['mean'])} above it",
            f"it was {pct(shares['200']['below']['mean'])} and {pct(shares['200']['above']['mean'])}", f"instead of on any other day added only {pct(shares['200']['below']['edge'])}",
            f"SPY had only {b['n']} trades below it", f"in profit {round(short['win'] * 100)} times in 100 on SPY and still lost {-short['mean']:.2%} each",
            f"There were {fed['meetings']} scheduled meetings", f"has a t of {num(fed['SPY']['difference_t'])} on SPY and {num(fed['Equity']['difference_t'])}",
            f"{fed['SPY']['fed week']['n']} SPY trades whose signal came in the week of a decision made {pct(fed['SPY']['fed week']['mean'])}",
            f"on a decision day it made {pct(fed['SPY while open']['decision_day'])} on average, on any other day {pct(fed['SPY while open']['other_day'])}",
            f"{num(fed['SPY while open']['held_with'], 1)} days against {num(fed['SPY while open']['held_without'], 1)}",
            f"{late['same trades on the future'] - late['index']:.2%} better on it than on the index",
            f"{num(old['big shares']['1963 to 1992']['carry'])} against {num(old['index']['1963 to 1992']['carry'])}",
            f"Of the {close['min5']['of']} true entries, you make {close['min5']['same_day']} on the right day", f"was {close['min5']['typical_gap']:.2%} away"):
        assert sentence in words, sentence
    assert all(s[side]["mean"] < 0 for s in found["mirror"].values() for side in s)            # "It lost money in all five groups"
    assert max(s["t"] for s in found["currencies"].values()) < 2                                # "within luck, in all six currencies"
    assert all(s["mean"] > found["currencies"]["US dollar"]["mean"] for k, s in found["currencies"].items() if k != "US dollar")
    assert len(old["shares"]) == 24 and old["no_trade"] < 0.001
