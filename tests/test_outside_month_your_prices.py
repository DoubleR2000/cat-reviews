"""I-039 on a reader's own prices: it runs as shipped, refuses bad files, sees no future, and matches RealTest's list."""
import hashlib
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "outside_month"
MADE_UP = ROOT / "data" / "my_prices" / "MADE_UP.csv"
REALTEST_LIST = ROOT / "tests" / "realtest" / "outside_month" / "your_prices_trades.csv"
SCRIPT_THAT_LISTED_IT = "ca06f22d816b2ca408e0d0b7435baaedb876491507af28b11cf8f85bd904adbb"
sys.path.insert(0, str(ROOT / "tools"))
import calendar_days  # noqa: E402

pytestmark = pytest.mark.skipif(not MADE_UP.exists(), reason="the made-up prices were moved out, as the guide says")


def run(*args):
    return subprocess.run([sys.executable, "-B", "your_prices.py", *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=STUDY)


def made_up_rows(folder, keep):
    header, *rows = MADE_UP.read_text().splitlines()
    path = folder / "MADE_UP.csv"
    path.write_text("\n".join([header, *(r for r in rows if keep(r[:10]))]) + "\n")
    return path


def test_the_example_runs_as_installed():
    out = run(MADE_UP)
    assert out.returncode == 0, out.stderr
    assert "MADE_UP prices" in out.stdout and re.search(r"^MADE_UP +27 ", out.stdout, re.M)


@pytest.mark.parametrize("text, message", [("Date,Close\n2025-01-02,1\n", "no high or low column"),
                                           ("Date,Highest,Low,Close\n2025-01-02,2,1,1\n", "no high column"),
                                           ("Date,High,Low,Close\n2025-01-02,2,1,1.5\n", "No outside month")])
def test_a_file_that_cannot_be_used_is_refused_in_plain_words(tmp_path, text, message):
    (tmp_path / "BAD.csv").write_text(text)
    out = run(tmp_path)
    assert out.returncode == 2 and message in out.stderr and "Traceback" not in out.stderr


def test_no_trade_uses_a_later_price(tmp_path):
    cut = "2024-05-15"
    trade = re.compile(r"^MADE_UP +\d{4}-\d\d-\d\d +(\d{4}-\d\d-\d\d) .*$", re.M)
    whole = {m[0] for m in trade.finditer(run(MADE_UP).stdout) if m[1] <= cut}
    known = {m[0] for m in trade.finditer(run(made_up_rows(tmp_path, lambda day: day <= cut)).stdout)}
    assert whole and whole == known


def test_realtests_own_list_agrees_and_a_changed_one_does_not(tmp_path):
    same = run(MADE_UP, "--compare", REALTEST_LIST)
    assert same.returncode == 0 and "AGREE on 27 trades" in same.stdout, same.stdout[-500:] + same.stderr
    lines = REALTEST_LIST.read_text().splitlines()
    (tmp_path / "short.csv").write_text("\n".join(lines[:3] + lines[4:]) + "\n")
    short = run(MADE_UP, "--compare", tmp_path / "short.csv")
    assert short.returncode == 1 and "only in Python" in short.stdout
    assert "DISAGREE on 27 trades" in short.stdout
    (tmp_path / "header.csv").write_text(lines[0] + "\n")
    empty = run(MADE_UP, "--compare", tmp_path / "header.csv")
    assert empty.returncode == 1 and "DISAGREE on 27 trades" in empty.stdout


def test_both_engines_agree_on_awkward_files():
    """Two outside months in a row, a file that starts in mid-month and would show a false trade, a year missing."""
    out = run(REALTEST_LIST.parent / "prices", "--compare", REALTEST_LIST.parent / "awkward_trades.csv")
    assert out.returncode == 0 and "RealTest: AGREE on 27 trades" in out.stdout, out.stdout[-500:] + out.stderr
    assert re.search(r"^BACK_TO_BACK +2004-07-30 +2004-08-31 .*\nBACK_TO_BACK +2004-08-31 ", out.stdout, re.M)
    assert not re.search(r"^MID_MONTH +2005-04", out.stdout, re.M)
    assert re.search(r"^YEAR_MISSING +2005-08-31 +2006-08-31 ", out.stdout, re.M)


def test_the_saved_list_comes_from_this_script():
    """If this fails, run the changed script in RealTest on both sets of prices, and save both lists and the fingerprint again."""
    script = (STUDY / "rt" / "your_prices.rts").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(script).hexdigest() == SCRIPT_THAT_LISTED_IT


def test_a_month_is_over_when_no_trading_day_is_left():
    assert not calendar_days.weekdays_left_in_month(date(2024, 3, 28))       # Good Friday is the 29th
    assert not calendar_days.weekdays_left_in_month(date(2027, 5, 28))       # Memorial Day is Monday the 31st
    assert calendar_days.weekdays_left_in_month(date(2024, 3, 27))
