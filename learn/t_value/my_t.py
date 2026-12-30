"""Your own t, step by step, from a file of daily returns.

    python my_t.py returns.csv              # the made-up example
    python my_t.py mine.csv                 # yours
    python my_t.py mine.csv --per-year 12   # monthly returns (52 for weekly)

The file needs a column `return`, one row per day, written as decimals: 0.012 for +1.2%. Keep the days you held nothing.
A column `cash` is optional: what cash paid that day. On a day you held nothing, write the same number in both columns, or 0 in both.
Leave `cash` out for futures, when the returns are only the gains and losses of the trades.
"""
import argparse
import csv
import sys
from math import sqrt
from statistics import mean, stdev


def read(path):
    """The returns of a file, less what cash paid."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or "return" not in rows[0]:
        raise SystemExit(f"{path}: no column named 'return' (small letters, and commas between the columns)")
    if len(rows) < 2:
        raise SystemExit(f"{path}: one row is not enough")
    return [_number(path, i, r, "return") - (_number(path, i, r, "cash") if "cash" in r else 0) for i, r in enumerate(rows, 2)]


def _number(path, line, row, column):
    try:
        return float(row[column])
    except (TypeError, ValueError):
        raise SystemExit(f"{path}, line {line}: '{row[column] or ''}' in column '{column}' is not a number. Write +1.2% as 0.012, "
                         "and a day with nothing as 0") from None


def steps(returns, per_year=252):
    """Every number on the way to t, worked out both ways."""
    n, average, scatter = len(returns), mean(returns), stdev(returns)
    years = n / per_year
    sharpe = (average * per_year) / (scatter * sqrt(per_year))
    return {"rows": n, "years": years, "average": average, "scatter": scatter, "yearly_average": average * per_year,
            "yearly_scatter": scatter * sqrt(per_year), "sharpe": sharpe, "swing": 1 / sqrt(years),
            "t": sharpe * sqrt(years), "t_direct": average / (scatter / sqrt(n))}


def main(argv):
    p = argparse.ArgumentParser(description="t from a file of returns")
    p.add_argument("file")
    p.add_argument("--per-year", type=float, default=252, help="rows in a year: 252 daily, 52 weekly, 12 monthly")
    a = p.parse_args(argv)
    returns = read(a.file)
    s = steps(returns, a.per_year)
    if s["yearly_scatter"] > 2:
        print("Careful: these look like percentages. Write +1.2% as 0.012, not 1.2.\n")
    print(f"1. Rows                     {s['rows']:,}, which is {s['years']:.1f} years")
    print(f"2. Average row              {s['average']:.4%}   scatter {s['scatter']:.4%}")
    print(f"3. On a yearly clock        {s['yearly_average']:.2%} a year   scatter {s['yearly_scatter']:.2%}")
    print(f"4. Yearly Sharpe            {s['yearly_average']:.2%} / {s['yearly_scatter']:.2%} = {s['sharpe']:.2f}")
    print(f"5. Luck's usual swing       1 / root of {s['years']:.1f} years = {s['swing']:.3f}")
    print(f"6. t = Sharpe / swing       {s['t']:.2f}")
    print(f"   Check, without the year: average / (scatter / root of rows) = {s['t_direct']:.2f}")


if __name__ == "__main__":
    main(sys.argv[1:])
