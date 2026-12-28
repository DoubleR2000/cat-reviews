"""Altucher's end-of-month panic on your own daily prices.

    python your_prices.py                                      # every CSV in data/my_prices
    python your_prices.py "my folder" --cost 0.10 --dates DMY
    python your_prices.py --compare rt/your_prices_trades.csv  # checks RealTest lists the same trades

A price file needs Date, Open and Close columns. Buy the close of a month's last trading day after a fall of 1% or more that day,
sell at the next open. Two readings of the fall: from_close measures it from the close of the day before, from_open from the same day's
open. The summary keeps the book's years, up to June 2003, apart from the later ones: only the later ones can judge the rule. It lists
finished trades and gives no orders. Writes nothing.
"""
import sys
from datetime import date
from pathlib import Path

import polars as pl

from rules import READINGS, every_night

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import reader  # noqa: E402

BOOK_END = date(2003, 6, 30)
COST = 0.05                                      # % for the round trip, as in our own study


def body(a, markets):
    nights = pl.concat([every_night(d).select("entry", "exit", "ret", *READINGS, market=pl.lit(m)) for m, d in markets.items()])
    trades = pl.concat([nights.filter(r).select("market", "entry", "exit", "ret", rule=pl.lit(r)) for r in READINGS])
    if trades.is_empty():
        raise reader.BadPrices("No month whose last day fell 1% or more, with a day after it, in these prices.")
    reader.show_trades(trades)
    by_years = pl.when(pl.col("entry") <= BOOK_END).then(pl.lit(" to 2003-06")).otherwise(pl.lit(" after"))
    named = lambda d: d.with_columns(market=pl.col("market") + by_years)  # noqa: E731
    ordinary = {(r, m): mean for m, mean in named(nights).group_by("market").agg(pl.col("ret").mean()).iter_rows() for r in READINGS}
    reader.show_summary(named(trades), a.cost / 100, ordinary)
    print("\nJudge the rule on the years after June 2003: the author showed it on the earlier ones. \"Ordinary\" is the average night of the "
          "same market and years,\nclose to the next open, at no cost. Under 30 trades is too few to judge. The two readings share trades: don't add them up.")
    return reader.compare(trades, reader.realtest_trades(a.compare)) if a.compare else 0


def main(argv=None):
    return reader.run(body, reader.parser("Altucher's end-of-month panic on your own daily prices.", cost=COST), argv, ("open", "close"))


if __name__ == "__main__":
    sys.exit(main())
