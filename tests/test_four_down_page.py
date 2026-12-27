"""The I-033 page, RESULT.md and the worked example print the figures the scripts wrote: numbers.json (run.py) and checks.json (checks.py)."""
import json
import re
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "four_down"
flat = lambda path: re.sub(r"\s+", " ", path.read_text(encoding="utf-8").replace("**", ""))  # noqa: E731
PAGE, RESULT, EXAMPLE = flat(ROOT / "docs" / "reviews" / "I-033.md"), flat(STUDY / "RESULT.md"), flat(ROOT / "docs" / "science.md")
NUMBERS = json.loads((STUDY / "numbers.json").read_text(encoding="utf-8"))
CHECKS = json.loads((STUDY / "checks.json").read_text(encoding="utf-8"))
ONLY, MORE = NUMBERS["windows"]["fourth_only"], NUMBERS["windows"]["four_or_more"]
JUDGED, WIDE = ONLY["from 2004, both"], MORE["from 2004, both"]
C, W = CHECKS["fourth_only"], CHECKS["four_or_more"]
WITH_DIVIDENDS = CHECKS["growth with dividends"]
BOOK_YEARS = C["portfolio, book years"]
LESS_CRASH = CHECKS["the fifth or later, without October 2008's trades"]
WINDOWS = {"The book's years to 2003, SPY + QQQ": "book years, both", "From 2004, SPY + QQQ": "from 2004, both",
           "SPY from 2004": "from 2004, SPY", "QQQ from 2004": "from 2004, QQQ"}


def pct(x):
    return f"{x:+.2%}".replace("-", "−")


def signed(t):
    return f"{t:+.2f}".replace("-", "−")


def row(name, s):
    return (f"| {name} | {s['cases']} | {pct(s['trade_mean'])} | {pct(s['baseline_mean'])} | {pct(s['edge'])} | "
            f"{signed(s['welch_t'])} |")


def count_row(name, a, b):
    return f"| {name} | {pct(a['edge'])} | {signed(a.get('t', a.get('welch_t')))} | {pct(b['edge'])} | {signed(b.get('t', b.get('welch_t')))} |"


@pytest.mark.parametrize("name", WINDOWS)
def test_the_tables(name):
    for reading, s in (("only", ONLY[WINDOWS[name]]), ("more", MORE[WINDOWS[name]])):
        line = row(name + (" (judged)" if reading == "only" and name.startswith("From") else ""), s)
        assert line in PAGE and f"{line} {s['wins']} |" in RESULT, line


@pytest.mark.parametrize("name, find", [
    ("All trades", lambda c, s: s), ("Without the best one", lambda c, s: c["without the best"]),
    ("Without the best two", lambda c, s: c["without the best two"]), ("Without the best five", lambda c, s: c["without the best five"]),
    ("Close to close (the test)", lambda c, s: s), ("Next open to the open after", lambda c, s: c["fills"]["next open to the open after"]),
    ("Next open to that day's close", lambda c, s: c["fills"]["next open to that day's close"]),
    ("Calmer half (last 20 days' volatility)", lambda c, s: c["halves"]["calm"]), ("More volatile half", lambda c, s: c["halves"]["volatile"]),
    ("Volume above its 20-day average", lambda c, s: c["halves"]["volume above its average"]),
    ("Volume at or below it", lambda c, s: c["halves"]["volume below its average"])])
def test_the_small_tables(name, find):
    a, b = find(C, JUDGED), find(W, WIDE)
    assert f"| {name} | {pct(a['edge'])} | {signed(a['welch_t'])} | {pct(b['edge'])} | {signed(b['welch_t'])} |" in PAGE


def test_the_books_figures():
    june, wide_june, spy, wide_spy = ONLY["to June 2003, QQQ"], MORE["to June 2003, QQQ"], ONLY["book years, SPY"], MORE["book years, SPY"]
    assert f"| SPY, 1993–2003 | +0.66% | {pct(wide_spy['gross_mean'])} ({wide_spy['cases']} trades) | {pct(spy['gross_mean'])} ({spy['cases']}) |" in PAGE
    assert (f"+0.94% on 42 trades | {pct(wide_june['gross_mean'])} on {wide_june['cases']} trades | {pct(june['gross_mean'])} on {june['cases']} |") in PAGE
    assert f"{pct(MORE['book years, QQQ']['gross_mean'])} on {MORE['book years, QQQ']['cases']}" in PAGE
    for words in (f"{pct(wide_june['gross_mean'])} on {wide_june['cases']}", f"{pct(june['gross_mean'])} on {june['cases']}"):
        assert words in RESULT
    assert f"SPY gave {pct(spy['gross_mean'])} a trade" in EXAMPLE and f"SPY, {pct(wide_spy['gross_mean'])}, and matched" in EXAMPLE


def test_the_sentences():
    ex, held = C["ex_days"]["SPY"], {m: C["portfolio"][m] for m in ("SPY", "QQQ")}
    wide, wide_book = ({m: W[k][m]["rule"] for m in ("SPY", "QQQ")} for k in ("portfolio", "portfolio, book years"))
    late, high = CHECKS["the fifth down close or later"], "the day's high to the next day's low"
    for words in (
            f"beat an ordinary day by {JUDGED['edge']:.2%}, with t = {JUDGED['welch_t']:.2f}", f"sold at the next close made {C['best trades'][0][2]:.2%}. Without that trade the edge is {pct(C['without the best']['edge'])}",
            f"edge was {pct(MORE['book years, both']['edge'])} in the book's years and {pct(WIDE['edge'])} since (t = {WIDE['welch_t']:.2f})",
            f"With {JUDGED['cases']} trades, taken as separate cases, a true edge of {JUDGED['smallest_detectable']:.2%} a trade would reach t of 2 eight times in ten",
            f"runs from {pct(JUDGED['edge_low'])} to {pct(JUDGED['edge_high'])}",
            f"(correlation {CHECKS['SPY and QQQ move together']:.2f}), and on {C['days_with_two']} of the {C['days_with_a_trade']} days with a trade both",
            f"for 4 or more from {pct(WIDE['edge_low'])} to {pct(WIDE['edge_high'])}. So an edge the size we find in the book's years on 4 or more, {pct(MORE['book years, both']['edge'])},",
            count_row("Every trade a separate case (the test)", JUDGED, WIDE), count_row("Each day's trades averaged into one", C["one case a day"], W["one case a day"]),
            count_row("The days of one month taken as linked", C["same month counted together"], W["same month counted together"]),
            f"without the trade of April 2025 is {C['dividends added back, without the best']['edge']:+.3%}",
            f"{W['held through a run']['round_trips']:.0f} round trips instead of {WIDE['cases']}, an edge of {pct(W['held through a run']['edge'])} "
            f"(t {signed(W['held through a run']['welch_t'])}), gone at {W['held through a run']['cost_that_ends_the_edge']:.2%}",
            f"the t is {signed(CHECKS['the fifth or later, one case a day']['welch_t'])}; without the trades of October 2008 the edge is "
            f"{pct(LESS_CRASH['edge'])}, t {signed(LESS_CRASH['welch_t'])}",
            f"1 became {held['SPY']['rule']['growth']:.2f} in SPY and {held['QQQ']['rule']['growth']:.2f} in QQQ",
            f"into {held['SPY']['held']['growth']:.2f} and {held['QQQ']['held']['growth']:.2f}, before dividends",
            f"was {-held['SPY']['rule']['max_dd']:.0%} in SPY, against {-held['SPY']['held']['max_dd']:.0%}", f"{held['SPY']['rule']['cagr']:.1%} a year in SPY and {held['QQQ']['rule']['cagr']:.1%} in QQQ".replace("-", "−"),
            f"In the book's own years 1 became {BOOK_YEARS['SPY']['rule']['growth']:.2f} in SPY and {BOOK_YEARS['QQQ']['rule']['growth']:.2f} in QQQ, "
            f"with a fall of {-BOOK_YEARS['QQQ']['rule']['max_dd']:.0%} in QQQ",
            f"from 2004 the edge is {pct(C['ordinary days without the signals']['edge'])} (t {signed(C['ordinary days without the signals']['welch_t'])}), and "
            f"{pct(W['ordinary days without the signals']['edge'])} (t {signed(W['ordinary days without the signals']['welch_t'])}) for 4 or more",
            f"and {WITH_DIVIDENDS['SPY']:.2f} and {WITH_DIVIDENDS['QQQ']:.2f} with them",
            f"1 became {wide['SPY']['growth']:.2f} in SPY and {wide['QQQ']['growth']:.2f} in QQQ from 2004 ({wide['SPY']['cagr']:.1%} and {wide['QQQ']['cagr']:.1%} a year, "
            f"worst fall {-wide['SPY']['max_dd']:.0%} in each), and {wide_book['SPY']['growth']:.2f} and {wide_book['QQQ']['growth']:.2f} in the book's years",
            f"of QQQ's {C['ex_days']['QQQ']['signals']}, {C['ex_days']['QQQ']['with_one']} do",
            f"beat an ordinary day by {late['edge']:.2%} ({late['cases']} trades, t {signed(late['welch_t'])})",
            f"{CHECKS['close calls']['signals_that_fell_by_less']} were down by less than 0.1% on the last day",
            f"on {CHECKS['close calls']['days_that_missed_by_less']} more days", f"any day loses {-C['fills'][high]['baseline_mean']:.2%}.",
            f"gone at {C['cost_that_ends_the_edge']:.2%} a round trip", f"gone at {W['cost_that_ends_the_edge']:.2%}",
            f"by {C['SPY less QQQ']['edge']:.2%} a trade, a gap well within luck (t = {C['SPY less QQQ']['welch_t']:.2f})",
            f"Of SPY's {ex['signals']} judged signals, {ex['with_one']} have",
            f"judged edge is {pct(C['dividends added back']['edge'])} (t {signed(C['dividends added back']['welch_t'])}), and "
            f"{pct(W['dividends added back']['edge'])} (t {signed(W['dividends added back']['welch_t'])}) for 4 or more",
            f"{pct(C['by period']['2004-2009']['edge'])} in 2004–2009, {pct(C['by period']['2010-2019']['edge'])} in 2010–2019 and "
            f"{pct(C['by period']['2020-2026']['edge'])} in 2020–2026 (t {signed(C['by period']['2020-2026']['welch_t'])})",
            f"{C['last three years']['cases']} trades made {pct(C['last three years']['trade_mean'])} on average; without that one, the other "
            f"{C['last three years without the best']['cases']} made {pct(C['last three years without the best']['trade_mean'])}",
            f"{NUMBERS['trades']['fourth_only']} for the 4th only, {NUMBERS['trades']['four_or_more']} for 4 or more"):
        assert words in PAGE, words


def test_what_the_words_rest_on():
    assert JUDGED["verdict"] == WIDE["verdict"] == "Marginal" and "verdict: Marginal" in PAGE
    assert C["without the best"]["edge"] < 0 and C["best trades"][0][:2] == ["SPY", "2025-04-08"]
    assert 0.2 < WIDE["edge"] / MORE["book years, both"]["edge"] < 0.3 and "about a quarter of the edge left" in PAGE
    assert sum(day.startswith("2008-10") for _, day, _ in W["best trades"]) == 3 and "three of its five best trades were bought that month" in PAGE
    assert round(NormalDist().cdf(0.002 / JUDGED["standard_error"] - 2), 1) == 0.5 and "only about half the time" in PAGE
    assert all(c["fills"]["the day's high to the next day's low"]["trade_mean"] < -0.02 for c in (C, W)) and "both readings lose over 2% a trade" in PAGE
    ex = C["ex_days"]["SPY"]
    assert round(ex["with_one"] / ex["signals"] / ex["of_any_day"], 1) == 2.0 and "about twice what chance" in PAGE
    assert all(round(C["portfolio"][m]["days_held"] / C["portfolio"][m]["days"], 2) == 0.02 for m in ("SPY", "QQQ")) and "about 2 days in 100" in PAGE
    assert NUMBERS["last_day"] == "2026-11-20" and "to 20 November 2026" in PAGE


def test_the_trade_pages_matched_baseline():
    old, new = ONLY["book years, both"], JUDGED
    matched = (old["cases"] * old["baseline_mean"] + new["cases"] * new["baseline_mean"]) / (old["cases"] + new["cases"])
    page = flat(ROOT / "docs" / "trades" / "I-033.md")
    assert f"an ordinary day made {pct(old['baseline_mean'])}: matched to each trade's own years, the baseline in Exhibit 3 would be {pct(matched)} and not {pct(new['baseline_mean'])}" in page


def test_no_count_of_the_wide_edge_reaches_the_line():
    """The page says its size is under +0.20% on every count, and just under both lines when held through."""
    ways = [WIDE, W["one case a day"], W["same month counted together"], W["same day counted together"], W["held through a run"], W["ordinary days without the signals"]]
    assert all(x["edge"] < 0.002 for x in ways) and W["held through a run"]["welch_t"] < 2
    assert "under our line of +0.20% on every count" in PAGE and "just under both lines" in PAGE


def test_the_worked_example():
    for words in (f"An edge of {pct(JUDGED['edge'])}, t = {JUDGED['welch_t']:.2f}", f"{JUDGED['cases']} trades from 2004 on",
                  f"the edge from 2004 is {pct(WIDE['edge'])}, t = {WIDE['welch_t']:.2f}"):
        assert words in EXAMPLE, words
