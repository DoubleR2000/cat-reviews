"""Adaptive Asset Allocation (Fig 35.7) on your own daily prices.

    python your_prices.py                                      # every CSV in data/my_funds, or the made-up prices until yours are there
    python your_prices.py "my folder" --cost 0.10 --from 2015-01-01
    python your_prices.py --compare rt/your_prices_trades.csv  # checks RealTest makes the same trades

A price file needs Date and Close columns, with dividends in the closes, and every file the same trading days. At each month's last
close: rank the funds by their return over 126 days, keep five, split the money for the lowest swings of the last 60 days, trade at the
next close. Prints the latest month-end weights, then the portfolio beside all your funds held equally. Gives no orders. Writes nothing.
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import perf  # noqa: E402
import reader  # noqa: E402
import rules  # noqa: E402

PICKS, MOMENTUM, COVARIANCE = 5, 126, 60
COST = 0.20                                      # % for buying and selling, as in our own study: 0.10% each way
SETTLED = 0.0003                                 # how far RealTest's 80 rounds may leave a weight from ours
MADE_UP = HERE / "made_up"


def one_frame(markets):
    """The closes side by side, from the first day all the funds have. Days only some of them have are refused."""
    if len(markets) < PICKS:
        raise reader.BadPrices(f"{len(markets)} price files: the rule needs at least {PICKS} funds")
    start = max(d["date"][0] for d in markets.values())
    days = set().union(*(d.filter(pl.col("date") >= start)["date"] for d in markets.values()))
    frame = pl.DataFrame({"date": sorted(days)})
    for name, d in markets.items():
        missing = days - set(d["date"])
        if missing:
            raise reader.BadPrices(f"{name} has no price on {min(missing)}, when another fund does"
                                   + (f", nor on {len(missing) - 1} other days" if len(missing) > 1 else "")
                                   + ". Every file must have the same days")
        frame = frame.join(d.select("date", pl.col("close").alias(name)), on="date")
    return frame


def month_ends(closes):
    """Each month's last day; the last day of the files counts only once a new month has begun."""
    return rules.signal_dates(closes["date"])[:-1]


def trades(closes, targets):
    """One row per fund and month: bought at the close after a month end, sold at the close after the next one."""
    days, close = closes["date"].to_list(), {f: closes[f].to_list() for f in rules.assets(closes)}
    signals = sorted(targets)
    out = []
    for signal, following in zip(signals, signals[1:]):
        i, j = days.index(signal) + 1, days.index(following) + 1
        out += [{"market": f, "signal": signal, "entry": days[i], "exit": days[j], "weight": w,
                 "ret": close[f][j] / close[f][i] - 1, "signal_close": close[f][i - 1]}
                for f, w in targets[signal].items() if w > 0]
    return pl.DataFrame(out)


def compare(ours, path, last_exit):
    """Print whether RealTest made the same trades; 1 when it didn't.

    RealTest buys whole shares and rounds down, so a weight may be off by the price of a share, and one worth less than a share isn't bought.
    """
    rt = pl.read_csv(path, infer_schema_length=0)
    shares = rt.select(market=pl.col("Symbol").str.to_uppercase(), entry=pl.col("DateIn").str.to_date(), shares=pl.col("QtyIn").cast(pl.Float64))
    theirs = reader.realtest_trades(path).join(shares, on=["market", "entry"]).filter(pl.col("rt_exit") <= last_exit)
    # Shares are set from the money the account has at the signal's close: what RealTest invested then, at that day's prices.
    both = ours.with_columns(pl.col("market").str.to_uppercase()).join(theirs, on=["market", "entry"], how="full", coalesce=True).sort("entry", "market")
    # A trade only RealTest has comes without the signal's close: its own buying price stands in.
    both = both.with_columns(pl.col("signal_close").fill_null(pl.col("price_in")))
    money = both.group_by("entry").agg(money=(pl.col("shares") * pl.col("signal_close")).sum(), one_of_each=pl.col("signal_close").sum())
    both = both.join(money, on="entry").with_columns(
        held=pl.col("shares").fill_null(0) * pl.col("signal_close") / pl.col("money"),
        one_share=pl.col("signal_close") / pl.col("money"),
        slack=(pl.col("signal_close") + pl.col("weight") * pl.col("one_of_each")) / pl.col("money") + SETTLED)
    lines, small, unbought = [], 0, 0
    for r in both.iter_rows(named=True):
        what = f"{r['market']} {r['entry']}"
        if r["weight"] is None and r["held"] < rules.CRUMB + r["one_share"]:
            small += 1
        elif r["weight"] is None:
            lines.append(f"{what}: only in RealTest")
        elif abs(r["held"] - r["weight"]) > r["slack"]:
            lines.append(f"{what}: weight {r['weight']:.2%} in Python, {r['held']:.2%} in RealTest")
        elif r["shares"] is None:
            unbought += 1
        elif r["exit"] != r["rt_exit"]:
            lines.append(f"{what}: exit {r['exit']} in Python, {r['rt_exit']} in RealTest")
        elif abs(r["rt_ret"] - r["ret"]) > reader.RETURN_TOLERANCE + reader.CENT / r["price_in"] * (2 + abs(r["ret"])) / 2:
            lines.append(f"{what}: return {r['ret']:+.2%} in Python, {r['rt_ret']:+.2%} in RealTest")
    print(f"\nPython and RealTest: {'AGREE' if not lines else 'DISAGREE'} on {theirs.height - small} trades.")
    if small:
        print(f"Not counted: {small} in RealTest with weights under {rules.CRUMB:.2%}, which Python leaves out.")
    if unbought:
        print(f"Not counted: {unbought} in Python worth about one share or less, which RealTest didn't buy.")
    for line in lines[:20]:
        print("  " + line)
    return 1 if lines else 0


def body(a, markets):
    closes = one_frame(markets)
    signals = month_ends(closes)
    targets = rules.schedule(closes, PICKS, MOMENTUM, COVARIANCE, "min_variance", dates=signals)
    targets = {d: {f: (w if w >= rules.CRUMB else 0.0) for f, w in t.items()} for d, t in targets.items()}
    if len(targets) < 2:
        raise reader.BadPrices(f"Too few days: the rule needs {MOMENTUM} days of history and then two month ends")
    ours = trades(closes, targets)
    latest = max(targets)
    print(f"{len(markets)} funds, {closes['date'][0]} to {closes['date'][-1]}. {ours.height} finished trades.\n\nWeights set at the close of {latest}, the last finished month:")
    for f, w in sorted(targets[latest].items(), key=lambda x: -x[1]):
        if w > 0:
            print(f"  {f:<22}{w:>7.1%}")
    first = max(min(targets), a.since)
    side = a.cost / 200
    equal = {d: {f: 1 / len(markets) for f in markets} for d in targets}
    print(f"\n{'From ' + str(first):<22}{'A year':>8}{'Swings':>8}{'Sharpe':>8}{'Worst fall':>12}{'Traded a year':>15}   (after {a.cost:.2f}% to buy and sell)")
    for name, t in (("The portfolio", targets), ("All funds equally", equal)):
        d = rules.backtest(closes, t, side).filter(pl.col("date") > first)
        s = perf.stats(d)
        years = (d["date"][-1] - d["date"][0]).days / 365.25
        print(f"{name:<22}{s['cagr']:>8.1%}{s['vol']:>8.1%}{s['sharpe']:>8.2f}{s['max_dd']:>12.1%}{d['turnover'].sum() / years:>14.1f}x")
    print("\nSharpe is the average yearly return over its swings, with nothing taken off for the interest cash earned.")
    return compare(ours, a.compare, ours["exit"].max()) if a.compare else 0


def main(argv=None):
    folder = reader.MY_FUNDS if any(reader.MY_FUNDS.glob("*.csv")) else MADE_UP
    p = reader.parser("Adaptive Asset Allocation on your own daily prices.", folder=folder, cost=COST)
    p.add_argument("--from", dest="since", type=date.fromisoformat, default=date(1900, 1, 1), help="first day of the summary, as 2015-01-01")
    return reader.run(body, p, argv)


if __name__ == "__main__":
    sys.exit(main())
