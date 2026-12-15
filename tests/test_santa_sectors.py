"""I-063 sectors: the year's losers and winners are ranked on prices up to the window's entry only, and the spread
has the sign of what the losers did against the winners."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import polars as pl

REPL = Path(__file__).resolve().parents[1] / "replications"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rules = _load("santa_rules_for_sectors", REPL / "santa_rally" / "rules.py")
spreads = _load("santa_spreads", REPL / "santa_sectors" / "spreads.py")


def _days(start, end):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def _series(ytd, window):
    """Year 2020: 100 at 2019-12-31, 100*(1+ytd) from 2020-01-02 to the window's entry, then x(1+window)."""
    days = _days(date(2019, 12, 2), date(2021, 1, 29))
    w = rules.hirsch_windows(pl.DataFrame({"date": days, "close": [1.0] * len(days)}))
    row = w.filter(pl.col("year") == 2020).row(0, named=True)
    entry, exit_ = row["entry"], row["exit"]
    close = [100.0 if d <= date(2019, 12, 31) else 100 * (1 + ytd) if d <= entry else 100 * (1 + ytd) * (1 + window)
             for d in days]
    return pl.DataFrame({"date": days, "close": close}), entry, exit_


def _windows(specs):
    """specs: name -> (ytd to entry, window return). Edge = window return (no cost, no baseline), for the test."""
    rows = []
    for name, (ytd, win) in specs.items():
        d, entry, exit_ = _series(ytd, win)
        w = rules.hirsch_windows(d).filter(pl.col("year") == 2020)
        w = spreads.with_ytd(d, w).with_columns(market=pl.lit(name), edge=pl.col("ret"))
        rows.append(w)
    return pl.concat(rows, how="diagonal_relaxed")


def test_losers_that_bounce_give_a_positive_spread():
    w = _windows({"a": (-0.30, 0.05), "b": (-0.20, 0.04), "c": (0.10, 0.0), "d": (0.20, -0.01), "e": (0.30, -0.02)})
    s = spreads.rank_spread(w, 2)
    assert s.height == 1 and abs(s["spread"][0] - (0.045 - (-0.015))) < 1e-9


def test_winners_that_keep_winning_give_a_negative_spread():
    w = _windows({"a": (-0.30, -0.03), "b": (-0.20, -0.02), "c": (0.10, 0.0), "d": (0.20, 0.02), "e": (0.30, 0.03)})
    assert spreads.rank_spread(w, 2)["spread"][0] < 0


def test_rank_uses_entry_prices_only():
    """'a' is the year's best at entry and falls 60% in the window: ranked at the exit it would be a loser."""
    w = _windows({"a": (0.30, -0.60), "b": (0.20, 0.0), "c": (0.0, 0.0), "d": (-0.10, 0.0), "e": (-0.20, 0.0)})
    assert w.filter(pl.col("market") == "a")["ytd"][0] > 0.29
    s = spreads.rank_spread(w, 2)
    assert abs(s["spread"][0] - (0.0 - (-0.30))) < 1e-9      # losers d, e: 0; winners a, b: -0.30


def test_group_spread():
    w = _windows({"x": (0.0, 0.04), "y": (0.0, 0.02), "z": (0.0, -0.01)})
    s = spreads.group_spread(w, ["x", "y"], ["z"])
    assert abs(s["spread"][0] - 0.04) < 1e-9
