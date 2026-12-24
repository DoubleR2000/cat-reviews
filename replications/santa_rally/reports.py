"""I-063 reported, not judged: the decade table for the main indices, and attacks on Line 1's verdict. Prints only.

    python reports.py

- Decades: Hirsch's window on each of the 29 seen indices, per decade (a decade shown with >= 8 windows): mean
  return, edge over a normal 7-day stretch of the same span (that decade's baseline), share of up years.
  Pooled US vs ex-US per decade (mean over markets each year; t across years).
- Attacks on Line 1 (13 unseen MSCI countries): leave one country out; two halves; Turkey's 1999 window removed;
  the same 7-bar window slid k trading days from the turn of the year (where does the turn rank?).
- Inference on Line 1 (`reports.py inference`): bootstrap interval, wild bootstrap, sign test, dependence between
  years, and the markets present in every year (inference.py).
"""
import sys

import polars as pl

from rules import drop_closed_days, hirsch_windows, per_calendar_day, turn_windows, yearly_edges
from run import COST_INDEX, DATA, FIRST_YEAR_INDICES, GAP_DAYS, LAST_YEAR, MSCI, index_windows, load_csv, prices, t_stat

US = ("SP500", "DJIA", "COMP", "NDX", "RUT")
SEEN = {"SP500": "S&P 500", "DJIA": "Dow", "COMP": "Nasdaq Comp", "NDX": "Nasdaq 100", "RUT": "Russell 2000",
        "TSX": "TSX", "UKX": "FTSE 100", "FTSE250": "FTSE 250", "DAX": "DAX", "CAC": "CAC 40", "SX5E": "Euro Stoxx 50",
        "SMI": "SMI", "IBEX": "IBEX", "FTSEMIB": "FTSE MIB", "AEX": "AEX", "OMXS30": "OMXS30", "ATX": "ATX",
        "BEL20": "BEL 20", "NKY": "Nikkei", "TOPIX": "TOPIX", "HSI": "Hang Seng", "KOSPI": "KOSPI", "TAIEX": "TAIEX",
        "STI": "STI", "ASX200": "ASX 200", "NIFTY": "Nifty", "SENSEX": "Sensex", "IBOV": "Ibovespa", "NZ50G": "NZX 50"}
MIN_PER_DECADE = 8
HERE_TAX = __import__('pathlib').Path(__file__).resolve().parent / "tax.csv"
CURRENT_DECADE = 2020                             # 2020-25: 6 windows, shown and labelled as partial
pl.Config.set_ascii_tables(True)
pl.Config.set_tbl_rows(200)
pl.Config.set_tbl_cols(20)
pl.Config.set_tbl_width_chars(200)


def series(path):
    d = drop_closed_days(load_csv(path).select("date", "close").drop_nulls().sort("date"))
    return d.filter(pl.col("date") >= prices.clean_start(d, max_gap_days=GAP_DAYS))


def shifted(d, k, years=(None, None)):
    """Hirsch's window moved k bars (negative = earlier), with each decade's own span baseline."""
    d = d.with_row_index("i")
    w = hirsch_windows(d.drop("i"))
    if w.is_empty():
        return w
    lo, hi = years
    w = w.filter(pl.col("year").is_between(lo or 0, hi or LAST_YEAR))
    e, x = w["entry_i"] + k, w["exit_i"] + k
    ok = (e >= 0) & (x < d.height)
    w, e, x = w.filter(ok), e.filter(ok), x.filter(ok)
    c, dt = d["close"], d["date"]
    w = w.with_columns(ret=pl.Series(c.gather(x) / c.gather(e) - 1), span=pl.Series((dt.gather(x) - dt.gather(e)).dt.total_days()))
    return w


def with_edge(d, w):
    """Edge against the baseline of the decade each window sits in."""
    r7 = d.with_columns(r=pl.col("close").shift(-7) / pl.col("close") - 1,
                        s=(pl.col("date").shift(-7) - pl.col("date")).dt.total_days(),
                        decade=(pl.col("date").dt.year() // 10) * 10).drop_nulls()
    base = r7.group_by("decade").agg(per_day=pl.col("r").mean() / pl.col("s").mean())
    return (w.with_columns(decade=(pl.col("year") // 10) * 10).join(base, on="decade", how="left")
            .with_columns(edge=pl.col("ret") - COST_INDEX - pl.col("span") * pl.col("per_day")))


def print_decade_table(per):
    """One line per market, one column per decade. The cells are built in plain Python: building them as text inside
    polars 1.39.3 crashed in about one run in six."""
    cells = {(r["market"], r["decade"]): f"{r['edge']:+.1f}/{r['up']:.0f}%" for r in per.iter_rows(named=True)}
    columns = sorted({decade for _, decade in cells})
    print(f"  {'market':<14}" + "".join(f"{decade:>10}" for decade in columns))
    for market in SEEN.values():
        print(f"  {market:<14}" + "".join(f"{cells.get((market, decade), '-'):>10}" for decade in columns))


def decades():
    rows = []
    for code, name in SEEN.items():
        d = series(DATA / "seen" / f"{code}.csv")
        w = with_edge(d, shifted(d, 0))
        rows.append(w.with_columns(market=pl.lit(name), us=pl.lit(code in US)))
    w = pl.concat(rows, how="diagonal_relaxed")
    per = (w.group_by("market", "decade").agg(n=pl.len(), ret=pl.col("ret").mean() * 100, edge=pl.col("edge").mean() * 100,
                                              up=(pl.col("ret") > 0).mean() * 100)
           .filter((pl.col("n") >= MIN_PER_DECADE) | (pl.col("decade") == CURRENT_DECADE)))
    print("\nEDGE over a normal 7-day stretch (%, after 0.10% cost) / share of up years, by decade (>= 8 windows; "
          "the 2020 column is 2020-25 only, 6 windows):")
    print_decade_table(per)
    print("\nPooled per decade: mean edge over markets each year, then across years (t across years):")
    for us, label in ((True, "US"), (False, "ex-US")):
        sub = w.filter(pl.col("us") == us)
        out = []
        for dec in sorted(sub["decade"].unique().to_list()):
            y = yearly_edges(sub.filter(pl.col("decade") == dec).select(market="market", year="year", edge="edge"), 1)
            if y.height >= MIN_PER_DECADE or dec == CURRENT_DECADE:
                out.append(f"{dec}s {y['edge'].mean() * 100:+.2f} (t {t_stat(y['edge'].to_list()):+.1f}, "
                           f"{sub.filter(pl.col('decade') == dec)['market'].n_unique()} mkts)")
        print(f"  {label:<6} " + " | ".join(out))
    return w


def line1(drop_market=None, years=(FIRST_YEAR_INDICES, LAST_YEAR), drop_rows=()):
    parts = [index_windows(DATA / "judged" / f"MSCI_{code}.csv", name) for code, name in MSCI.items() if name != drop_market]
    w = pl.concat(parts, how="diagonal_relaxed").filter(pl.col("year").is_between(*years))
    for market, year in drop_rows:
        w = w.filter(~((pl.col("market") == market) & (pl.col("year") == year)))
    y = yearly_edges(w.select("market", "year", "edge"), 5)
    return y.height, y["edge"].mean(), t_stat(y["edge"].to_list())


def slide():
    """Line 1's pooled edge and t with the window moved k bars, k = -120..+120 (k = 0 is Hirsch's window)."""
    data = {name: series(DATA / "judged" / f"MSCI_{code}.csv") for code, name in MSCI.items()}
    res = []
    for k in range(-120, 121):
        parts = []
        for name, d in data.items():
            w = shifted(d, k, (FIRST_YEAR_INDICES, LAST_YEAR))
            if w.is_empty():
                continue
            span_d = d.filter(pl.col("date").is_between(w["entry"].min(), w["exit"].max()))
            r = span_d["close"].shift(-7) / span_d["close"] - 1
            s = (span_d["date"].shift(-7) - span_d["date"]).dt.total_days()
            per_day = r.drop_nulls().mean() / s.drop_nulls().mean()
            parts.append(w.with_columns(market=pl.lit(name), edge=pl.col("ret") - COST_INDEX - pl.col("span") * per_day))
        y = yearly_edges(pl.concat(parts, how="diagonal_relaxed").select("market", "year", "edge"), 5)
        res.append((k, y["edge"].mean(), t_stat(y["edge"].to_list())))
    return pl.DataFrame(res, schema=["k", "edge", "t"], orient="row")


def attacks():
    print("\nAttacks on Line 1 (Tradeable needs edge >= +0.50% and t >= 2.58):")
    n, e, t = line1()
    print(f"  as judged                     {n} yrs  edge {e:+.2%}  t {t:+.2f}")
    for _, name in MSCI.items():
        n, e, t = line1(drop_market=name)
        print(f"  without {name:<13}         {n} yrs  edge {e:+.2%}  t {t:+.2f}")
    for yrs in ((1997, 2010), (2011, 2025)):
        n, e, t = line1(years=yrs)
        print(f"  years {yrs[0]}-{yrs[1]}               {n} yrs  edge {e:+.2%}  t {t:+.2f}")
    n, e, t = line1(drop_rows=(("Turkey", 1999),))
    print(f"  Turkey's 1999 window removed  {n} yrs  edge {e:+.2%}  t {t:+.2f}")
    r = slide()
    res = r.rows()
    zero = r.filter(pl.col("k") == 0).row(0, named=True)
    others = r.filter(pl.col("k").abs() >= 7)
    print(f"  window slid k bars (k = -120..+120, the {others.height} windows not overlapping the turn):")
    print(f"    turn of year t {zero['t']:+.2f}; windows elsewhere with t >= that: {(others['t'] >= zero['t']).sum()}; "
          f"with t >= 2: {(others['t'] >= 2).sum()}; with t >= 2.58: {(others['t'] >= 2.58).sum()}; largest elsewhere t {others['t'].max():+.2f} at k "
          f"{others.sort('t')['k'][-1]}")
    print(f"    with t <= -2: {(others['t'] <= -2).sum()}; with t <= -2.58: {(others['t'] <= -2.58).sum()}; "
          f"lowest elsewhere t {others['t'].min():+.2f}; average edge elsewhere {others['edge'].mean():+.2%}")
    print("    t by k near the turn: " + " ".join(f"{k:+d}:{t:+.1f}" for k, _, t in res if -10 <= k <= 10))


def edged(d, w, years=(FIRST_YEAR_INDICES, LAST_YEAR)):
    """Windows in `years` with the edge over that series' mean 7-bar return per calendar day over the same span."""
    if w.is_empty():
        return w
    w = w.filter(pl.col("year").is_between(*years))
    if w.is_empty():
        return w
    base = per_calendar_day(d.filter(pl.col("date").is_between(w["entry"].min(), w["exit"].max())))
    return w.with_columns(edge=pl.col("ret") - COST_INDEX - pl.col("span") * base)


def taxes():
    tax = pl.read_csv(HERE_TAX)
    rows, turns = [], []
    for r in tax.iter_rows(named=True):
        folder = "judged" if r["index"].startswith("MSCI_") else "seen"
        d = series(DATA / folder / f"{r['index']}.csv")
        w = edged(d, hirsch_windows(d))
        rows.append(w.with_columns(market=pl.lit(r["country"]), group=pl.lit(r["group"])))
        if r["group"] == "c":
            m, dd = (int(x) for x in r["tax_year_end"].split("-"))
            tw = edged(d, turn_windows(d, m, dd))
            turns.append((r["country"], r["tax_year_end"], w.height, w["edge"].mean(), tw.height, tw["edge"].mean(),
                          t_stat(tw["edge"].to_list())))
    w = pl.concat(rows, how="diagonal_relaxed")
    print()
    print("Tax groups, Hirsch's December window, 1997-2025, one index per country (pooled per year, t across years):")
    names = {"a": "(a) tax year ends 31 Dec, gains taxed", "b": "(b) no tax on listed-share gains",
             "c": "(c) tax year ends in another month"}
    for g in "abc":
        for yrs in ((1997, 2025), (2010, 2025)):
            sub = w.filter((pl.col("group") == g) & pl.col("year").is_between(*yrs))
            y = yearly_edges(sub.select("market", "year", "edge"), 3)
            print(f"  {names[g]:<42} {yrs[0]}-{yrs[1]}: {sub['market'].n_unique():>2} countries, {y.height} yrs, "
                  f"edge {y['edge'].mean():+.2%}, t {t_stat(y['edge'].to_list()):+.2f}")
    per = (w.group_by("group", "market").agg(n=pl.len(), edge=pl.col("edge").mean() * 100,
                                              e10=pl.col("edge").filter(pl.col("year") >= 2010).mean() * 100)
           .sort("group", "edge", descending=[False, True]))
    print("  per country, December edge (%): all years / since 2010")
    for r in per.iter_rows(named=True):
        print(f"    {r['group']}  {r['market']:<21} {r['n']:>3} yrs  {r['edge']:+.2f} / {r['e10']:+.2f}")
    print()
    print("  (c) the same window at the country's own tax-year end vs at 31 Dec (1997-2025):")
    for c, end, n1, e1, n2, e2, t2 in turns:
        print(f"    {c:<15} tax year ends {end}: own turn {n2} yrs edge {e2:+.2%} (t {t2:+.2f}); 31 Dec {n1} yrs edge {e1:+.2%}")
    de = w.filter(pl.col("market") == "Germany")
    for lo, hi in ((1997, 2008), (2009, 2025)):
        s = de.filter(pl.col("year").is_between(lo, hi))
        print(f"  Germany {lo}-{hi} (before/after shares lost the 1-year tax exemption): {s.height} yrs, "
              f"edge {s['edge'].mean():+.2%}")


if __name__ == "__main__":
    which = sys.argv[1:] or ["decades", "attacks", "taxes"]
    if "taxes" in which:
        taxes()
    if "decades" in which:
        decades()
    if "attacks" in which:
        attacks()


def month_turns():
    """Is it Santa, or the turn of every month? The same window at each month end, 34 countries, 1997-2025."""
    tax = pl.read_csv(HERE_TAX)
    data = {}
    for r in tax.iter_rows(named=True):
        folder = "judged" if r["index"].startswith("MSCI_") else "seen"
        data[r["country"]] = series(DATA / folder / f"{r['index']}.csv")
    ends = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}
    print("\nThe same window at every month end (6th-last trading day of the month -> 2nd of the next),"
          " 34 countries, 1997-2025, pooled per year:")
    for m, dd in ends.items():
        parts = [edged(d, turn_windows(d, m, dd)).with_columns(market=pl.lit(c)) for c, d in data.items()]
        w = pl.concat([p for p in parts if not p.is_empty()], how="diagonal_relaxed")
        y = yearly_edges(w.select("market", "year", "edge"), 5)
        print(f"  month end {m:>2}: edge {y['edge'].mean():+.2%}  t {t_stat(y['edge'].to_list()):+.2f}  "
              f"({y.height} yrs)")


if __name__ == "__main__" and "month_turns" in sys.argv[1:]:
    month_turns()


LINKED_YEARS = (1, 2, 3, 4, 5)                    # lags, in years
BLOCKS = (2, 3, 4)
MARGINS = (5, 7, 10)                             # fewest years on either side of a break


def inference():
    """Line 1 without the bell-curve assumption: bootstrap interval, wild bootstrap, sign test, dependence between
    years, and the markets present in every year (the set changes: the UAE and Pakistan join late)."""
    from inference import (block_bootstrap_ci, bootstrap_ci, break_p, lag1_autocorrelation, newey_west_t, sharpest_break,
                           sign_test_p, trend_p, wild_bootstrap_beats, RUNS)
    w = pl.concat([index_windows(DATA / "judged" / f"MSCI_{code}.csv", name) for code, name in MSCI.items()],
                  how="diagonal_relaxed").filter(pl.col("year").is_between(FIRST_YEAR_INDICES, LAST_YEAR))
    y = yearly_edges(w.select("market", "year", "edge"), 5)
    e = y["edge"].to_list()
    lo, hi = bootstrap_ci(e)
    up = sum(v > 0 for v in e)
    print(f"\nLine 1 inference ({len(e)} years, mean {sum(e) / len(e):+.2%}, t {t_stat(e):+.2f}):")
    print(f"  bootstrap 95% interval for the mean: {lo:+.2%} to {hi:+.2%}")
    print(f"  wild bootstrap: {wild_bootstrap_beats(e)} of {RUNS} no-effect runs reach t {t_stat(e):.2f}")
    print(f"  sign test: {up} of {len(e)} years up, chance under a coin toss {sign_test_p(up, len(e)):.4f}")
    print(f"  lag-1 autocorrelation of the yearly edges {lag1_autocorrelation(e):+.2f}")
    print("  if nearby years are linked (Newey-West): " + ", ".join(
        f"t {newey_west_t(e, lags):.2f} at {lags} lag{'s' if lags > 1 else ''}" for lags in LINKED_YEARS))
    for block in BLOCKS:
        lo, hi = block_bootstrap_ci(e, block)
        print(f"  bootstrap in blocks of {block} years: {lo:+.2%} to {hi:+.2%}")
    print(f"  a fade: shuffled years trend as strongly in {trend_p(e):.1%} of {RUNS} runs")
    for margin in MARGINS:
        print(f"  a break, at least {margin} years a side: sharpest t {sharpest_break(e, margin):.2f}, "
              f"as sharp in {break_p(e, margin):.1%} of {RUNS} runs")
    print(f"  markets a year: {y['markets'].min()} to {y['markets'].max()}")
    years = set(y["year"].to_list())
    full = [m for m, ys in w.group_by("market").agg(pl.col("year").unique()).iter_rows() if years <= set(ys)]
    yb = yearly_edges(w.filter(pl.col("market").is_in(full)).select("market", "year", "edge"), 5)
    eb = yb["edge"].to_list()
    print(f"  the {len(full)} markets present in all {len(e)} years: {sum(eb) / len(eb):+.2%}, t {t_stat(eb):+.2f}, "
          f"up in {sum(v > 0 for v in eb)} of {len(eb)}")


if __name__ == "__main__" and "inference" in sys.argv[1:]:
    inference()
