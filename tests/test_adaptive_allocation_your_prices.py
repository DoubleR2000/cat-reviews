"""I-065 on a reader's own prices: it runs as shipped, refuses bad files in plain words, and matches RealTest's lists."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "adaptive_allocation"
MADE_UP = STUDY / "made_up"
REALTEST = ROOT / "tests" / "realtest" / "adaptive_allocation"
SCRIPT_THAT_LISTED_THEM = "dc0238fa79fb85794cb7d6238b2c3fabf52380394d3b26912dce3637efa7a9dd"


def run(*args):
    return subprocess.run([sys.executable, "-B", "your_prices.py", *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", cwd=STUDY)


def copy(folder, funds):
    for f in sorted(MADE_UP.glob("*.csv"))[:funds]:
        (folder / f.name).write_bytes(f.read_bytes())
    return folder


def test_the_example_gives_what_the_guide_says():
    out = run(MADE_UP)
    assert out.returncode == 0, out.stderr
    assert "279 finished trades" in out.stdout and "counts 279 finished trades" in (STUDY / "README.md").read_text(encoding="utf-8")


def test_the_last_months_weights_add_up_to_one():
    shown = run(MADE_UP).stdout.split("the last finished month:")[1].split("\nFrom")[0]
    assert sum(float(w) for w in re.findall(r"([\d.]+)%", shown)) == pytest.approx(100, abs=0.3)


@pytest.mark.parametrize("funds, trades, count", [(10, "your_prices_trades.csv", 279), (7, "seven_funds_trades.csv", None)])
def test_both_engines_agree(tmp_path, funds, trades, count):
    out = run(copy(tmp_path, funds), "--compare", REALTEST / trades)
    assert out.returncode == 0 and f"RealTest: AGREE on {count or ''}" in out.stdout, out.stdout[-500:] + out.stderr


def twins(folder):
    """The made-up funds, with two of them turned into near copies of two others, as SPY and VTI are."""
    files = sorted(copy(folder, 10).glob("*.csv"))
    for original, twin in ((files[0], files[8]), (files[2], files[9])):
        head, *rows = original.read_text().splitlines()
        at = head.split(",").index("Close")
        for i, row in enumerate(rows):
            cells = row.split(",")
            cells[at] = f"{float(cells[at]) * (1 + 0.0006 * ((i * 7919) % 11 - 5) / 5):.4f}"
            rows[i] = ",".join(cells)
        twin.write_text("\n".join([head, *rows]) + "\n")
    return folder


def test_both_engines_agree_on_funds_that_move_almost_as_one(tmp_path):
    out = run(twins(tmp_path), "--compare", REALTEST / "twin_funds_trades.csv")
    assert out.returncode == 0 and "RealTest: AGREE" in out.stdout, out.stdout[-900:] + out.stderr


def test_a_missing_trade_and_a_wrong_weight_are_reported(tmp_path):
    lines = (REALTEST / "your_prices_trades.csv").read_text().splitlines()
    (tmp_path / "short.csv").write_text("\n".join(lines[:3] + lines[4:]) + "\n")
    assert (out := run(MADE_UP, "--compare", tmp_path / "short.csv")).returncode == 1 and "DISAGREE" in out.stdout
    at, row = lines[0].split(",").index("QtyIn"), lines[3].split(",")
    row[at] = str(int(int(row[at]) * 1.1) + 5)
    (tmp_path / "weight.csv").write_text("\n".join(lines[:3] + [",".join(row)] + lines[4:]) + "\n")
    assert (out := run(MADE_UP, "--compare", tmp_path / "weight.csv")).returncode == 1 and "DISAGREE" in out.stdout


def test_an_empty_list_or_a_month_without_trades_never_agrees(tmp_path):
    lines = (REALTEST / "your_prices_trades.csv").read_text().splitlines()
    (tmp_path / "empty.csv").write_text(lines[0] + "\n")
    assert (out := run(MADE_UP, "--compare", tmp_path / "empty.csv")).returncode == 1 and "DISAGREE" in out.stdout and "`funds`" in out.stdout, out.stderr
    day = lines[1].split(",")[4]
    (tmp_path / "month.csv").write_text("\n".join(x for x in lines if x.split(",")[4] != day) + "\n")
    assert (out := run(MADE_UP, "--compare", tmp_path / "month.csv")).returncode == 1 and "only in Python" in out.stdout, out.stdout[-400:]


def test_a_summary_that_starts_after_the_prices_end_is_refused():
    out = run(MADE_UP, "--from", "2090-01-01")
    assert out.returncode == 2 and "your prices end on" in out.stderr and "Traceback" not in out.stderr


def test_files_that_cannot_be_used_are_refused_in_plain_words(tmp_path):
    copy(tmp_path, 4)
    assert (out := run(tmp_path)).returncode == 2 and "Traceback" not in out.stderr, out.stderr
    copy(tmp_path, 10)
    holed = tmp_path / "MADE_UP_03.csv"
    lines = holed.read_text().splitlines()
    holed.write_text("\n".join(lines[:200] + lines[201:]) + "\n")
    out = run(tmp_path)
    assert out.returncode == 2 and "MADE_UP_03" in out.stderr and lines[200].split(",")[0] in out.stderr and "Traceback" not in out.stderr, out.stderr


def test_the_saved_lists_come_from_this_script():
    """If this fails, run the changed script in RealTest on the three sets of funds (funds: 10, 7 and the twins), and save the lists and the fingerprint again."""
    script = (STUDY / "rt" / "your_prices.rts").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(script).hexdigest() == SCRIPT_THAT_LISTED_THEM
