"""I-065: what US income tax on realised gains does to the book's portfolio. Reported, never judged; not advice.

    C:\\Python311\\python.exe tax.py          # prints the result, writes nothing
    C:\\Python311\\python.exe tax.py --live   # also writes tax.json

One stated case: a US investor in a taxable account. Each fund is held in lots, sold first in, first out. A gain
on a lot held a year or less is taxed at SHORT (37%, the top federal rate on ordinary income), on a longer-held
lot at LONG (20%). Each calendar year's short- and long-term results are netted the way the US rules net them, and
a net loss is carried forward. The tax is paid at the year's end out of every holding in proportion (that sale's
own gain is not taxed again). The prices have the dividends in them, so a dividend is taxed here as part of the gain
when the lot is sold, not in the year it is paid and not at its own rate. Not modelled: state tax, the 3.8%
investment-income tax, wash sales, trading costs, money left uninvested (it earns nothing here).
Every portfolio starts on the same day and trades at the close after each signal, as run.py does.
"""
import json
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import rules  # noqa: E402
import run  # noqa: E402
from data import wide  # noqa: E402

SHORT, LONG = 0.37, 0.20
PERIODS = {"book": run.BOOK, "after": run.JUDGED}


class Lot:
    def __init__(self, bought, value):
        self.bought, self.value, self.cost = bought, value, value


def sell(lots, amount, on):
    """Sell `amount` of one fund's lots, oldest first. Returns (short-term gain, long-term gain)."""
    short = long_ = 0.0
    while amount > 1e-12 and lots:
        lot = lots[0]
        part = min(1.0, amount / lot.value)
        gain = part * (lot.value - lot.cost)
        if (on - lot.bought).days > 365:
            long_ += gain
        else:
            short += gain
        amount -= part * lot.value
        lot.value, lot.cost = lot.value * (1 - part), lot.cost * (1 - part)
        if lot.value <= 1e-12:
            lots.pop(0)
    return short, long_


def year_tax(short, long_, carried, rates):
    """One year's tax: short and long results net against each other first, then the loss carried in.

    Returns (tax, loss carried out). A loss carried forward is applied to short-term gains first.
    """
    s_rate, l_rate = rates
    if short < 0 < long_:
        short, long_ = 0.0, long_ + short
    elif long_ < 0 < short:
        short, long_ = short + long_, 0.0
    if short <= 0 and long_ <= 0:
        return 0.0, carried - short - long_
    use = min(carried, max(short, 0.0))
    short, carried = short - use, carried - use
    use = min(carried, max(long_, 0.0))
    long_, carried = long_ - use, carried - use
    return max(short, 0.0) * s_rate + max(long_, 0.0) * l_rate, carried


def simulate(closes, targets, start, end, rates=(SHORT, LONG)):
    """Growth of 1 from the first trade on or after `start` to the last day before `end`, tax paid each year.

    `targets`: {signal date: {fund: weight}}; each is traded at the next close. Returns the growth multiple,
    the gains realised short- and long-term (in units of the starting money) and the tax paid.
    """
    dates = closes["date"].to_list()
    price = {a: closes[a].to_list() for a in rules.assets(closes)}
    trades = {i + 1: targets[d] for i, d in enumerate(dates) if d in targets and i + 1 < len(dates)}
    days = [i for i, d in enumerate(dates) if start <= d < end]
    first = min(i for i in trades if i >= days[0])
    lots, cash = {}, 1.0
    year = {"short": 0.0, "long": 0.0}
    realised = {"short": 0.0, "long": 0.0}
    carried = paid = 0.0

    def worth():
        return cash + sum(lot.value for held in lots.values() for lot in held)

    def settle():
        nonlocal carried, paid, cash
        tax, carried = year_tax(year["short"], year["long"], carried, rates)
        year["short"] = year["long"] = 0.0
        paid += tax
        keep = 1 - tax / worth()
        for held in lots.values():
            for lot in held:
                lot.value, lot.cost = lot.value * keep, lot.cost * keep
        cash *= keep

    for i in range(first, days[-1] + 1):
        if i > first:
            for a, held in lots.items():
                growth = price[a][i] / price[a][i - 1]
                for lot in held:
                    lot.value *= growth
            if dates[i].year != dates[i - 1].year:
                settle()
        if i in trades:
            total = worth()
            want = {a: w * total for a, w in trades[i].items()}
            for a in list(lots):
                have = sum(lot.value for lot in lots[a])
                if have > want.get(a, 0.0) + 1e-12:
                    s, lg = sell(lots[a], have - want.get(a, 0.0), dates[i])
                    for key, gain in (("short", s), ("long", lg)):
                        year[key] += gain
                        realised[key] += gain
            for a, v in want.items():
                have = sum(lot.value for lot in lots.get(a, []))
                if v > have + 1e-12:
                    lots.setdefault(a, []).append(Lot(dates[i], v - have))
            cash = total - sum(lot.value for held in lots.values() for lot in held)
    settle()                                                # the last, part year
    return {"growth": worth(), "years": (dates[days[-1]] - dates[first]).days / 365.25,
            "realised_short": realised["short"], "realised_long": realised["long"], "tax_paid": paid}


def report(closes, targets, start, end):
    before = simulate(closes, targets, start, end, rates=(0.0, 0.0))
    after = simulate(closes, targets, start, end)
    gains = after["realised_short"] + after["realised_long"]
    def a_year(r):
        return r["growth"] ** (1 / r["years"]) - 1
    return {"before_tax_a_year": a_year(before), "after_tax_a_year": a_year(after),
            "drag_a_year": a_year(before) - a_year(after),
            "short_term_share": after["realised_short"] / gains if gains > 0 else None,
            "tax_paid": after["tax_paid"]}


def main(live):
    closes = wide(pl.read_csv(HERE / "markets.csv"))
    names = rules.assets(closes)
    ends = run.month_ends(closes)
    book = rules.schedule(closes, 5, 126, 60, "min_variance", dates=ends)
    start = min(book)                                       # the ranking needs six months of prices; the others wait for it
    portfolios = {"the book's portfolio (35.7)": book,
                  "ten funds equally, monthly": {d: {a: 0.1 for a in names} for d in ends if d >= start},
                  "ten funds equally, yearly": {d: {a: 0.1 for a in names} for d in ends if d == start or (d > start and d.month == 12)}}
    out = {}
    for name, targets in portfolios.items():
        out[name] = {}
        for period, (start, end) in PERIODS.items():
            r = out[name][period] = report(closes, targets, start, end)
            share = "-" if r["short_term_share"] is None else f"{r['short_term_share']:.0%}"
            print(f"{name:30} {period:5}: {r['before_tax_a_year']:.2%} a year before tax, "
                  f"{r['after_tax_a_year']:.2%} after (drag {r['drag_a_year']:.2%}); short-term share {share}")
    if live:
        (HERE / "tax.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"Wrote {HERE / 'tax.json'}")


if __name__ == "__main__":
    main("--live" in sys.argv[1:])
