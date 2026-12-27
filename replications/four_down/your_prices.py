"""Altucher's four down closes on your own daily prices.

    python your_prices.py                                      # every CSV in data/my_prices
    python your_prices.py "my folder" --cost 0.10 --dates DMY
    python your_prices.py --compare rt/your_prices_trades.csv  # checks RealTest lists the same trades

A price file needs Date and Close columns. Buy a close after four straight down closes, sell at the next close. Two readings:
fourth_only takes the 4th down close of a run and no later one, four_or_more the 4th and every further one. A close equal to the
one before ends a run. The summary keeps the book's years, up to 2003, apart from the later ones: only the later ones can judge
the rule. Writes nothing.
"""
import sys
from pathlib import Path

import polars as pl

from rules import READINGS, every_day

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import reader  # noqa: E402

BOOK_LAST_YEAR = 2003
COST = 0.05                                      # % for the round trip, as in our own study


def body(a, markets):
    days = pl.concat([every_day(d).select("entry", "exit", "ret", *READINGS, market=pl.lit(m)) for m, d in markets.items()])
    trades = pl.concat([days.filter(r).select("market", "entry", "exit", "ret", rule=pl.lit(r)) for r in READINGS])
    if trades.is_empty():
        raise reader.BadPrices("No four straight down closes with a next close in these prices.")
    reader.show_trades(trades)
    by_years = pl.when(pl.col("entry").dt.year() <= BOOK_LAST_YEAR).then(pl.lit(f" to {BOOK_LAST_YEAR}")).otherwise(pl.lit(f" from {BOOK_LAST_YEAR + 1}"))
    named = lambda d: d.with_columns(market=pl.col("market") + by_years)  # noqa: E731
    ordinary = {(r, m): mean for m, mean in named(days).group_by("market").agg(pl.col("ret").mean()).iter_rows() for r in READINGS}
    reader.show_summary(named(trades), a.cost / 100, ordinary)
    print(f"\nJudge the rule on the years from {BOOK_LAST_YEAR + 1}: the author showed it on the earlier ones. \"Ordinary\" is the average day of the "
          "same market and years,\nclose to close, at no cost. Under 30 trades is too few to judge. The two readings share trades: don't add them up.")
    return reader.compare(trades, reader.realtest_trades(a.compare)) if a.compare else 0


def main(argv=None):
    return reader.run(body, reader.parser("Altucher's four down closes on your own daily prices.", cost=COST), argv)


if __name__ == "__main__":
    sys.exit(main())
