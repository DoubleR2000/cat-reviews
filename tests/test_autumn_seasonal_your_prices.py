"""I-037 on a reader's own prices: it runs as shipped, refuses bad files in plain words, and matches RealTest's lists."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "autumn_seasonal"
MADE_UP = ROOT / "data" / "my_prices" / "MADE_UP.csv"
REALTEST = ROOT / "tests" / "realtest" / "autumn_seasonal"
SCRIPT_THAT_LISTED_THEM = "1ea676b76a461f6b456a4d7c8b865e567573ff3427d5ad73d8f09d7256df50a7"
pytestmark = pytest.mark.skipif(not MADE_UP.exists(), reason="the made-up prices were moved out, as the guide says")


def run(*args):
    return subprocess.run([sys.executable, "-B", "your_prices.py", *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=STUDY)


def test_the_example_runs_as_installed():
    out = run(MADE_UP)
    assert out.returncode == 0, out.stderr
    assert "MADE_UP prices" in out.stdout and len(re.findall(r"^MADE_UP +20", out.stdout, re.M)) == 23


def test_the_summary_keeps_the_authors_years_apart():
    """A fund's history is mostly the author's years, so one line for all years would look like proof."""
    out = run(MADE_UP).stdout
    assert re.search(r"^MADE_UP 1990-2020 +18 ", out, re.M) and re.search(r"^MADE_UP other years +5 ", out, re.M), out[-900:]
    assert "Judge the rule on the other years" in out


def test_a_falling_market_is_a_gain(tmp_path):
    rows = [f"2024-{m:02}-{d:02},{1000 - 30 * m - d}" for m in range(8, 12) for d in range(1, 29)]
    (tmp_path / "FALLS.csv").write_text("date,close\n" + "\n".join(rows) + "\n")
    out = run(tmp_path, "--cost", "0")
    assert re.search(r"^FALLS +2024-09-15 +2024-10-09 +\+", out.stdout, re.M), out.stdout + out.stderr


@pytest.mark.parametrize("text, message", [("Date,Price\n2025-01-02,1\n", "no close column"),
                                           ("Date,Close\n2025-01-02,1\n", "No whole window")])
def test_a_file_that_cannot_be_used_is_refused_in_plain_words(tmp_path, text, message):
    (tmp_path / "BAD.csv").write_text(text)
    out = run(tmp_path)
    assert out.returncode == 2 and message in out.stderr and "Traceback" not in out.stderr


@pytest.mark.parametrize("prices, trades, count", [
    (MADE_UP, "your_prices_trades.csv", 23),
    (REALTEST / "prices", "awkward_trades.csv", 11),        # holes at the start, end and middle of a window; a market open every day
    (REALTEST / "ends_on_exit_day", "ends_on_exit_day_trades.csv", 3)])
def test_both_engines_agree(prices, trades, count):
    out = run(prices, "--compare", REALTEST / trades)
    assert out.returncode == 0 and f"RealTest: AGREE on {count} trades" in out.stdout, out.stdout[-500:] + out.stderr


def test_a_missing_trade_is_reported(tmp_path):
    lines = (REALTEST / "your_prices_trades.csv").read_text().splitlines()
    (tmp_path / "short.csv").write_text("\n".join(lines[:3] + lines[4:]) + "\n")
    out = run(MADE_UP, "--compare", tmp_path / "short.csv")
    assert out.returncode == 1 and "DISAGREE on 23 trades" in out.stdout and "only in Python" in out.stdout


def test_the_saved_lists_come_from_this_script():
    """If this fails, run the changed script in RealTest on the three sets of prices, and save the lists and the fingerprint again."""
    script = (STUDY / "rt" / "your_prices.rts").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(script).hexdigest() == SCRIPT_THAT_LISTED_THEM


def test_both_scripts_hold_the_same_rule():
    rule = lambda name: (STUDY / "rt" / name).read_text(encoding="utf-8").replace("\r\n", "\n").split("Data:")[1].split("whole:")[0]  # noqa: E731
    assert rule("your_prices.rts") == rule("autumn_seasonal.rts")
