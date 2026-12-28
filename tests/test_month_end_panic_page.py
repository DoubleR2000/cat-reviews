"""The I-029 page and RESULT.md print the figures the scripts wrote: numbers.json (run.py) and checks.json (checks.py)."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "month_end_panic"
flat = lambda path: re.sub(r"\s+", " ", path.read_text(encoding="utf-8").replace("**", ""))  # noqa: E731
PAGE, RESULT, TRADES = flat(ROOT / "docs" / "reviews" / "I-029.md"), flat(STUDY / "RESULT.md"), flat(ROOT / "docs" / "trades" / "I-029.md")
NUMBERS = json.loads((STUDY / "numbers.json").read_text(encoding="utf-8"))
CHECKS = json.loads((STUDY / "checks.json").read_text(encoding="utf-8"))
CLOSE, OPEN = NUMBERS["windows"]["from_close"], NUMBERS["windows"]["from_open"]
JUDGED, BESIDE = CLOSE["QQQ, after June 2003"], OPEN["QQQ, after June 2003"]
C, O = CHECKS["from_close"], CHECKS["from_open"]
WINDOWS = {"QQQ, the book's years": "QQQ, book years", "QQQ, after June 2003": "QQQ, after June 2003", "SPY, before QQQ existed": "SPY, before QQQ",
           "SPY, the book's years": "SPY, book years", "SPY, after June 2003": "SPY, after June 2003"}


def pct(x):
    return f"{x:+.2%}".replace("-", "−")


def signed(t):
    return f"{t:+.2f}".replace("-", "−")


def cells(s):
    return f"| {s['cases']} | {pct(s['trade_mean'])} | {pct(s['baseline_mean'])} | {pct(s['edge'])} | {signed(s['welch_t'])} |"


def edge_and_t(s):
    return f"{pct(s['edge'])} | {signed(s['welch_t'])}"


@pytest.mark.parametrize("name", WINDOWS)
def test_the_two_tables(name):
    for part, s in ((0, CLOSE[WINDOWS[name]]), (1, OPEN[WINDOWS[name]])):
        for text in (PAGE, RESULT):
            table = text.split("Trade, net |")[part + 1].split("| Trades |")[0]
            assert re.search(rf"\| {re.escape(name)}(?: \([^|]*\))? {re.escape(cells(s))}", table), (name, cells(s))
        assert f"{cells(s)} {s['wins']} |" in RESULT


@pytest.mark.parametrize("name, find", [
    ("All trades", lambda c, s: s), ("Without the worst one", lambda c, s: c["without the worst"]), ("Without the worst two", lambda c, s: c["without the worst two"]), ("Without the worst three", lambda c, s: c["without the worst three"]),
    ("Without the best one", lambda c, s: c["without the best"]), ("Without the best three", lambda c, s: c["without the best three"]),
    ("Any night (the test)", lambda c, s: s), ("Any night but the trades themselves", lambda c, s: c["yardsticks"]["every night but the trades"]),
    ("The night after every month's last day", lambda c, s: c["yardsticks"]["every month's last night"]),
    ("The same, without the trades", lambda c, s: c["yardsticks"]["the month-ends that did not signal"]),
    ("Every night after a fall of 1%, any day", lambda c, s: c["yardsticks"]["every night after a fall of 1%"]),
    ("Close to next open (the test)", lambda c, s: s), ("Close to next close", lambda c, s: c["fills"]["the next close"]),
    ("Next open to that day's close", lambda c, s: c["fills"]["the next open to that day's close"])])
def test_the_small_tables(name, find):
    assert f"| {name} | {edge_and_t(find(C, JUDGED))} | {edge_and_t(find(O, BESIDE))} |" in PAGE


@pytest.mark.parametrize("name, key, where", [
    ("0.5%", "0.5%", "cut-offs"), ("0.9%", "0.9%", "cut-offs"), ("1% (the test)", "1.0%", "cut-offs"), ("1.1%", "1.1%", "cut-offs"), ("1.5%", "1.5%", "cut-offs"), ("2%", "2.0%", "cut-offs"),
    ("July 2003 to 2009", "2003-2009", "by period"), ("2010 to 2019", "2010-2019", "by period"), ("2020 to 2026", "2020-2026", "by period"), ("2024 to 2026", "last three years", "last three years")])
def test_the_tables_with_counts(name, key, where):
    a, b = (c[key] if key == where else c[where][key] for c in (C, O))
    assert f"| {name} | {a['cases']} | {edge_and_t(a)} | {b['cases']} | {edge_and_t(b)} |" in PAGE


def test_the_books_figures():
    for name, s in (("Fall from the day's open, to June 2003", OPEN["QQQ, book years"]), ("Fall from the day's open, to December 2002", OPEN["QQQ, to end 2002"]),
                    ("Fall from the day before's close, to June 2003", CLOSE["QQQ, book years"])):
        assert f"| {name} | {s['cases']} | {pct(s['gross_mean'])} |" in PAGE
    assert f"{pct(OPEN['QQQ, book years']['gross_mean'])} on {OPEN['QQQ, book years']['cases']}" in RESULT
    assert f"{pct(CLOSE['QQQ, book years']['gross_mean'])} on {CLOSE['QQQ, book years']['cases']}" in RESULT
    assert 0.08 < BESIDE["edge"] / OPEN["QQQ, book years"]["edge"] < 0.1 and "under a tenth of the edge is left" in PAGE


def test_the_verdict():
    assert JUDGED["verdict"] == "Avoid" and BESIDE["verdict"] == "Marginal"
    said = (f"{pct(JUDGED['trade_mean'])} on average after costs ({pct(JUDGED['gross_mean'])} before), against {pct(JUDGED['baseline_mean'])} for any night at no cost, "
            f"on {JUDGED['cases']} trades")
    assert said in PAGE
    span = f"{pct(JUDGED['edge_low'])} to {pct(JUDGED['edge_high'])}"
    assert f"95% range of the edge runs from {span}" in PAGE and f"95% range {span}" in RESULT
    assert f"the edge was {pct(OPEN['QQQ, book years']['edge'])} in the book's years and {pct(BESIDE['edge'])} since, on {BESIDE['cases']} trades (t = {BESIDE['welch_t']:.2f})" in PAGE


def test_what_the_test_could_see():
    assert f"a true edge of {JUDGED['smallest_detectable']:.2%} a trade" in PAGE and f"{JUDGED['smallest_detectable']:.2%}." in RESULT
    lowest = min(c["chance to pass"][k] for c in (C, O) for k in ("the book's claim", "half the book's claim"))
    assert f"come out as Tradeable at least {int(lowest * 100)} times in 100" in PAGE
    assert f"the ranges reach {pct(JUDGED['edge_high'])} on the judged reading and {pct(BESIDE['edge_high'])} on the other" in PAGE


def test_the_month_end_nights():
    ends = CHECKS["month-end nights, no cost"]
    others = C["yardsticks"]["the month-ends that did not signal"]["baseline_mean"]
    assert (f"made {pct(ends['trade_mean'])} on average before costs, against {pct(ends['baseline_mean'])} for any night (t of the gap: {ends['welch_t']:.2f}). "
            f"Also before costs, the nights after a 1% fall made {pct(JUDGED['gross_mean'])}, and all the other month-ends {pct(others)}.") in PAGE


def test_the_usual_trade():
    assert (f"the middle judged trade made {pct(C['median_trade'])} after costs, against {pct(C['median_night'])} for the middle night at no cost. "
            f"Of the {JUDGED['cases']}, {JUDGED['wins']} won ({JUDGED['wins'] / JUDGED['cases']:.0%}), and {C['nights_up']:.0%} of all nights rise.") in PAGE
    assert C["without the worst"]["edge"] < 0 < C["without the worst two"]["edge"] and "its two worst nights decide its sign" in PAGE


def test_what_the_trades_share():
    shared = CHECKS["shared"]
    assert f"they share {shared['both readings, after June 2003']} trades, which averaged {pct(shared['both readings, average'])} after costs" in PAGE
    assert (f"The {shared['only from the close before']} that only the judged reading takes averaged {pct(shared['only from the close before, average'])}, "
            f"and the {shared['only from the open']} that only the other takes averaged {pct(shared['only from the open, average'])}.") in PAGE
    once_qqq = CLOSE["SPY, all years"]["cases"] - CLOSE["SPY, before QQQ"]["cases"]
    assert (f"of the {once_qqq} trades SPY made once QQQ existed, {shared['SPY on a QQQ day, from_close']} fall on the same nights as QQQ's "
            f"({shared['SPY on a QQQ day after June 2003, from_close']} of {CLOSE['SPY, after June 2003']['cases']} since June 2003)") in PAGE
    assert CLOSE["SPY, before QQQ"]["cases"] == OPEN["SPY, before QQQ"]["cases"] == 9 and "existed: 9 trades, behind an ordinary night on both" in PAGE


def test_nights_held_in_the_books_years():
    a, b = (c["portfolio, book years"]["nights_held"] for c in (C, O))
    assert f"in QQQ on {a} nights ({b} on the other reading) and in cash the rest" in PAGE


def test_in_money():
    a, b, held = C["portfolio"], O["portfolio"], C["portfolio"]["held"]
    assert f"holds QQQ on {a['nights_held']} nights in {int(held['years'])} years" in PAGE and a["rule"]["invested"] < 0.01
    assert f"1 became {a['rule']['growth']:.2f} after costs" in PAGE and f"holds {b['nights_held']} nights, and 1 became {b['rule']['growth']:.2f}" in PAGE
    assert f"turned 1 into {held['growth']:.2f} before dividends and {CHECKS['growth with dividends']:.2f} with them" in PAGE
    assert f"holding fell by {-held['max_dd']:.0%} on the way, and the rule by {-a['rule']['max_dd']:.0%} (the other reading by {-b['rule']['max_dd']:.0%})" in PAGE
    a, b = C["portfolio, book years"], O["portfolio, book years"]
    assert f"1 became {a['rule']['growth']:.2f} on the judged reading and {b['rule']['growth']:.2f} on the other, while QQQ itself fell to {a['held']['growth']:.2f}" in PAGE


def test_the_worst_nights_and_the_close_calls():
    assert [d for d, _ in C["worst trades"]] == ["2015-08-31", "2011-10-31", "2015-12-31"] and all(r < -0.02 for _, r in C["worst trades"])
    together = -sum(r for _, r in C["worst trades"])
    assert f"31 August 2015, 31 October 2011 and 31 December 2015, and each cost over 2%, {together:.1%} between them" in PAGE
    calls = C["close calls"]
    assert f"Of the {calls['signals']} judged signals, {calls['signalled_by_less']} cleared the line by less than 0.1%, and {calls['missed_by_less']} more" in PAGE


def test_the_months_near_the_line():
    calls, ends = C["close calls"], CHECKS["month-end nights, no cost"]["cases"]
    assert f"In those {calls['signalled_by_less'] + calls['missed_by_less']} months out of {ends} you couldn't have known when you ordered" in PAGE
    near = sorted({pct(C["cut-offs"][k]["edge"]) for k in ("0.9%", "1.1%")})
    assert near == ["−0.07%", "−0.08%"] and "leaves the judged edge at −0.07% or −0.08%" in PAGE
    assert O["cut-offs"]["1.1%"]["edge"] < 0.55 * BESIDE["edge"] and "1.1% in place of 1% halves the edge" in PAGE


def test_the_papers_last_years():
    a, b = (c["to the end of the paper's years"] for c in (C, O))
    assert (f"In those years this trade made {pct(a['trade_mean'])} on average after costs, on {a['cases']} trades. The other reading made {pct(b['trade_mean'])}, on {b['cases']}, "
            f"and with a t of {b['welch_t']:.2f} on its edge") in PAGE


def test_costs_fills_and_dividends():
    assert C["cost_that_ends_the_edge"] < 0 and f"gone at {O['cost_that_ends_the_edge']:.2%} a round trip" in PAGE
    worst = [c["fills"]["the day's high to the next day's low"] for c in (C, O)]
    assert f"lose {-worst[0]['trade_mean']:.2%} and {-worst[1]['trade_mean']:.2%} a trade there, and any night loses {-worst[0]['baseline_mean']:.2%}" in PAGE
    a, b = C["dividends added back"], O["dividends added back"]
    assert f"the judged edge is {pct(a['edge'])} (t {signed(a['welch_t'])}), and the other {pct(b['edge'])} (t {signed(b['welch_t'])})" in PAGE


def test_the_engines_counts():
    assert f"{NUMBERS['trades']['from_close']} for the fall from the close before, {NUMBERS['trades']['from_open']} for the fall from the open" in PAGE


def test_the_trade_page():
    one = lambda x: f"{x:+.1%}".replace("-", "−")  # noqa: E731
    assert f"{one(C['book years, sum'])} from the 16 trades of the author's sample and {one(C['sum'])} from the other 44" in TRADES
    assert "44 trades (the trades since the author's sample)" in TRADES
