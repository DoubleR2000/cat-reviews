"""Hirsch's Santa Claus window on your own daily prices.

    python your_prices.py                          # every CSV in data/my_prices (made-up prices until you add yours)
    python your_prices.py "my folder" --cost 0.05 --from 1997 --dates DMY
    python your_prices.py --holidays 2026-12-25,2027-01-01   # also dates the coming window
    python your_prices.py --compare rt/your_prices_trades.csv # checks RealTest lists the same trades

A price file needs a Date and a Close column, one row per trading day; other columns are ignored. The return is close
to close on the Close you supply: use a dividend-adjusted close to count dividends. Prints only, writes nothing.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import reader  # noqa: E402
from rules import WINDOW_BARS, hirsch_windows, per_calendar_day, yearly_edges

MIN_YEARS_FOR_T = 20
MIN_DAYS_FOR_ORDINARY = 250                      # trading days: with fewer, the window itself is most of the average


def market_windows(daily, market, cost, first_year=None):
    """The market's windows, each with its edge over an ordinary stretch of the same number of calendar days.

    `ordinary` and `edge` are null when the windows span too few prices to say what is ordinary."""
    w = hirsch_windows(daily)
    if w.height and first_year:
        w = w.filter(pl.col("year") >= first_year)
    if w.is_empty():
        return w
    span = daily.filter(pl.col("date").is_between(w["entry"].min(), w["exit"].max()))
    enough = span.height >= MIN_DAYS_FOR_ORDINARY
    ordinary = pl.col("span") * (per_calendar_day(span) if enough else pl.lit(None, dtype=pl.Float64))
    return w.with_columns(market=pl.lit(market), ordinary=ordinary, edge=pl.col("ret") - cost - ordinary)


def coming_window(sessions, holidays):
    """(entry, exit) of the first window that ends after the last session, counting weekdays that aren't in `holidays`
    as sessions from then on."""
    last_date = sessions[-1]
    year = last_date.year
    still_open = sum(s.year == year for s in sessions) < 2 and sum(s.year == year - 1 for s in sessions) >= WINDOW_BARS - 1
    if still_open:
        year -= 1
    days, d = list(sessions), last_date + timedelta(days=1)
    while d <= date(year + 1, 1, 31):
        if d.weekday() < 5 and d not in holidays:
            days.append(d)
        d += timedelta(days=1)
    this, following = [x for x in days if x.year == year], [x for x in days if x.year == year + 1]
    return this[-(WINDOW_BARS - 1)], following[1]


def _percent(value, width):
    return f"{'n/a':>{width}}" if value is None else f"{value:>+{width}.2%}"


def report(windows, cost):
    print(f"{'Market':<14}{'Entry':<12}{'Exit':<12}{'Return':>9}{'Ordinary':>10}{'Edge':>9}")
    for r in windows.sort("market", "entry").iter_rows(named=True):
        print(f"{r['market']:<14}{r['entry']!s:<12}{r['exit']!s:<12}{r['ret']:>+9.2%}"
              f"{_percent(r['ordinary'], 10)}{_percent(r['edge'], 9)}")
    print(f"\n{'Market':<14}{'Windows':>8}{'Rose':>7}{'Return':>9}{'Edge':>9}   (averages)")
    for r in (windows.group_by("market").agg(n=pl.len(), rose=(pl.col("ret") > 0).sum(), ret=pl.col("ret").mean(),
                                             edge=pl.col("edge").mean()).sort("market").iter_rows(named=True)):
        print(f"{r['market']:<14}{r['n']:>8}{r['rose']:>7}{r['ret']:>+9.2%}{_percent(r['edge'], 9)}")
    judged = windows.drop_nulls("edge")
    if judged.height < windows.height:
        print(f"\nn/a: an ordinary stretch needs {MIN_DAYS_FOR_ORDINARY} trading days between a market's first entry and last exit.")
    if judged.is_empty():
        return
    yearly = yearly_edges(judged.select("market", "year", "edge"), min_markets=1)["edge"]
    line = f"\nEdge a year over an ordinary stretch, after {cost:.2%} a round trip: {yearly.mean():+.2%} over {len(yearly)} years"
    if len(yearly) > 1 and yearly.std() > 0:
        line += f", t {yearly.mean() / (yearly.std() / len(yearly) ** 0.5):.2f}"
    print(line)
    if len(yearly) < MIN_YEARS_FOR_T:
        print(f"Under {MIN_YEARS_FOR_T} years: too few to judge.")


def parse_holidays(text):
    try:
        return {date.fromisoformat(h.strip()) for h in text.split(",")}
    except ValueError as e:
        raise reader.BadPrices(f"--holidays: {e}") from e


def show_coming(markets, holidays):
    print("\nComing window, if these are all the holidays left:")
    for m, d in markets.items():
        entry, exit_ = coming_window(d["date"].to_list(), holidays)
        print(f"{m:<14}entry {entry}, exit {exit_}  (prices end {d['date'][-1]})")


def body(a, markets):
    holidays = parse_holidays(a.holidays) if a.holidays else None
    found = [w for w in (market_windows(d, m, a.cost / 100, a.first_year) for m, d in markets.items()) if w.height]
    if not found:
        raise reader.BadPrices("No complete window: the prices must run from December into January.")
    windows = pl.concat(found)
    report(windows, a.cost / 100)
    if holidays is not None:
        show_coming(markets, holidays)
    if not a.compare:
        return 0
    rt = reader.realtest_trades(a.compare)
    if a.first_year:
        rt = rt.filter(pl.col("entry").dt.year() >= a.first_year)
    return reader.compare(windows, rt, "windows")


def main(argv=None):
    p = reader.parser("Hirsch's Santa Claus window on your own daily prices.")
    p.add_argument("--from", dest="first_year", type=int, help="first December to use")
    p.add_argument("--holidays", help="your market's coming holidays, YYYY-MM-DD, comma separated")
    return reader.run(body, p, argv)


if __name__ == "__main__":
    sys.exit(main())
