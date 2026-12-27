"""Altucher's outside month on your own daily prices.

    python your_prices.py                                      # every CSV in data/my_prices
    python your_prices.py "my folder" --cost 0.05 --dates DMY
    python your_prices.py --compare rt/your_prices_trades.csv  # checks RealTest lists the same trades

A price file needs Date, High, Low and Close columns, all adjusted the same way. A trade enters at the last close of an
outside month and exits at the last close of the next month. The month in progress is left out, and so is a first month
whose start is missing (the file opens after the 4th). Writes nothing.
"""
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import reader  # noqa: E402
from rules import cases, months, whole_months  # noqa: E402


def month_bars(daily):
    return months(whole_months(daily if "open" in daily.columns else daily.with_columns(open="close")))


def outside_trades(daily, market):
    """The market's closed trades, entry and exit on the days they are filled."""
    last_day = daily.group_by(date=pl.col("date").dt.truncate("1mo")).agg(day=pl.col("date").max()).sort("date")
    bars = month_bars(daily).join(last_day, on="date").with_columns(exit=pl.col("day").shift(-1))
    return cases(bars, 0).select(market=pl.lit(market), entry="day", exit="exit", ret="next_ret")


def body(a, markets):
    trades = pl.concat([outside_trades(d, m) for m, d in markets.items()])
    if trades.is_empty():
        raise reader.BadPrices("No outside month with a finished month after it in these prices.")
    ordinary = {(m,): month_bars(d)["next_ret"].mean() for m, d in markets.items()}
    reader.show_trades(trades)
    reader.show_summary(trades, a.cost / 100, ordinary)
    return reader.compare(trades, reader.realtest_trades(a.compare)) if a.compare else 0


def main(argv=None):
    return reader.run(body, reader.parser("Altucher's outside month on your own daily prices."), argv,
                      ("high", "low", "close"))


if __name__ == "__main__":
    sys.exit(main())
