"""I-033 on a reader's own prices: it runs as shipped, refuses bad files in plain words, and matches RealTest's lists."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "four_down"
MADE_UP = ROOT / "data" / "my_prices" / "MADE_UP.csv"
REALTEST = ROOT / "tests" / "realtest" / "four_down"
SCRIPT_THAT_LISTED_THEM = "84eca0ee3b094a7ca6b1e04843719866634bf98a0ae6fba2d1345da494e3184f"
pytestmark = pytest.mark.skipif(not MADE_UP.exists(), reason="the made-up prices were moved out, as the guide says")


def run(*args):
    return subprocess.run([sys.executable, "-B", "your_prices.py", *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=STUDY)


def test_the_example_gives_what_the_guide_says():
    out = run(MADE_UP)
    assert out.returncode == 0, out.stderr
    listed = [len(re.findall(rf"^{r} +MADE_UP +\d{{4}}-", out.stdout, re.M)) for r in ("fourth_only", "four_or_more")]
    assert listed == [187, 353] and "540 trades: 187 for `fourth_only` and 353 for `four_or_more`" in (STUDY / "README.md").read_text(encoding="utf-8")


def test_the_summary_keeps_the_books_years_apart():
    out = run(MADE_UP).stdout
    assert re.search(r"^fourth_only +MADE_UP from 2004 +183 ", out, re.M) and re.search(r"^fourth_only +MADE_UP to 2003 +4 ", out, re.M), out[-900:]
    assert "Judge the rule on the years from 2004" in out


@pytest.mark.parametrize("text, message", [("Date,Price\n2025-01-02,1\n", "no close column"),
                                           ("Date,Close\n2025-01-02,1\n2025-01-03,2\n", "No four straight down closes")])
def test_a_file_that_cannot_be_used_is_refused_in_plain_words(tmp_path, text, message):
    (tmp_path / "BAD.csv").write_text(text)
    out = run(tmp_path)
    assert out.returncode == 2 and message in out.stderr and "Traceback" not in out.stderr


@pytest.mark.parametrize("prices, trades, count", [
    (MADE_UP, "your_prices_trades.csv", 540),
    (REALTEST / "prices", "awkward_trades.csv", 124)])      # equal closes, holes, runs cut by the file's first or last day, one market ending early
def test_both_engines_agree(prices, trades, count):
    out = run(prices, "--compare", REALTEST / trades)
    assert out.returncode == 0 and f"RealTest: AGREE on {count} trades" in out.stdout, out.stdout[-500:] + out.stderr


def test_a_missing_trade_is_reported(tmp_path):
    lines = (REALTEST / "your_prices_trades.csv").read_text().splitlines()
    (tmp_path / "short.csv").write_text("\n".join(lines[:3] + lines[4:]) + "\n")
    out = run(MADE_UP, "--compare", tmp_path / "short.csv")
    assert out.returncode == 1 and "DISAGREE on 540 trades" in out.stdout and "only in Python" in out.stdout


def test_the_saved_lists_come_from_this_script():
    """If this fails, run the changed script in RealTest on both sets of prices, and save the lists and the fingerprint again."""
    script = (STUDY / "rt" / "your_prices.rts").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(script).hexdigest() == SCRIPT_THAT_LISTED_THEM


def test_both_scripts_hold_the_same_rule():
    text = lambda name: (STUDY / "rt" / name).read_text(encoding="utf-8").replace("\r\n", "\n")  # noqa: E731
    mine, ours = text("your_prices.rts"), text("four_down.rts")
    part = lambda s, a, b: s.split(a)[1].split(b)[0]  # noqa: E731
    assert part(mine, "Data:", "\tmarkets:").strip() == part(ours, "Data:", "Template:").strip()
    assert part(mine, "\tAllowNoVolume", "~") == part(ours, "\tAllowNoVolume", "~")      # the entry, the exit and both strategies
