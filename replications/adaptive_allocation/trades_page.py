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
from run import COST  # noqa: E402


def study():
    listed = pl.read_csv(trade_report.DOCS / "files" / "I-065" / "trades.csv", try_parse_dates=True)
    prices = wide(pl.read_csv(HERE / "markets.csv"))
    closes = {f: prices.select("date", close=pl.col(f)) for f in prices.columns if f != "date"}
    months = listed.select("entry", "exit").unique().sort("entry")
    at = lambda f, d: closes[f].filter(pl.col("date") == d)["close"][0]  # noqa: E731

    def ordinary(first, last):
        """The average month of any of the ten funds, over the months entered from `first` to `last`, at no cost."""
        held = months.filter(pl.col("entry").is_between(first, last))
        return float(np.mean([at(f, x) / at(f, e) - 1 for e, x in held.iter_rows() for f in closes]))
    book, after, recent, every = (ordinary(date(a, 1, 1), date(b, 12, 31)) for a, b in ((2007, 2014), (2015, 2026), (2024, 2026), (2007, 2026)))
    net = listed.select(market="fund", entry="entry", exit="exit", net=pl.col("ret") - 2 * COST)
    band = trade_report.rolling(net)[-1]
    assert band["lo"][0] <= recent <= band["hi"][0], "the page says the ordinary month of 2024-2026 lies inside Exhibit 4's band"
    return trade_report.Study("I-065", "Adaptive Asset Allocation", "One trade is one fund held for one month: entry at the close after a month's end, exit at the close "
                 "after the next. The list is in [trades.csv](../files/I-065/trades.csv). Each trade counts once here, whatever its weight, so a holding of 1% weighs as much as one of 90%: "
                 "these exhibits describe the picks, not the portfolio. The 0.10% round trip is charged on every trade, as if each fund were exited and entered again every month; "
                 "the review charges only what changes. Funds held in the same month move together, so the t values in Exhibit 3 and the band in Exhibit 4 are drawn too kindly. "
                 f"To judge the averages below, compare them with an ordinary month of any of the ten funds, at no cost: {book:+.2%} in 2007–2014, {after:+.2%} since 2015 and "
                 f"{recent:+.2%} in 2024–2026. Only the trades pay the 0.10%, so that comparison is hard on them. The last figure lies inside "
                 "Exhibit 4's grey band, so the recent trades can't be told from ordinary ones. There are about three trades a month and not five, because minimum variance often "
                 "gives some of the top five nothing.",
                 net, closes, every,
                 (date(2007, 7, 1), date(2014, 12, 31)), split_total=True,
                 baseline_is=f"any of the ten funds over any of these months, at no cost; in 2024–2026 alone it was {recent:+.2%}")


if __name__ == "__main__":
    trade_report.ADAPTERS["I-065"] = study
    trade_report.main(["I-065", *sys.argv[1:]])
