"""The reader's own-prices script: ordinary files read, bad ones refused in plain words, both engines compared."""
import hashlib
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SANTA = ROOT / "replications" / "santa_rally"
MADE_UP = ROOT / "data" / "my_prices" / "MADE_UP.csv"
pytestmark = pytest.mark.skipif(not MADE_UP.exists(), reason="the made-up prices were moved out, as the guide says")


def run(*args, script="your_prices.py"):
    if not args or str(args[0]).startswith("--"):
        args = (MADE_UP, *args)                  # the folder may hold a reader's own files too
    return subprocess.run([sys.executable, "-B", str(SANTA / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=SANTA)


def rows():
    return [line.split(",") for line in MADE_UP.read_text().splitlines()[1:]]


def edge_line(out):
    return next(line for line in out.stdout.splitlines() if line.startswith("Edge a year"))


def test_the_example_runs_as_installed():
    out = run()
    assert out.returncode == 0, out.stderr
    assert "MADE_UP prices" in out.stdout
    assert edge_line(out).endswith("after 0.10% a round trip: -0.45% over 23 years, t -0.70")
    assert "MADE_UP             23     11   -0.13%   -0.45%" in out.stdout


@pytest.mark.parametrize("header, sep, pattern, order", [
    ("date;close", ";", "{2}/{1}/{0}", "DMY"), ("Close,Date", ",", "{1}/{2}/{0}", "MDY"), ("DATE,CLOSE", ",", "{0}{1}{2}", "YMD")])
def test_ordinary_files_give_the_same_answer(tmp_path, header, sep, pattern, order):
    lines = [header]
    for r in rows():
        pair = [pattern.format(*r[0].split("-")), r[4]]
        lines.append(sep.join(pair[::-1] if header.startswith("Close") else pair))
    (tmp_path / "MINE.csv").write_text("\ufeff" + "\n".join(lines), encoding="utf-8")
    out = run(tmp_path, "--dates", order)
    assert out.returncode == 0, out.stderr
    assert edge_line(out) == edge_line(run())


@pytest.mark.parametrize("text, message", [
    ("Day,Close\n2025-01-02,1\n", "no date column"), ("Date,Close\n23/12/2025,1\n", "--dates DMY"),
    ("Date,Close\n2025-01-02,abc\n", "can't read the close"), ("Date,Close\n2025-01-02,1\n2025-01-02,2\n", "appears twice"),
    ("Date,Close\n2025-01-02,0\n", "zero or less"), ("Date,Close\n2025-01-02,1\n", "No complete window")])
def test_a_bad_file_is_refused_in_plain_words(tmp_path, text, message):
    (tmp_path / "BAD.csv").write_text(text)
    out = run(tmp_path)
    assert out.returncode == 2 and message in out.stderr and "Traceback" not in out.stderr


def trade_list(path, shift=0.0, drop=0):
    listed = run().stdout.splitlines()
    windows = [line.split() for line in listed if line.startswith("MADE_UP") and line.count("-") >= 4]
    closes = {r[0]: float(r[4]) for r in rows()}
    text = ["Symbol,DateIn,PriceIn,DateOut,PriceOut,Reason"]
    for _, entry, exit_, *_ in windows[drop:]:
        text.append(f"MADE_UP,{entry},{closes[entry]},{exit_},{closes[exit_] + shift},exit rule")
    path.write_text("\n".join(text))
    return path


def test_the_two_engines_agree_or_the_difference_is_named(tmp_path):
    same = run("--compare", trade_list(tmp_path / "a.csv"))
    assert same.returncode == 0 and "AGREE on 23 windows" in same.stdout and "DISAGREE" not in same.stdout
    assert run("--compare", trade_list(tmp_path / "b.csv"), "--from", 2010).returncode == 0
    priced = run("--compare", trade_list(tmp_path / "c.csv", shift=1.0))
    assert priced.returncode == 1 and "DISAGREE" in priced.stdout
    short = run("--compare", trade_list(tmp_path / "d.csv", drop=1))
    assert short.returncode == 1 and "only in Python" in short.stdout


@pytest.mark.parametrize("study", ["santa_rally", "santa_sectors", "gold_turn"])
def test_realtests_own_list_agrees(study):
    out = run("--compare", ROOT / "tests" / "realtest" / study / "your_prices_trades.csv")
    assert out.returncode == 0 and "AGREE on 23 windows" in out.stdout and "DISAGREE" not in out.stdout


def test_the_saved_lists_come_from_these_scripts():
    """When this fails: run the changed script in RealTest, compare, and save its list and its print again."""
    for study, saved in json.loads((ROOT / "tests" / "realtest" / "scripts.json").read_text()).items():
        script = (ROOT / "replications" / study / "rt" / "your_prices.rts").read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(script).hexdigest() == saved, study


def test_the_coming_window_counts_back_past_the_holidays(tmp_path):
    kept = [r for r in rows() if date.fromisoformat(r[0]) <= date(2025, 12, 1)]
    (tmp_path / "MINE.csv").write_text("Date,Close\n" + "\n".join(f"{r[0]},{r[4]}" for r in kept))
    out = run(tmp_path, "--holidays", "2025-12-25,2026-01-01")
    assert "entry 2025-12-23, exit 2026-01-05" in out.stdout


@pytest.mark.parametrize("last, coming", [("2026-01-02", "entry 2025-12-23, exit 2026-01-05"),
                                          ("2026-01-05", "entry 2026-12-23, exit 2027-01-05")])
def test_a_window_still_open_in_january_is_the_coming_one(tmp_path, last, coming):
    closes = "".join(f"{r[0]},{r[4]}\n" for r in rows() if r[0] <= last)
    (tmp_path / "MINE.csv").write_text("Date,Close\n" + closes)
    assert closes.splitlines()[-1].startswith(last)
    assert coming in run(tmp_path, "--holidays", "2026-01-01,2026-12-25,2027-01-01").stdout


def test_prices_that_start_inside_a_window_wait_for_the_next_one():
    ask = ("from datetime import date; from your_prices import coming_window; "
           "sessions = [date(2025, 12, 29), date(2025, 12, 30), date(2025, 12, 31), date(2026, 1, 2)]; "       # no 6th-last day of 2025
           "print(*coming_window(sessions, {date(2026, 12, 25), date(2027, 1, 1)}))")
    out = subprocess.run([sys.executable, "-B", "-c", ask], capture_output=True, text=True, cwd=SANTA)
    assert out.stdout.split() == ["2026-12-23", "2027-01-05"], out.stderr


def test_too_few_prices_give_a_return_but_no_edge():
    out = run("--from", 2025)
    assert out.returncode == 0, out.stderr
    line = next(line for line in out.stdout.splitlines() if "2025-12-23" in line)
    assert line.split()[-3:] == ["-1.12%", "n/a", "n/a"]
    assert "Edge a year" not in out.stdout and "250 trading days" in out.stdout


def test_a_year_missing_from_the_prices_has_no_window(tmp_path):
    closes = "".join(f"{r[0]},{r[4]}\n" for r in rows() if not r[0].startswith("2010"))
    (tmp_path / "MINE.csv").write_text("Date,Close\n" + closes)
    listed = run(tmp_path).stdout
    assert "2008-12-23" in listed and "2009-12-23" not in listed and "2010-" not in listed.split("Entry")[1]


@pytest.mark.parametrize("study", ["santa_rally", "santa_sectors", "gold_turn"])
def test_a_missing_file_is_named_with_the_way_to_get_it(study):
    """RealTest's list is asked for by path, so this never reads a price."""
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from prices import need, MADE_BY; from pathlib import Path\n"
            "need(Path('nowhere') / next(k for k, v in MADE_BY.items() if v[0] == sys.argv[2]) / 'windows.csv')")
    out = subprocess.run([sys.executable, "-B", "-c", code, str(SANTA.parents[1] / "tools"), study], capture_output=True, text=True)
    assert out.returncode == 1 and "Traceback" not in out.stderr
    assert "Missing file" in out.stderr and f"replications/{study}/" in out.stderr
