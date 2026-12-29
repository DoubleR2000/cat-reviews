"""I-073's empty days: the money followed by a plain walk on built prices, and the page's sentences against idle_days.json."""
import importlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "replications" / "double_sevens"
OWN = ("data", "engine", "classes", "class_portfolio", "run", "battery", "page_numbers", "idle_days", "page_tables")


@pytest.fixture(scope="module")
def idle():
    before = {name: sys.modules.pop(name, None) for name in OWN}
    sys.path.insert(0, str(CODE))
    yield importlib.import_module("idle_days")
    sys.path.remove(str(CODE))
    for name in OWN:
        sys.modules.pop(name, None)
        if before[name] is not None:
            sys.modules[name] = before[name]


def prices(seed, n=300):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    return close * np.exp(rng.normal(0, 0.004, n)), close


def wallet(first, second, a, b, bills, cost):
    """One dollar, one thing at a time, bought and sold at the open: what it is worth at each close."""
    cash, units, own, worth = 1.0, 0.0, None, []
    for k in range(len(bills)):
        want = "a" if first[k] else "b" if second[k] else None
        price = {"a": a, "b": b}
        if own is None:
            cash *= 1 + bills[k]
        if want != own:
            if own:
                cash, units = units * price[own][0][k] * (1 - cost), 0.0
            if want:
                cash, units = 0.0, cash * (1 - cost) / price[want][0][k]
            own = want
        worth.append(cash if own is None else units * price[own][1][k])
    return np.array(worth)


def test_the_returns_are_those_of_a_wallet_that_owns_one_thing_at_a_time(idle):
    rng = np.random.default_rng(5)
    first = np.repeat(rng.random(60) < 0.4, 5)
    second = ~first & np.repeat(rng.random(60) < 0.6, 5)
    first[0] = second[0] = False
    a, b, bills = prices(1), prices(2), np.full(300, 0.0001)
    got = idle.together((first, *idle.moves(*a), idle.switches(first)), (second, *idle.moves(*b), idle.switches(second)), bills)
    assert np.cumprod(1 + got) == pytest.approx(wallet(first, second, a, b, bills, idle.COST), rel=2e-4)      # costs are taken off the day's start
    free = idle.together((first, *idle.moves(*a), 0), (second, *idle.moves(*b), 0), bills)
    assert np.cumprod(1 + free) == pytest.approx(wallet(first, second, a, b, bills, 0), rel=1e-12)


def test_a_condition_is_known_at_the_close_and_traded_at_the_next_open(idle):
    opens, closes = prices(3, 6)
    days = np.arange("2020-01-06", "2020-01-12", dtype="datetime64[D]")
    fund = {"date": days, "open": opens, "close": closes, "up": np.array([False, True, False, False, True, True])}
    held, *_ = idle.fund_filler(fund, days, np.ones(6, bool), True)
    assert held.tolist() == [False, False, True, False, False, True]


def test_many_funds_get_equal_shares_and_every_change_of_a_share_pays(idle, monkeypatch):
    days = np.arange("2020-01-06", "2020-01-14", dtype="datetime64[D]")
    funds = {tk: dict(zip(("open", "close"), prices(k, 8))) | {"date": days, "trades": t}
             for k, (tk, t) in enumerate({"A": [(0, 4)], "B": [(2, 5)], "SPY": [(0, 6)]}.items())}
    monkeypatch.setattr(idle.classes, "members", lambda cls: list(funds))
    monkeypatch.setattr(idle.classes, "fund", lambda tk: funds[tk])
    monkeypatch.setattr(idle.classes, "listed", lambda tk, cls: np.ones(8, bool))
    held, night, day, cost = idle.same_rule_filler(("Equity",), days, np.ones(8, bool))
    assert held.tolist() == [False, True, True, True, True, True, False, False]
    move = lambda tk, k: funds[tk]["close"][k] / funds[tk]["open"][k] - 1
    assert day[1] == pytest.approx(move("A", 1)) and day[3] == pytest.approx((move("A", 3) + move("B", 3)) / 2)
    assert (cost / idle.COST).tolist() == pytest.approx([0, 1, 0, 1, 0, 1, 1, 0])


def test_what_the_rule_adds_to_the_trend_comes_only_from_days_under_the_average(idle):
    gain, up = np.zeros(300), np.ones(300, bool)
    up[52:54] = False
    gain[52:55] = 0.01
    found = idle.added_to_trend(gain, [(10, 15), (50, 55)], up, np.ones(300, bool))
    assert found["trades"] == 1 and found["all"] == pytest.approx(0.03) and found["a_year"] == pytest.approx(0.03 / 300 * 252)


def test_two_equal_records_have_no_gap_for_luck_to_move(idle):
    x = np.random.default_rng(1).normal(0, 0.01, 1000)
    assert idle.luck(x, x, draws=20) == {"gap": 0.0, "lo": 0.0, "hi": 0.0}


def test_the_pages_sentences_quote_the_result_file(idle):
    tables = importlib.import_module("page_tables")
    pct, num = tables.pct, tables.num
    found = json.loads((CODE / "idle_days.json").read_text(encoding="utf-8"))
    page = json.loads((CODE / "page.json").read_text(encoding="utf-8"))["2008 on"]["portfolio"]
    text = " ".join((ROOT / "docs" / "reviews" / "I-073.md").read_text(encoding="utf-8").split())
    c, best, more, gap = found["choices"], found["choices"]["SPY in uptrend"], found["added_to_trend"], found["beside_spy"]["SPY in uptrend"]
    tried = [k for k in c if k not in ("SPY", "cash", "trend alone")]
    assert len(tried) == 23 and set(tables.IDLE) | set(tables.IDLE_MORE) == set(c) | {"share funds before costs"} and len(tables.IDLE_MORE) == 17
    order = ["SPY", "cash", "bills", "SPY in uptrend", "trend alone", "RSI(4)", "share funds", "share funds before costs", "GLD", "TLT"]
    assert list(tables.IDLE) == order                                                              # the text names rows by number
    a_year = lambda key: pct((c | found["checks"])[key]["all"]["a_year"], 1)
    assert all(c[k]["all"]["a_year"] < c["SPY"]["all"]["a_year"] for k in tried) and max(tried, key=lambda k: c[k]["all"]["sharpe"]) == "SPY in uptrend"
    assert c["cash"]["all"]["a_year"] == pytest.approx(page["strategy"]["cagr"], abs=0.0005)       # the same money as in step 1
    for mine, theirs in (("bills", "strategy"), ("SPY", "buy_and_hold")):
        assert c[mine]["all"]["sharpe"] == pytest.approx(page["idle_money_in_bills"][theirs]["sharpe"], abs=0.005)
    assert c["TLT"]["to 2016"]["sharpe"] > c["TLT"]["2017 on"]["sharpe"] and c["GLD"]["to 2016"]["sharpe"] < c["GLD"]["2017 on"]["sharpe"]
    assert more["best_5"] > more["all"] / 2 and found["last_day"] == "2026-12-01" and gap["lo"] < 0 < gap["hi"]
    assert found["beside_spy"]["bills"]["lo"] < 0 < found["beside_spy"]["bills"]["hi"]             # "small enough to be luck"
    k, held = found["checks"], json.loads((CODE / "class_portfolio.json").read_text(encoding="utf-8"))["equal"]["All"]
    assert abs(k["extra_a_day_t"]) < 1 and more["all"] - more["best_5"] < 0.004 * 19               # "could be luck"; "almost nothing is left"
    two = found["beside_rsi4"]
    assert two["d7"] == c["bills"]["all"] and two["buy_hold"] == c["SPY"]["all"]                   # the same money in both tables
    said = [
        f"the Sharpe ratio was {num(two['half_half']['sharpe'])} against {num(two['i041']['sharpe'])}.", f"{pct(two['left'], 1)} a year, t {num(two['left_t'])}.",
        f"Row 8 is Double 7's on the 30 share funds before costs: {a_year('share funds before costs')} a year", f"Row 7 is the same thing after costs: {a_year('share funds')}",
        f"holding SPY** (row 1: {a_year('SPY')} a year)", f"(row 4). It made {a_year('SPY in uptrend')} a year, against {a_year('SPY')} for just holding SPY (row 1)",
        f"(row 5), and you still make {a_year('trend alone')} a year", f"{best['all']['a_year'] * 100:.1f} − {c['trend alone']['all']['a_year'] * 100:.1f} = {more['a_year'] * 100:.1f}% a year",
        f"Long bonds (row 10) had a Sharpe of {num(c['TLT']['to 2016']['sharpe'])} in the first half and {num(c['TLT']['2017 on']['sharpe'])} in the second",
        f"Gold (row 9) had {num(c['GLD']['to 2016']['sharpe'])}, then {num(c['GLD']['2017 on']['sharpe'])}",
        f"it would have made {pct(k['share funds at 0.02%']['a_year'], 1)}",
        f"the bills row would make {pct(k['bills, paid for']['a_year'], 1)} a year instead of {pct(c['bills']['all']['a_year'], 1)}",
        f"its worst fall was deeper, {-k['half in SPY']['max_dd']:.0%}", f"holding made {pct(held['hold']['a_year'], 1)} a year and the rule {pct(held['rule']['a_year'], 1)}",
        f"made about {found['ideal']['a_year']:.0%} a year. That is a sum, not a test",
        f"{num(c['GLD']['all']['sharpe'])} over all the years, but {num(c['GLD']['to 2016']['sharpe'])} in the first half and {num(c['GLD']['2017 on']['sharpe'])} in the second",
        f"its worst fall was {-best['all']['max_dd']:.0%} instead of {-c['SPY']['all']['max_dd']:.0%}",
        f"But all of it comes from {more['trades']} trades in which SPY fell below its average while Double 7's was still waiting for a 7-day high. Five of them made most of it",
        f"held SPY on {found['rsi4']['days']} days, and on only {found['rsi4']['while_out']} of them",
        f"On {c['share funds']['filled']:.0%} of the empty days",
        f"a Sharpe ratio {gap['gap']:.2f} higher than SPY held all the time (rows 4 and 1: {num(best['all']['sharpe'])} against {num(c['SPY']['all']['sharpe'])}). But 95 times in 100, the true gap could be anywhere from {num(gap['lo'])} to +{num(gap['hi'])}",
        f"{pct(more['a_year'], 1)} a year (row 4 less row 5: 10.3 − 8.5). If you only follow", f"that paid in {more['won']} of the {more['trades']} trades where it happened. The t is {num(more['t'], 1)}"]
    assert [s for s in said if s not in text] == []


def test_every_sharpe_takes_off_the_same_3_month_bill(idle):
    """One yield for the whole page: DGS3MO, through data.bill_returns. No table prints tools/perf's Sharpe, which takes nothing off."""
    code = {name: (CODE / f"{name}.py").read_text(encoding="utf-8") for name in ("class_portfolio", "idle_days", "page_numbers")}
    assert all("bill_returns(" in text for text in code.values()) and idle.data.BILLS.name == "DGS3MO.csv"
    page = json.loads((CODE / "page.json").read_text(encoding="utf-8"))
    tables = importlib.import_module("page_tables")
    assert "Sharpe" not in tables.holding() and "Every Sharpe on this page is worked out that way" in (ROOT / "docs" / "reviews" / "I-073.md").read_text(encoding="utf-8")
    assert page["2008 on"]["portfolio"]["idle_money_in_bills"]["strategy"]["sharpe"] == pytest.approx(json.loads((CODE / "idle_days.json").read_text(encoding="utf-8"))["beside_rsi4"]["d7"]["sharpe"], abs=0.005)
