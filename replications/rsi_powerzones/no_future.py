"""Does any I-041 trade use a later price? Every market is cut at 25 dates, and its past trades must not change.

    python no_future.py          # prints the counts, writes nothing; exit code 1 if any past trade changes
    python no_future.py --live   # also writes no_future.json

At each cut only the prices and dividends up to that day are kept, dividends are added back again from those alone, and the
trades finished by that day are listed again. They must be the ones the whole history gives. The same check is then run on a rule that
peeks five days ahead, to show it would be caught. One thing does look at the whole history: the day each series starts (run.py).
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import polars as pl

from rules import trades
from run import HERE, MARKETS, prices, read

CUTS, FIRST_BAR, PEEK, WORKERS = 25, 300, 5, 4
SHOWN = ["entry", "added", "exit"]


def peeking(daily, days=PEEK):
    """The same bars with each close replaced by the one `days` later."""
    return daily.with_columns(close=pl.col("close").shift(-days)).drop_nulls("close")


def changed(daily, divs, rule):
    """At each cut date, whether the trades finished by then differ once the later prices and dividends are gone."""
    whole, out = rule(daily, divs), []
    for i in range(CUTS):
        cut = daily["date"][FIRST_BAR + i * (daily.height - 1 - FIRST_BAR) // CUTS]
        known = rule(daily.filter(pl.col("date") <= cut), divs.filter(pl.col("date") <= cut))
        out.append(not whole.filter(pl.col("exit") <= cut).equals(known))
    return out


def honest(daily, divs):
    return trades(prices.total_return(daily, divs)).select(SHOWN)


def peeker(daily, divs):
    return trades(peeking(prices.total_return(daily, divs))).select(SHOWN)


def one_market(row):
    daily, divs = read(row)
    ours, planted = changed(daily, divs, honest), changed(daily, divs, peeker)
    return {"cuts": len(ours), "changed": sum(ours), "changed_when_peeking": sum(planted)}


def main(argv):
    with ProcessPoolExecutor(WORKERS) as pool:
        each = list(pool.map(one_market, MARKETS.to_dicts()))
    counts = {k: sum(m[k] for m in each) for k in each[0]}
    print(f"{counts['cuts']:,} cut dates on {MARKETS.height} markets: past trades changed at {counts['changed']}; "
          f"with a planted {PEEK}-day peek, at {counts['changed_when_peeking']}")
    if "--live" in argv:
        (HERE / "no_future.json").write_text(json.dumps(counts, indent=1), encoding="utf-8", newline="\n")
        print("Wrote no_future.json.")
    else:
        print("Would write no_future.json. Add --live.")
    return 1 if counts["changed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
