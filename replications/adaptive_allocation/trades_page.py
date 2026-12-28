"""The page of trades, docs/trades/I-065.md and its four charts, drawn by tools/trade_report.py from this study's list.

    python trades_page.py            # prints each chart's numbers, writes nothing
    python trades_page.py --live     # writes the page and the charts
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import trade_report  # noqa: E402
from data import wide  # noqa: E402


def study():
    listed = pl.read_csv(trade_report.DOCS / "files" / "I-065" / "trades.csv", try_parse_dates=True)
    prices = wide(pl.read_csv(HERE / "markets.csv"))
    closes = {f: prices.select("date", close=pl.col(f)) for f in prices.columns if f != "date"}
    since = listed.filter(pl.col("entry") >= date(2015, 1, 1)).select("entry", "exit").unique().sort("entry")
    at = lambda f, d: closes[f].filter(pl.col("date") == d)["close"][0]  # noqa: E731
    ordinary = float(np.mean([at(f, x) / at(f, e) - 1 for e, x in since.iter_rows() for f in closes]))
    return trade_report.Study("I-065", "Adaptive Asset Allocation", "One trade is one fund held for one month: entry at the close after a month's end, exit at the close "
                 "after the next. The list is in [trades.csv](../files/I-065/trades.csv). Each trade counts once here, whatever its weight, so a holding of 1% weighs as much as one of 90%: "
                 "these exhibits describe the picks, not the portfolio. The 0.20% round trip is charged on every trade, as if each fund were exited and entered again every month; "
                 "the review charges only what changes. Funds held in the same month move together, so the t values in Exhibit 3 and the band in Exhibit 4 are drawn too kindly.",
                 listed.select(market="fund", entry="entry", exit="exit", net=pl.col("ret") - 0.002), closes, ordinary,
                 (date(2007, 7, 1), date(2014, 12, 31)), split_total=True,
                 baseline_is="any of the ten funds over any of these months since 2015, at no cost")


if __name__ == "__main__":
    trade_report.ADAPTERS["I-065"] = study
    trade_report.main(["I-065", *sys.argv[1:]])
