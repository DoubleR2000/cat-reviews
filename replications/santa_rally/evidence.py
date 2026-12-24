"""I-063: how much the judged evidence is worth. Reported, not judged; added 22 December 2026. Prints only.

    python evidence.py [power] [independence] [concentration] [splits] [ordinary] [cleaning]
                                             [spans] [sources] [funds]

- power: the smallest edge each judged line could detect, from the three studies' numbers.json (no price data needed).
- independence: Line 1 against the 24 indices outside the US seen before it, year by year: correlation, and what
  is left of Line 1 once the seen markets' edge is taken out.
- concentration: the share of the profit (log returns) from the best 3, 5 and 10 trades; the edge without the best 5.
- splits: the recent years' edge for every start year from 2008 to 2013.
- ordinary: Line 1 with the ordinary week measured over the 250 sessions before each entry, not over all the years.
- cleaning: the years the clean-start rule removed, and Line 1 with them put back.
- spans: how many calendar days the windows cover.
- sources: each judged file joins two sources (the `source` column); Line 1 on either side of the join, and the
  same years on the seen markets, whose files don't change source together.
- funds: Hirsch's window in the US-listed funds of nine judged countries, dividends included.
"""
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import polars as pl

from mechanisms import etf_frame
from reports import SEEN, US, series
from rules import drop_closed_days, hirsch_windows, per_calendar_day, yearly_edges
from run import (COST_INDEX, DATA, FIRST_YEAR_INDICES, FUTURES, HERE, LAST_YEAR, MSCI, T_ONE_SIDED,
                 T_TWO_SIDED, index_series, index_windows, load_csv, t_stat)

POWER_Z = NormalDist().inv_cdf(0.80)
T_GOLD, T_SECTORS = 2.64, 2.71                   # the bars of the gold_turn and santa_sectors plans
MIN_MARKETS = 5
TRIMMED = ("UAE", "Pakistan")
SPLIT_STARTS = range(2008, 2014)
FADED_FROM = 2011
YEAR_BEFORE = 250                                # sessions
LAST_YEAR_BEFORE_JOIN = 2011                     # twelve of the thirteen files change source in July-November 2012
COUNTRY_FUNDS = {"EWM": "Malaysia", "EZA": "South Africa", "THD": "Thailand", "TUR": "Turkey", "EIDO": "Indonesia",
                 "EPHE": "Philippines", "EDEN": "Denmark", "ENOR": "Norway", "UAE": "UAE"}


def judged_path(code):
    return DATA / "judged" / f"MSCI_{code}.csv"


def judged_windows():
    return pl.concat([index_windows(judged_path(c), n) for c, n in MSCI.items()], how="diagonal_relaxed")


def pooled(windows):
    return yearly_edges(windows.select("market", "year", "edge"), MIN_MARKETS)


def edge_and_t(yearly):
    edges = yearly["edge"].to_list()
    return f"{sum(edges) / len(edges):+.2%} a year, t {t_stat(edges):.2f} ({len(edges)} years)"


def judged_lines():
    """(label, edge, t, bar, threshold) for each judged line of the three studies."""
    santa, sectors, gold = (json.loads((HERE.parent / study / "numbers.json").read_text(encoding="utf-8"))
                            for study in ("santa_rally", "santa_sectors", "gold_turn"))
    lines = [("equities", santa["equities"], T_ONE_SIDED, 0.005)]
    lines += [(name, santa[name], T_TWO_SIDED, threshold) for name, (_, threshold) in FUTURES.items()]
    lines += [(name, gold[name], T_GOLD, 0.005) for name in ("metals", "miners")]
    lines += [(name, sectors[key], T_SECTORS, 0.005) for name, key in
              (("US sectors", "line1"), ("EU sectors", "line2"), ("cyclicals", "line3"))]
    return [(name, n.get("mean_yearly_edge", n.get("spread")), n["t"], bar, threshold)
            for name, n, bar, threshold in lines]


def power():
    print("\nSmallest edge each line could detect 8 times in 10, (bar + 0.84) x standard error:")
    for label, edge, t, bar, threshold in judged_lines():
        se = edge / t
        print(f"  {label:<12} edge {edge:+.2%}  standard error {se:.2%}  detects {(bar + POWER_Z) * se:.2%}  "
              f"asked for {threshold:.2%}")


def seen_windows():
    """The 24 non-US indices over Line 1's years, with Line 1's own cost and baseline."""
    parts = []
    for code, name in SEEN.items():
        if code in US:
            continue
        d = series(DATA / "seen" / f"{code}.csv")
        parts.append(with_line1_edge(d, name))
    return pl.concat(parts, how="diagonal_relaxed")


def with_line1_edge(d, market):
    w = hirsch_windows(d).filter(pl.col("year").is_between(FIRST_YEAR_INDICES, LAST_YEAR))
    base = per_calendar_day(d.filter(pl.col("date").is_between(w["entry"].min(), w["exit"].max())))
    return w.with_columns(market=pl.lit(market), edge=pl.col("ret") - COST_INDEX - pl.col("span") * base)


def regression(y, x):
    """Least squares y = left_over + beta x. Returns correlation, beta, left_over and its t."""
    n, my, mx = len(y), sum(y) / len(y), sum(x) / len(x)
    sxx = sum((b - mx) ** 2 for b in x)
    syy = sum((a - my) ** 2 for a in y)
    sxy = sum((a - my) * (b - mx) for a, b in zip(y, x))
    beta = sxy / sxx
    left_over = my - beta * mx
    sse = sum((a - left_over - beta * b) ** 2 for a, b in zip(y, x))
    se = math.sqrt(sse / (n - 2) * (1 / n + mx * mx / sxx))
    return sxy / math.sqrt(sxx * syy), beta, left_over, left_over / se


def independence():
    judged, seen = pooled(judged_windows()), pooled(seen_windows())
    both = judged.join(seen, on="year", suffix="_seen").sort("year")
    corr, beta, left_over, t = regression(both["edge"].to_list(), both["edge_seen"].to_list())
    print("\nAre the 13 judged markets new evidence?")
    print(f"  13 judged:           {edge_and_t(judged)}")
    print(f"  24 seen, not US:     {edge_and_t(seen)}")
    print(f"  correlation of the yearly edges {corr:.2f}, beta {beta:.2f}; left over {left_over:+.2%} a year, t {t:.2f}")


def concentration():
    w = judged_windows().with_columns(net=pl.col("ret") - COST_INDEX).sort("net", descending=True)
    logs = w["net"].log1p()
    print("\nWhere the profit comes from (log returns after costs):")
    for k in (3, 5, 10):
        print(f"  best {k:>2} trades: {logs.head(k).sum() / logs.sum():.0%} of the profit")
    print(f"  without the best 5: {edge_and_t(pooled(w.slice(5)))}")


def splits():
    yearly = pooled(judged_windows())
    print(f"\nThe recent years, by where they are cut (bar t {T_ONE_SIDED}):")
    for start in SPLIT_STARTS:
        print(f"  {start}-{LAST_YEAR}: {edge_and_t(yearly.filter(pl.col('year') >= start))}")


def ordinary_before_entry(daily, windows, sessions=YEAR_BEFORE):
    """What each window's span of ordinary days earned over the `sessions` sessions that end at its entry, or over all
    there are when the prices start later than that."""
    d = daily.sort("date")
    return [r["span"] * per_calendar_day(d[max(0, r["entry_i"] - sessions):r["entry_i"] + 1])
            for r in windows.iter_rows(named=True)]


def ordinary():
    parts, short = [], 0
    for code, name in MSCI.items():
        w = index_windows(judged_path(code), name)
        short += (w["entry_i"] < YEAR_BEFORE).sum()
        before = pl.Series(ordinary_before_entry(index_series(judged_path(code)), w))
        parts.append(w.with_columns(edge=pl.col("ret") - COST_INDEX - before))
    yearly = pooled(pl.concat(parts, how="diagonal_relaxed"))
    print(f"\nWith the ordinary week measured over the {YEAR_BEFORE} sessions before each entry ({short} windows have fewer):")
    for label, years in (("all years", pl.col("year") > 0), (f"to {FADED_FROM - 1}", pl.col("year") < FADED_FROM),
                         (f"from {FADED_FROM}", pl.col("year") >= FADED_FROM)):
        print(f"  {label:<10} {edge_and_t(yearly.filter(years))}")


def uncut_windows(code, market):
    """Every window the vendor's file holds, with no clean-start rule."""
    d = drop_closed_days(load_csv(judged_path(code)).select("date", "close").drop_nulls().sort("date"))
    return with_line1_edge(d, market)


def cleaning():
    judged = judged_windows()
    codes = {name: code for code, name in MSCI.items()}
    print("\nThe clean-start rule (a gap over 14 days, or a full year under 225 bars, restarts a series):")
    for code, name in MSCI.items():
        kept, full = judged.filter(pl.col("market") == name), uncut_windows(code, name)
        if full.height != kept.height:
            print(f"  {name}: {kept.height} of {full.height} windows used; edge {kept['edge'].mean():+.2%} used, "
                  f"{full['edge'].mean():+.2%} on all")
    restored = [uncut_windows(codes[m], m) for m in TRIMMED]
    others = judged.filter(~pl.col("market").is_in(TRIMMED))
    print(f"  Line 1 with them put back: {edge_and_t(pooled(pl.concat([others, *restored], how='diagonal_relaxed')))}")


def spans():
    s = judged_windows()["span"]
    print(f"\nCalendar days in a window: {s.min()} to {s.max()}, median {s.median():.0f}, "
          f"{s.is_between(12, 14).mean():.0%} between 12 and 14")


def tagged_windows():
    """Line 1's windows, each with the source of its entry row and of its exit row."""
    tags = pl.concat([load_csv(judged_path(c)).select("date", "source", market=pl.lit(n)) for c, n in MSCI.items()])
    at = lambda day: tags.rename({"date": day, "source": f"{day}_source"})
    return judged_windows().join(at("entry"), on=["market", "entry"]).join(at("exit"), on=["market", "exit"])


def one_source(tagged):
    """The windows that start and end in the same source, by source."""
    whole = tagged.filter(pl.col("entry_source") == pl.col("exit_source"))
    return {tag: whole.filter(pl.col("entry_source") == tag) for tag in whole["entry_source"].unique().sort()}


def sources():
    print("\nEach judged file joins two sources. Line 1 on windows held wholly in one of them:")
    for tag, windows in one_source(tagged_windows()).items():
        yearly = pooled(windows)
        print(f"  {tag:<5} {windows.height} windows, {yearly['markets'].sum()} in years with {MIN_MARKETS} markets or more: "
              f"{edge_and_t(yearly)}")
    print("The same years, whatever the source:")
    before = pl.col("year") <= LAST_YEAR_BEFORE_JOIN
    for label, windows in (("13 judged", judged_windows()), ("24 seen, not US", seen_windows())):
        yearly = pooled(windows)
        print(f"  {label:<16} to {LAST_YEAR_BEFORE_JOIN}: {edge_and_t(yearly.filter(before))}; "
              f"after: {edge_and_t(yearly.filter(~before))}")


def fund_windows():
    return pl.concat([with_line1_edge(etf_frame(ticker).select("date", "close"), market)
                      for ticker, market in COUNTRY_FUNDS.items()], how="diagonal_relaxed")


def matched(windows, others):
    """Both sets cut to the market-years they share."""
    keys = ["market", "year"]
    return windows.join(others, on=keys, how="semi"), others.join(windows, on=keys, how="semi")


def funds():
    held, judged = fund_windows(), judged_windows()
    print("\nThe judged countries' US-listed funds (dollars, dividends in, New York closes, 0.10% round trip):")
    for ticker, market in COUNTRY_FUNDS.items():
        f, i = matched(held.filter(pl.col("market") == market), judged)
        own = held.filter(pl.col("market") == market)
        index = f"index, same {i.height} years {i['edge'].mean():+.2%}" if i.height else "no index years"
        print(f"  {ticker:<5} {market:<13} {own['year'].min()}-{own['year'].max()} edge {own['edge'].mean():+.2%}, "
              f"t {t_stat(own['edge'].to_list()):.2f}; {index}")
    yearly = pooled(held)
    edges = yearly["edge"].to_list()
    se = yearly["edge"].mean() / t_stat(edges)
    print(f"  pooled, years with {MIN_MARKETS} or more funds: {edge_and_t(yearly)}, {yearly['year'].min()}-"
          f"{yearly['year'].max()}, positive in {sum(e > 0 for e in edges)}; detects {(T_ONE_SIDED + POWER_Z) * se:.2%}")
    shared_funds, shared_index = matched(held.filter(pl.col("year") >= yearly["year"].min()), judged)
    for label, windows in (("funds", shared_funds), ("indices", shared_index)):
        print(f"  market-years both have, {label}: {windows.height} windows, {edge_and_t(pooled(windows))}")


CHECKS = {f.__name__: f for f in (power, independence, concentration, splits, ordinary, cleaning, spans, sources, funds)}

if __name__ == "__main__":
    for check in sys.argv[1:] or CHECKS:
        CHECKS[check]()
