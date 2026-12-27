"""The I-037 page and RESULT.md print the figures the scripts wrote: numbers.json (run.py) and checks.json (checks.py)."""
import json
import re
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "autumn_seasonal"
flat = lambda path: re.sub(r"\s+", " ", path.read_text(encoding="utf-8").replace("**", ""))  # noqa: E731
PAGE, RESULT = flat(ROOT / "docs" / "reviews" / "I-037.md"), flat(STUDY / "RESULT.md")
NUMBERS = json.loads((STUDY / "numbers.json").read_text(encoding="utf-8"))
CHECKS = json.loads((STUDY / "checks.json").read_text(encoding="utf-8"))
JUDGED, BOOK, YEAR_END = (NUMBERS["windows"][k] for k in ("judged: outside 1990-2020", "the author's 1990-2020",
                                                         "year end, outside 1990-2020"))


AUTHOR = "the author's"


def pct(x):
    return "0.00%" if abs(x) < 0.00005 else f"{x:+.2%}".replace("-", "−")


def signed(t):
    return f"{t:+.2f}".replace("-", "−")


def row(name, s):
    return (f"| {name} | {s['cases']} | {pct(s['trade_mean'])} | {pct(s['baseline_mean'])} | {pct(s['edge'])} | "
            f"{signed(s['welch_t'])} |")


def outside(cut):
    return CHECKS[cut]["outside the author's years"]


@pytest.mark.parametrize("line", [
    row("Short, 1950–1989 and 2021–2026 (judged)", JUDGED), row("Short, the author's 1990–2020", BOOK),
    row("Long, 10 October to 31 December, 1950–1989 and 2021–2025 (not judged)", YEAR_END),
    row("1950–1989", CHECKS["before the author's years"]), row("2021–2026", CHECKS["after the book"]),
    row("Last close before 16 September to 30 September", outside("16 to 30 September")),
    row("Last close of September to 9 October", outside("1 to 9 October")),
    row("The week after September's third Friday", outside("week after September expiry")),
    row("The book's worst week: last close before 21 September to 25 September", outside("21 to 25 September"))])
def test_the_tables(line):
    assert line in PAGE


@pytest.mark.parametrize("name, s", [("1950–1989 and 2021–2026 (judged)", JUDGED), ("The author's 1990–2020", BOOK),
                                     ("10 October to 31 December, long, 1950–1989 and 2021–2025 (not judged)", YEAR_END)])
def test_the_result_file(name, s):
    assert f"{row(name, s)} {s['wins']} |" in RESULT


def test_the_sentences():
    one, two = CHECKS["the author's, without the best"], CHECKS["the author's, without the best two"]
    late, same_cost = CHECKS["judged, one day later in and out"], CHECKS["judged, baseline pays the cost too"]
    for words in (
            f"lost {-JUDGED['trade_mean']:.2%} a trade after costs. Shorting any {NUMBERS['window_bars']}-day stretch of those years lost "
            f"{-JUDGED['baseline_mean']:.2%} before costs", f"over {JUDGED['cases']} years", f"lasts {NUMBERS['window_bars']} trading days",
            f"true edge of {JUDGED['smallest_detectable']:.2%} a trade would reach t of 2 eight times in ten", f"author's years show {BOOK['edge']:.2%}",
            f"runs from {pct(JUDGED['edge_low'])} to {pct(JUDGED['edge_high'])}", f"ours is {JUDGED['edge']:.4%}".replace("-", "−"),
            f"the edge would be {pct(same_cost['edge'])} (t {signed(same_cost['welch_t'])})",
            f"made money in {BOOK['wins']} of the {BOOK['cases']} years",
            f"falls from {pct(BOOK['trade_mean'])} to {pct(one['trade_mean'])}, and without 2002 as well to {pct(two['trade_mean'])}",
            f"lost {-two['baseline_mean']:.2%} in those {two['cases']} years, so the edge is still {pct(two['edge'])} (t {signed(two['welch_t'])})",
            f"the judged edge is {pct(late['edge'])} (t {signed(late['welch_t'])})",
            f"Of the {CHECKS['slide']['starts']} starts, only {CHECKS['slide']['as_good_as_the_dates'] - 1} others",
            f"the same {NUMBERS['trades']} autumn trades"):
        assert words in PAGE, words
    assert round(JUDGED["standard_error"], 3) == 0.005 and "about 1% either way" in PAGE
    assert CHECKS["best years of the author's"] == [2008, 2002]
    assert [y for y, v in CHECKS["after the book, by year"].items() if v > 0] == ["2021", "2022", "2023"]
    assert NUMBERS["last_day"] == "2026-12-04"
    assert 1 - NormalDist().cdf(2 - BOOK["edge"] / JUDGED["standard_error"]) > 0.95 and "very likely have shown up" in PAGE
    assert round(NormalDist().cdf(0.01 / JUDGED["standard_error"] - 2), 1) == 0.5 and "about half the time" in PAGE
    assert JUDGED["verdict"] == "Avoid" and "verdict: Avoid" in PAGE


def test_what_the_cuts_show():
    late, early, expiry = (outside(c) for c in ("16 to 30 September", "1 to 9 October", "week after September expiry"))
    before, week = CHECKS["16 to 30 September"]["by period"]["1970-1989"], CHECKS["week after September expiry"]["by period"]
    future, thin, ordinary, slide = (CHECKS[k] for k in ("judged, 1982 on", "t with one stretch in 17 counted",
                                                         "ordinary shorts that made money", "slide"))
    for words in (
            f"made money in {late['wins']} of the {late['cases']} years", f"{pct(before['edge'])} (t {signed(before['welch_t'])}) in 1970–1989",
            f"lost in {early['cases'] - early['wins']} of the 46", f"week after the third Friday made money in {expiry['wins']} of the 46",
            f"{pct(week['1950-1981']['edge'])} in 1950–1981, {pct(week['1982-1989']['edge'])} in 1982–1989 "
            f"({week['1982-1989']['cases']} trades) and {pct(week['2021-2026']['edge'])} in 2021–2026 ({week['2021-2026']['cases']} trades)",
            f"The {future['cases']} judged years since then show an edge of {pct(future['edge'])} (t {signed(future['welch_t'])})",
            f"first {JUDGED['cases'] - future['cases']} judged years",
            f"t stays {signed(thin['judged'])} in the judged years and goes from {signed(BOOK['welch_t'])} to {signed(thin[AUTHOR])}",
            f"{BOOK['wins'] / BOOK['cases']:.0%}; an ordinary one did {ordinary[AUTHOR]:.0%} of the time",
            f"that short made {pct(slide['the_dates_held_n_bars'])} before costs",
            f"{JUDGED['edge']:.4%} ({JUDGED['trade_mean']:.4%} less {JUDGED['baseline_mean']:.4%})".replace("-", "−")):
        assert words in PAGE, words
    assert slide["shifts_as_good"] == [-1, 0, 1, 2] and "all within two days of it" in PAGE


def test_what_the_last_readers_asked_for():
    late, early, expiry = (CHECKS[k] for k in ("16 to 30 September", "1 to 9 October", "week after September expiry"))
    made, holder, shut = "ordinary shorts that made money", CHECKS["a holder, judged years"], CHECKS["the author's, 2001 entered on 17 September"]
    for words in (
            f"its edge was {pct(late[AUTHOR + ' years']['edge'])} (t {signed(late[AUTHOR + ' years']['welch_t'])})",
            f"an edge of {pct(early[AUTHOR + ' years']['edge'])} (t {signed(early[AUTHOR + ' years']['welch_t'])}) in the author's years, "
            f"{pct(outside('1 to 9 October')['edge'])} in the others",
            f"of that length did {late[made]:.0%} of the time", f"an ordinary short did {expiry[made]:.0%} of the time",
            f"{pct(late['by period']['1950-1969']['edge'])} (t {signed(late['by period']['1950-1969']['welch_t'])}) in 1950–1969",
            f"{pct(late['by period']['2021-2026']['edge'])} in 2021–2026 (6 trades)",
            f"higher in {holder['up']} of the {JUDGED['cases']}, and rose {holder['mean']:.2%} on average",
            f"the author's years show {pct(shut['edge'])} (t {signed(shut['welch_t'])}), not {pct(BOOK['edge'])}"):
        assert words in PAGE, words
    assert all(early["by period"][p]["edge"] < 0 for p in ("1950-1969", "1970-1989", "2021-2026")) and "below zero in all three periods" in PAGE
    assert abs(CHECKS["baseline of each trade's own length"]["judged"]["welch_t"]) < 0.005 and "own length changes nothing (t −0.00)" in PAGE
