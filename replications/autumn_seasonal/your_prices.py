"""Donnelly's autumn short on your own daily prices.

    python your_prices.py                                      # every CSV in data/my_prices
    python your_prices.py "my folder" --cost 0.05 --dates DMY
    python your_prices.py --compare rt/your_prices_trades.csv  # checks RealTest lists the same trades

A price file needs Date and Close columns. Each year: short at the last close before 16 September, out at the last close on
or before 9 October. Returns are the short's: a fall in the market is a gain. A window your prices don't fully cover is left
out, and so is one that isn't over. The summary keeps the author's own years, 1990-2020, apart from the others: he found the
dates in those, so only the other years can judge them. Writes nothing.
"""
import sys
from pathlib import Path

import polars as pl

from rules import AUTUMN, ordinary_windows, window_trades

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import reader  # noqa: E402

AUTHORS = "1990-2020"                             # the author's own years
COST = 0.05                                      # % for the round trip, as in our own study


def _split(df, day):
    """The author's years, or the others, by the year of `day`."""
    inside = pl.col(day).dt.year().is_between(*map(int, AUTHORS.split("-")))
    return df.with_columns(years=pl.when(inside).then(pl.lit(AUTHORS)).otherwise(pl.lit("other years")))


def body(a, markets):
    windows = {m: window_trades(d, *AUTUMN) for m, d in markets.items()}
    windows = {m: w for m, w in windows.items() if w.height}
    if not windows:
        raise reader.BadPrices("No whole window from 16 September to 9 October in these prices.")
    trades = pl.concat([w.select("entry", "exit", market=pl.lit(m), ret=-pl.col("ret")) for m, w in windows.items()])
    reader.show_trades(trades)
    summary = _split(trades, "entry").with_columns(market=pl.col("market") + " " + pl.col("years"))
    ordinary = {(f"{m} {years}",): -part["ret"].mean() for m, w in windows.items()
                for (years,), part in _split(ordinary_windows(markets[m], w)[0], "date").partition_by("years", as_dict=True).items()}
    reader.show_summary(summary, a.cost / 100, ordinary)
    print(f"\nJudge the rule on the other years: the author found his dates in {AUTHORS}. \"Ordinary\" is the average short as long in the "
          "same years, at no cost.\nUnder 30 trades is too few to judge. A fund that starts in the 1990s has only a handful of other years.")
    return reader.compare(trades, reader.realtest_trades(a.compare)) if a.compare else 0


def main(argv=None):
    return reader.run(body, reader.parser("Donnelly's autumn short on your own daily prices.", cost=COST), argv)


if __name__ == "__main__":
    sys.exit(main())
