r"""The home page's two figures for a study whose own results file holds no average trade.

    C:\Python311\python.exe tools\home_figures.py I-063 --data DIR                   # prints, writes nothing
    C:\Python311\python.exe tools\home_figures.py I-063 --data DIR --live --limit 1  # writes the study's home.json

DIR is the data/rt folder holding the study's data (git-ignored, so not in every checkout). `in_book` is the
average trade, after costs, on the author's data; `after` is the same on the data the review was judged on.
A portfolio has no single trades: its average month stands in.
"""
import argparse
import importlib.util
import json
import os
import sys
from datetime import date
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
SANTA_COST = 0.001                                      # round trip, as in santa_rally/run.py COST_INDEX
ALMANAC_YEARS = (1969, 2025)                            # the Almanac's table, p.118
AAA_BOOK = (date(2007, 6, 1), date(2015, 1, 1))         # first day in, first day out: adaptive_allocation/run.py
AAA_JUDGED = (date(2015, 1, 1), date(2026, 12, 1))


def _study_module(study, name):
    """A study's own module, under a name of its own: two studies both have a rules.py."""
    spec = importlib.util.spec_from_file_location(f"{study}_{name}", ROOT / "replications" / study / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read(path):
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    return pl.read_csv(path, try_parse_dates=True, infer_schema_length=10000)


def santa_figures(sp500, trades):
    """From the S&P 500's daily closes and the review's published trades file."""
    windows = _study_module("santa_rally", "rules").hirsch_windows(sp500)
    book = windows.filter(pl.col("year").is_between(*ALMANAC_YEARS))
    judged = trades.filter(pl.col("line") == "equities")
    return {"in_book": book["ret"].mean() - SANTA_COST, "in_book_trades": book.height,
            "after": judged["return_before_costs"].mean() - SANTA_COST, "after_trades": judged.height}


def allocation_figures(daily):
    """From the portfolio's daily returns after costs (date, ret)."""
    months = _study_module("adaptive_allocation", "data").monthly(daily)
    between = lambda first, end: months.filter((pl.col("month") >= first) & (pl.col("month") < end))["r"]
    book, judged = between(*AAA_BOOK), between(*AAA_JUDGED)
    return {"in_book": book.mean(), "in_book_months": len(book), "after": judged.mean(), "after_months": len(judged)}


def _santa(data):
    return santa_figures(_read(data / "sp500_2026-12-05" / "SP500.csv").select("date", "close"),
                         _read(ROOT / "docs" / "files" / "I-063" / "trades.csv"))


def _allocation(data):
    return allocation_figures(_read(data / "aaa_out" / "daily_aaa_ew.csv"))


STUDIES = {"I-063": ("santa_rally", _santa), "I-065": ("adaptive_allocation", _allocation)}


def main(argv):
    ap = argparse.ArgumentParser(description="The home page's two figures for a study")
    ap.add_argument("ideas", nargs="+", choices=STUDIES)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--live", action="store_true", help="write home.json (bare: only print)")
    ap.add_argument("--limit", type=int, default=1)
    a = ap.parse_args(argv)
    for idea in a.ideas[:a.limit]:
        study, figures = STUDIES[idea]
        found = figures(a.data)
        print(idea, json.dumps(found, indent=1))
        if a.live:
            path = ROOT / "replications" / study / "home.json"
            path.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
            print(f"wrote {path}")


if __name__ == "__main__":
    main(sys.argv[1:])
