"""The I-039 page prints the figures its scripts wrote: numbers.json (run.py) and checks.json (checks.py)."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "outside_month"
PAGE = re.sub(r"\s+", " ", (ROOT / "docs" / "reviews" / "I-039.md").read_text(encoding="utf-8").replace("**", ""))
WINDOWS = json.loads((STUDY / "numbers.json").read_text(encoding="utf-8"))["windows"]
CHECKS = json.loads((STUDY / "checks.json").read_text(encoding="utf-8"))
INDEX, SPY, JUDGED = CHECKS["index"], CHECKS["spy"], WINDOWS["out of sample"]


def pct(x):
    return "0.00%" if abs(x) < 0.00005 else f"{x:+.2%}".replace("-", "−")


def row(name, s, signed_t):
    t = f"{s['welch_t']:+.2f}" if signed_t else f"{s['welch_t']:.2f}"
    return (f"| {name} | {s['cases']} | {pct(s['trade_mean'])} | {pct(s['all_months_mean'])} | {pct(s['edge'])} | "
            f"{t.replace('-', '−')} |")


@pytest.mark.parametrize("line", [
    row("1962–1992", WINDOWS["1962-1992"], True), row("The book's 1993–2003", WINDOWS["book 1993-2003"], True),
    row("2004–2026", WINDOWS["2004-today"], True), row("Outside the book", JUDGED, True),
    row("1982 on, the index", INDEX["judged from 1982"], False),
    row("SPY, 2004 to October 2026", SPY["after the book, at the close"], False),
    row("SPY, same years, next day's open", SPY["after the book, at the next open"], False),
    row("The index, against the other months only", INDEX["judged against the other months"], False)])
def test_the_tables(line):
    assert line in PAGE


def test_the_sentences():
    ratio = {int(year): r for year, r in INDEX["range_over_move"].items()}
    early, late = [r for y, r in ratio.items() if y < 1982], [r for y, r in ratio.items() if y >= 1982]
    recent = INDEX["judged from 1982"]
    spy_book, every = SPY["book years, at the close"], INDEX["every year"]
    for words in (
            f"over {JUDGED['cases']} cases", f"(t of 2 or more) eight times in ten is {JUDGED['smallest_detectable']:.2%} a month",
            f"runs from {pct(JUDGED['edge_low'])} to {pct(JUDGED['edge_high'])}",
            f"All {INDEX['trades']} trades compounded, after costs: 1 becomes {INDEX['growth_every_trade']:.2f}",
            f"each making {pct(JUDGED['all_months_mean'])}, the average month outside the book's years, at no cost: 1 becomes "
            f"{INDEX['growth_same_months_ordinary']:.2f}", f"the trades turn 1 into {INDEX['growth_judged']:.2f}", f"turned 1 into {INDEX['growth_held']:.0f}",
            f"{WINDOWS['book 1993-2003']['cases']} cases on the index and {spy_book['cases']} on SPY",
            f"SPY averages {pct(spy_book['trade_mean'])} a month after costs against {pct(spy_book['all_months_mean'])}",
            f"they disagree on {SPY['outside_in_one_only_in_book']}:",
            f"({WINDOWS['book 1993-2003']['welch_t']:.2f} on the index, {spy_book['welch_t']:.2f} on SPY)",
            f"is {min(early):.1f} to {max(early):.1f} times", f"it is {min(late):.1f} to {max(late):.1f} times",
            f"{INDEX['judged to 1981']['cases']} of the {JUDGED['cases']} signals",
            f"{INDEX['judged to 1981']['cases']} in {INDEX['judged_months_to_1981']} months until 1981, {recent['cases']} in "
            f"{INDEX['judged_months_from_1982']} since",
            f"In {INDEX['outside_before_the_last_day']} of the {INDEX['trades']} cases the month was already outside",
            f"(t {WINDOWS['book 1993-2003']['welch_t']:+.2f})", f"the edge is {pct(JUDGED['edge'])}, so even",
            f"On the {recent['cases']} cases from 1982 on, the book's years left out", f"weaker: the smallest edge it finds is {recent['smallest_detectable']:.2%} a month",
            f"the range runs from {pct(recent['edge_low'])} to {pct(recent['edge_high'])}",
            f"{WINDOWS['1962-1992']['cases']} of the {JUDGED['cases']} cases come before it existed",
            f"lost {-INDEX['worst_judged_net']:.2%}", f"average is {pct(INDEX['judged_mean_without_worst'])}",
            f"worst two, {pct(INDEX['judged_mean_without_worst_two'])}",
            f"all {every['cases']} cases average {pct(every['trade_mean'])} after costs, against {pct(every['all_months_mean'])} for any month "
            f"since 1962 (t {every['welch_t']:.2f})".replace("-", "−"),
            f"Before costs the average is {pct(INDEX['judged_mean_before_costs'])}"):
        assert words in PAGE, words
    assert INDEX["median_days_left_when_outside"] == 7 and "typically seven trading days before" in PAGE
    assert INDEX["chance_of_finding_the_book_gap"] == pytest.approx(2 / 3, abs=0.03) and "about two times in three" in PAGE
    assert (SPY["last_month"], SPY["last_price"]) == ("2026-10-01", "2026-11-20") and "end on 20 November" in PAGE
    assert f"(correlation {INDEX['month_to_month_return']:.2f}); the size of the move carries over a little ({INDEX['month_to_month_size']:.2f})" in PAGE
    assert INDEX["trades"] - INDEX["outside_before_the_last_day"] == 2 and "In the other two only the last day itself" in PAGE
    assert INDEX["back_to_back"] == 5 and "Five times" in PAGE
    assert INDEX["worst_judged_month"] == "2020-02-01" and "bought at the end of February 2020" in PAGE
    assert INDEX["last_outside_month"] == SPY["last_outside_month"] == "2025-01-01"
    assert "The last outside month was January 2025, on the index and on SPY" in PAGE
    assert INDEX["share_of_months_held"] == pytest.approx(1 / 9, abs=0.005) and "about one month in nine" in PAGE
