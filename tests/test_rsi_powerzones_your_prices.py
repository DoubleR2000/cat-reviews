"""I-041 on a reader's own prices: it runs as shipped, refuses bad files in plain words, and matches RealTest's lists."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "rsi_powerzones"
MADE_UP = ROOT / "data" / "my_prices" / "MADE_UP.csv"
REALTEST = ROOT / "tests" / "realtest" / "rsi_powerzones"
SCRIPT_THAT_LISTED_THEM = "170e989ea83c9b89c5f14df7d14f4867582c983418dc9bc68a34d650b2a8547a"
pytestmark = pytest.mark.skipif(not MADE_UP.exists(), reason="the made-up prices were moved out, as the guide says")


def run(*args):
    return subprocess.run([sys.executable, "-B", "your_prices.py", *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=STUDY)


def test_the_example_gives_what_the_guide_says():
    out = run(MADE_UP)
    assert out.returncode == 0, out.stderr
    listed = re.findall(r"^MADE_UP +\d{4}-\d\d-\d\d +(\S+) +\d{4}-", out.stdout, re.M)
    second = sum(x != "-" for x in listed)
    assert (len(listed), second) == (135, 87)
    guide = (STUDY / "README.md").read_text(encoding="utf-8")
    assert "prints 135 trades, 87 of them with a second unit" in guide and "lists 222: 135 for `first_unit` and 87 for `second_unit`" in guide


def test_the_summary_keeps_the_books_years_apart_and_says_where_the_rule_stands():
    out = run(MADE_UP).stdout
    assert re.search(r"^MADE_UP from 2018 +49 ", out, re.M) and re.search(r"^MADE_UP to 2017 +86 ", out, re.M), out[-900:]
    assert "Judge the rule on the years from 2018" in out
    assert "MADE_UP from 2018: t of the edge 1.84" in out and "MADE_UP to 2017: t of the edge 1.02" in out
    assert "MADE_UP, 2026-01-30: no trade open. RSI(4) is 10.5 and the close is not above its 200-day average." in out


def test_an_open_trade_and_a_short_file_are_named_on_the_last_day():
    out = run(REALTEST / "prices").stdout
    assert re.search(r"^OPEN_AT_THE_END, \S+: a trade open since \d{4}-\d\d-\d\d, [12] units?, ", out, re.M), out[-900:]
    assert re.search(r"^TOO_SHORT, \S+: only \d+ days, too few for a 200-day average", out, re.M)


@pytest.mark.parametrize("text, message", [("Date,Price\n2025-01-02,1\n", "no close column"),
                                           ("Date,Close\n2025-01-02,1\n2025-01-03,2\n", "The rule needs 200 days")])
def test_a_file_that_cannot_be_used_is_refused_in_plain_words(tmp_path, text, message):
    (tmp_path / "BAD.csv").write_text(text)
    out = run(tmp_path)
    assert out.returncode == 2 and message in out.stderr and "Traceback" not in out.stderr


@pytest.mark.parametrize("prices, trades, count", [
    (MADE_UP, "your_prices_trades.csv", 222),
    (REALTEST / "prices", "awkward_trades.csv", 208)])      # a trade open at the end, a buy on the last day, a hole, equal closes, a short file
def test_both_engines_agree(prices, trades, count):
    out = run(prices, "--compare", REALTEST / trades)
    assert out.returncode == 0 and f"RealTest: AGREE on {count} units" in out.stdout, out.stdout[-500:] + out.stderr


def test_a_missing_unit_is_reported(tmp_path):
    lines = (REALTEST / "your_prices_trades.csv").read_text().splitlines()
    (tmp_path / "short.csv").write_text("\n".join(lines[:3] + lines[4:]) + "\n")
    out = run(MADE_UP, "--compare", tmp_path / "short.csv")
    assert out.returncode == 1 and "DISAGREE on 222 units" in out.stdout and "only in Python" in out.stdout


def test_the_saved_lists_come_from_this_script():
    """If this fails, run the changed script in RealTest on both sets of prices, and save the lists and the fingerprint again."""
    script = (STUDY / "rt" / "your_prices.rts").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(script).hexdigest() == SCRIPT_THAT_LISTED_THEM
