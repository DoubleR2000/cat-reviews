"""Connors' RSI(4) PowerZones on your own daily prices.

    python your_prices.py                                      # every CSV in data/my_prices
    python your_prices.py "my folder" --cost 0.10 --dates DMY
    python your_prices.py --compare rt/your_prices_trades.csv  # checks RealTest lists the same units

A price file needs Date and Close columns. Above the 200-day average, buy at the close when RSI(4) closes under 30; buy a second,
equal unit at a later close under 25; sell all at the close when RSI(4) closes above 55. A trade's return is the average of its units'.
The summary keeps the years up to 2017, which the book's test covers, apart from the later ones: only the later ones can judge the
rule. At the end it says where each market stands on the last day of its file. Writes nothing.
"""
import sys
from pathlib import Path

import polars as pl

from rules import forward, trades, welch_t, with_indicators

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import reader  # noqa: E402

BOOK_LAST_YEAR = 2017
PERIODS = {f"to {BOOK_LAST_YEAR}": pl.col("date").dt.year() <= BOOK_LAST_YEAR,
           f"from {BOOK_LAST_YEAR + 1}": pl.col("date").dt.year() > BOOK_LAST_YEAR}
LONGEST_AVERAGE = 200


def units(daily, market):
    """One row per unit bought in a closed trade, named as the two strategies in rt/your_prices.rts."""
    closes = daily.select("date", "close")
    both = pl.concat([trades(daily).select(entry=pl.col(column), exit="exit", rule=pl.lit(rule)).drop_nulls("entry")
                      for column, rule in (("entry", "first_unit"), ("added", "second_unit"))])
    return (both.join(closes.rename({"date": "entry", "close": "bought"}), on="entry").join(closes.rename({"date": "exit", "close": "sold"}), on="exit")
            .select("rule", "entry", "exit", market=pl.lit(market), ret=pl.col("sold") / pl.col("bought") - 1))


def show_trades(listed):
    print(f"{'Market':<22}{'Entry':<12}{'Second unit':<13}{'Exit':<12}{'Return':>9}")
    for r in listed.sort("market", "entry").iter_rows(named=True):
        print(f"{r['market']:<22}{r['entry']!s:<12}{str(r['added'] or '-'):<13}{r['exit']!s:<12}{r['ret']:>+9.2%}")


def by_period(markets, listed):
    """The trades named by market and period, and each market's returns from every uptrend day over the median hold."""
    parts, ordinary = [], {}
    for m, d in markets.items():
        for name, years in PERIODS.items():
            part = listed.filter(pl.col("market") == m).with_columns(date="entry").filter(years)
            if part.height:
                hold = int(round(part["bars"].median()))
                parts.append(part.with_columns(market=pl.lit(f"{m} {name}")))
                ordinary[(f"{m} {name}",)] = forward(d, hold).filter(years & pl.col("uptrend"))["ret"]
    return pl.concat(parts), ordinary


def show_t(named, ordinary, cost):
    """The edge's t for every line of the summary with enough trades to have one."""
    for (name,), holds in ordinary.items():
        net = named.filter(pl.col("market") == name)["ret"] - cost
        if net.len() > 1 and holds.len() > 1:
            print(f"{name}: t of the edge {welch_t(net, holds):.2f}")


def show_last_day(daily, market):
    last = with_indicators(daily).tail(1).row(0, named=True)
    now = trades(daily, still_open=True).filter(pl.col("exit").is_null())
    held = "no trade open" if now.is_empty() else (f"a trade open since {now['entry'][0]}, {now['units'][0]} unit{'s' if now['units'][0] > 1 else ''}, "
                                                   f"{now['ret'][0]:+.2%} so far")
    if daily.height < LONGEST_AVERAGE:
        print(f"{market}, {last['date']}: only {daily.height} days, too few for a {LONGEST_AVERAGE}-day average, so no trade is possible yet.")
        return
    side = "above" if last["uptrend"] else "not above"
    print(f"{market}, {last['date']}: {held}. RSI(4) is {last['rsi']:.1f} and the close is {side} its {LONGEST_AVERAGE}-day average.")


def body(a, markets):
    listed = pl.concat([trades(d).with_columns(market=pl.lit(m)) for m, d in markets.items()])
    if listed.is_empty():
        raise reader.BadPrices("No finished trade in these prices. The rule needs 200 days before the first one.")
    show_trades(listed)
    named, ordinary = by_period(markets, listed)
    reader.show_summary(named, a.cost / 100, {k: v.mean() for k, v in ordinary.items()})
    print()
    show_t(named, ordinary, a.cost / 100)
    print(f"\nJudge the rule on the years from {BOOK_LAST_YEAR + 1}: the book's test covers the earlier ones. \"Ordinary\" is the same market bought on any day it "
          "closed above\nits 200-day average and held as long as the median trade, at no cost. Under 30 trades is too few to judge, and an edge with a t under the review's 2.39 may be luck.\n\n"
          "Where the rule stands on the last day of each file:")
    for m, d in markets.items():
        show_last_day(d, m)
    return reader.compare(pl.concat([units(d, m) for m, d in markets.items()]), reader.realtest_trades(a.compare), "units") if a.compare else 0


def main(argv=None):
    return reader.run(body, reader.parser("Connors' RSI(4) PowerZones on your own daily prices."), argv)


if __name__ == "__main__":
    sys.exit(main())
