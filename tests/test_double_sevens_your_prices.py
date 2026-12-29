"""The reader's own-prices script: ordinary files read, bad ones refused in plain words, RealTest's list compared.
Built prices only: every run is pointed at a temporary folder."""
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "double_sevens"
sys.path.insert(0, str(ROOT / "tools"))
import own_prices as own  # noqa: E402


def built(n=1500, seed=3):
    """n weekdays of a rising, falling-back price from 2007: (date, open, high, low, close)."""
    days, d = [], date(2007, 1, 1)
    while len(days) < n:
        days.append(d) if d.weekday() < 5 else None
        d += timedelta(days=1)
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.0006, 0.01, n)))
    open_ = np.r_[close[0], close[:-1]] * np.exp(rng.normal(0, 0.003, n))
    return [(d, round(o, 4), round(max(o, c) * 1.002, 4), round(min(o, c) * 0.998, 4), round(c, 4)) for d, o, c in zip(days, open_, close)]


def write(path, rows, header="Date,Open,High,Low,Close", day="%Y-%m-%d", sep=","):
    lines = [header] + [sep.join([d.strftime(day), *map(str, prices)]) for d, *prices in rows]
    path.write_text("\n".join(lines), encoding="utf-8")


def run(*args):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", str(STUDY / "your_prices.py"), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", cwd=STUDY)


def row(out, fund="MADE"):
    return next(line for line in out.stdout.splitlines() if line.startswith(fund)).split()


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    folder = tmp_path_factory.mktemp("prices")
    write(folder / "MADE.csv", built())
    return folder


@pytest.mark.parametrize("cost, last, options", [(0.0005, date(2100, 1, 1), ()), (0.003, date(2011, 3, 1), ("--cost", "0.3", "--to", "2011-03-01"))])
def test_the_table_is_the_judged_test_written_out_plainly(made, cost, last, options):
    """Every number recomputed with plain loops from the same file."""
    rows = built()
    o, c, days = [r[1] for r in rows], [r[4] for r in rows], [r[0] for r in rows]
    up = [i >= 199 and c[i] > sum(c[i - 199:i + 1]) / 200 for i in range(len(c))]
    trades, pos = [], None
    for i in range(6, len(c)):
        window = c[i - 6:i + 1]
        if pos is None:
            pos = i if up[i] and c[i] <= min(window) else None
        elif c[i] >= max(window):
            trades.append((pos, i))
            pos = None
    trades = [(i, j) for i, j in trades if date(2008, 1, 1) <= days[i] <= last and j + 1 < len(o)]
    net = [o[j + 1] / o[i + 1] - 1 - 2 * cost for i, j in trades]
    hold = int(np.median([j - i for i, j in trades]))
    stretch = lambda h: [o[d + 1 + h] / o[d + 1] - 1 for d in range(len(o) - 1 - h) if up[d] and date(2008, 1, 1) <= days[d] <= last]
    ordinary = stretch(hold)
    own_length = np.mean([x - np.mean(stretch(j - i)) for x, (i, j) in zip(net, trades)])
    error = np.sqrt(np.var(net, ddof=1) / len(net) + np.var(ordinary, ddof=1) / len(ordinary))
    out = run(made, *options)
    assert out.returncode == 0, out.stderr
    _, n, rose, mean, days_held, usual, edge, t, same, *_ = row(out)
    assert len(trades) > 5 and (int(n), int(rose), int(days_held)) == (len(trades), sum(x > 0 for x in net), hold)
    assert mean == f"{np.mean(net):+.2%}" and usual == f"{np.mean(ordinary):+.2%}"
    assert edge == f"{np.mean(net) - np.mean(ordinary):+.2%}" and same == f"{own_length:+.2%}"
    assert t == f"{(np.mean(net) - np.mean(ordinary)) / error:.2f}"


@pytest.mark.parametrize("header, day, sep, order", [
    ("date;OPEN;high;low;close", "%d/%m/%Y", ";", "DMY"), ("\ufeffDate,Open,High,Low,Close", "%m/%d/%Y", ",", "MDY"),
    ("Date,Open,High,Low,Close", "%Y%m%d", ",", "YMD")])
def test_ordinary_files_give_the_same_answer(made, tmp_path, header, day, sep, order):
    write(tmp_path / "MADE.csv", built(), header, day, sep)
    assert row(run(tmp_path, "--dates", order)) == row(run(made))


@pytest.mark.parametrize("heading", ["Adj Close", "adj_close", "Adjusted Close", "Adj. Close", "Adj Close**"])
def test_an_adjusted_close_scales_all_four_prices(tmp_path, heading):
    rows = built(30)
    write(tmp_path / "A.csv", [(*r, r[4] / 2) for r in rows], f"Date,Open,High,Low,Close,{heading}")
    assert own.adds_dividends(tmp_path / "A.csv")
    d = own.read_prices(tmp_path / "A.csv")
    assert d["open"][7] == pytest.approx(rows[7][1] / 2) and d["low"][7] == pytest.approx(rows[7][3] / 2)
    assert d["close"][7] == pytest.approx(rows[7][4] / 2)


@pytest.mark.parametrize("change, order, says", [
    (lambda t: t.replace("Open", "First"), "YMD", "no open column"),
    (lambda t: t, "DMY", "can't read the date"),
    (lambda t: t + "\n" + t.splitlines()[-1], "YMD", "appears twice"),
    (lambda t: t + "\n2030-01-01,1,1,0,1", "YMD", "low is zero or less on 2030-01-01"),
    (lambda t: t + "\n2030-01-01,x,1,1,1", "YMD", "can't read the open 'x'"),
    (lambda t: t + "\n2030-01-01,nan,1,1,1", "YMD", "can't read the open 'nan'"),
    (lambda t: t.splitlines()[0] + "\n30/11/26,1,1,1,1", "DMY", "year in four digits"),
    (lambda t: t.splitlines()[0], "YMD", "no rows")])
def test_a_bad_file_is_refused_in_plain_words(tmp_path, change, order, says):
    write(tmp_path / "BAD.csv", built(30))
    (tmp_path / "BAD.csv").write_text(change((tmp_path / "BAD.csv").read_text()), encoding="utf-8")
    with pytest.raises(own.BadPrices, match=says):
        own.read_prices(tmp_path / "BAD.csv", order)


def test_an_empty_folder_and_a_short_file_are_explained(tmp_path):
    out = run(tmp_path)
    assert out.returncode == 2 and "no .csv file" in out.stderr and "Traceback" not in out.stderr
    write(tmp_path / "NEW.csv", built(150))
    out = run(tmp_path)
    assert out.returncode == 0 and "200 days" in out.stdout


def as_realtest(made, change=lambda k, r: r):
    """The same trades written the way RealTest saves them."""
    out = run(made, "--trades")
    rows = [line.split() for line in out.stdout.splitlines() if line.startswith("MADE") and line.count("-") >= 4]
    price = {str(r[0]): r[1] for r in built()}
    lines = ["Trade,Strategy,Symbol,DateIn,PriceIn,DateOut,PriceOut,Reason,PctGain"]
    for k, (_, first, last, _) in enumerate(rows):
        gain = f"{(price[last] / price[first] - 1 - 0.001) * 100:.2f}%"
        lines.append(",".join(change(k, [str(k), "double_sevens", "MADE", first, str(price[first]), last, str(price[last]), "exit rule", gain])))
    return "\n".join(lines) + "\nx,double_sevens,MADE,2012-09-03,1,n/a,,open position,0%\n"


def test_the_readme_says_what_the_made_up_prices_give(tmp_path):
    (tmp_path / "MADE_UP.csv").write_bytes((ROOT / "data" / "my_prices" / "MADE_UP.csv").read_bytes())
    printed = "| " + " | ".join(row(run(tmp_path), "MADE_UP")) + " |"
    assert printed in (STUDY / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("change, code, says", [
    (lambda k, r: r, 0, "AGREE"),
    (lambda k, r: r[:8] + ["9.99%"] if k == 2 else r, 1, "+9.99% in RealTest"),
    (lambda k, r: r[:3] + ["2009-01-01"] + r[4:] if k == 2 else r, 1, "only in RealTest")])
def test_realtests_list_is_compared_trade_by_trade(made, tmp_path, change, code, says):
    (tmp_path / "rt.csv").write_text(as_realtest(made, change))
    out = run(made, "--compare", tmp_path / "rt.csv")
    assert out.returncode == code and says in out.stdout, out.stdout + out.stderr


def test_a_file_without_an_adjusted_close_is_named(made):
    assert "No Adj Close column: MADE" in run(made).stdout


def test_comparing_nothing_is_not_agreement(made, tmp_path):
    header, *rows = as_realtest(made).splitlines()
    (tmp_path / "none.csv").write_text(header + "\n" + rows[-1] + "\n")
    out = run(made, "--from", "2030-01-01", "--compare", tmp_path / "none.csv")
    assert out.returncode == 2 and "nothing to compare" in out.stderr
    (tmp_path / "other.csv").write_text(as_realtest(made).replace("MADE", "OTHER"))
    out = run(made, "--compare", tmp_path / "other.csv")
    assert out.returncode == 1 and "OTHER: only in RealTest's list" in out.stdout


def test_the_comparison_starts_with_no_trade_open():
    """A trade already open on the first day would hide the one RealTest takes at that day's open, on the signal of the evening before."""
    sys.path.insert(0, str(STUDY))
    import compare
    n = 260
    close = np.linspace(100, 200, n)
    close[230:240] = close[229] - np.arange(1, 11)                      # ten lower closes: a signal every day of them
    a = {"date": np.arange("2008-01-01", n, dtype="datetime64[D]").astype("datetime64[D]"), "open": close, "high": close, "low": close, "close": close}
    first = lambda start=None: compare.python_trades(a, start)["DateIn"][-1]
    assert first() < str(a["date"][235]) and first(a["date"][235]) == str(a["date"][235])


def test_a_year_that_begins_inside_a_trade_still_agrees(made, tmp_path):
    """RealTest's list, as it would be with a start on a day when Python's own run is already in a trade."""
    sys.path.insert(0, str(STUDY))
    import compare
    a = {k: v.to_numpy() for k, v in own.read_prices(made / "MADE.csv").to_dict().items()}
    inside = lambda start, t: set(t.filter(t["DateIn"] >= start)["DateIn"])
    everything = compare.python_trades(a)
    start, flat = next((d, t) for d in map(str, a["date"][300:]) for t in [compare.python_trades(a, d)] if inside(d, t) != inside(d, everything))
    lines = ["Trade,Strategy,Symbol,DateIn,PriceIn,DateOut,PriceOut,Reason,PctGain"]
    lines += [f"1,double_sevens,MADE,{r['DateIn']},{r['pin']},{r['DateOut']},{r['pout']},exit rule,{(r['py'] - 0.001) * 100:.2f}%"
              for r in flat.filter(flat["DateIn"] >= start).iter_rows(named=True)]
    (tmp_path / "rt.csv").write_text("\n".join(lines))
    out = run(made, "--from", start, "--compare", tmp_path / "rt.csv")
    assert out.returncode == 0 and "AGREE" in out.stdout, out.stdout + out.stderr


def test_the_realtest_script_states_the_books_rule():
    script = (STUDY / "rt" / "double_sevens.rts").read_text(encoding="utf-8")
    for line in ("up:\tC > MA(C, 200)", "low7:\tC <= Lowest(C, 7)", "high7:\tC >= Highest(C, 7)", "EntrySetup:\tup and low7", "ExitRule:\thigh7"):
        assert script.count(line + "\n") == 1, line


@pytest.mark.parametrize("last_day_is", ["inside a trade", "an entry signal", "the exit's signal", "the exit"])
def test_years_that_end_inside_a_trade_still_agree(made, tmp_path, last_day_is):
    """RealTest's test stops on the last day, so its list has no exit for a trade still open then."""
    rows = [r.split(",") for r in as_realtest(made).splitlines()]
    days = [str(r[0]) for r in built()]
    first, out = (days.index(rows[4][k]) for k in (3, 5))
    last = days[{"inside a trade": first + 1, "an entry signal": first - 1, "the exit's signal": out - 1, "the exit": out}[last_day_is]]
    kept = [rows[0], *(r if r[5] <= last else [*r[:5], "n/a", "", "open position", "0%"] for r in rows[1:-1] if r[3] <= last)]
    (tmp_path / "rt.csv").write_text("\n".join(",".join(r) for r in kept))
    out = run(made, "--to", last, "--compare", tmp_path / "rt.csv")
    assert out.returncode == 0 and "AGREE" in out.stdout, out.stdout + out.stderr


def test_the_comparison_names_the_unshared_trades_in_plain_letters():
    sys.path.insert(0, str(STUDY))
    import compare
    j = pl.DataFrame({"DateIn": ["2020-10-02", "2021-01-04", "2021-02-01"], "DateOut": ["2020-10-09", "2021-01-08", "2021-02-05"],
                      "py": [None, 0.01, 0.02], "PriceIn": ["86.52", None, "10.00"]})
    lines = compare.unshared(j)
    assert [line.split(":")[0].strip() for line in lines] == ["only RealTest", "only Python"]
    assert all(line.isascii() for line in lines)                 # plain letters go into any Windows file
