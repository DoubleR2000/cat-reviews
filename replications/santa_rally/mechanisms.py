"""I-063 reported, not judged: liquid ETFs, the dollar index, bonds vs equities, the volatility short and
December-so-far. Prints only.

    python mechanisms.py [etfs] [dx] [bonds] [vol] [december]

- ETFs (total return, 0.05% round trip): Hirsch's window and danw's Dec 24 -> Jan 5 (close to close), edge over a
  normal 7-day stretch of the same span, t across years; and the worst fill (entry bar's high, exit bar's low).
- DX: the dollar-index future under Line 4's contract rule.
- Bonds vs equities: the same years' pooled bond edge against the S&P 500's and Line 1's.
- Volatility: short VIXY (2011-17) then VXX (2018-25), with no borrow fee and with 5% a year; VIX and VSTOXX log
  change over the window against a normal stretch of the same span.
- December so far: does the return from the last November close to the entry close predict the window's edge?
  Each year's cross-country slope, then mean and t across years (one observation a year).
"""
import math
import sys

import polars as pl

from rules import dated_windows, hirsch_windows, per_calendar_day
from run import DATA, LAST_YEAR, MSCI, futures_windows, index_series, load_csv, prices, t_stat
from reports import SEEN, series

COST_ETF = 0.0005
BORROW = 0.05


def etf_frame(ticker):
    """Total-return daily bars for an ETF in the dated copy (dividends added back)."""
    isin = load_csv(DATA / "etf" / "etfs.csv").filter(pl.col("ticker") == ticker)["isin"][0]
    d = load_csv(DATA / "etf" / f"{ticker}_{isin}.csv").select("date", "open", "high", "low", "close", "RealClose")
    divs = load_csv(DATA / "etf" / "dividends" / f"{isin}.csv").filter(pl.col("type") == "div")
    divs = divs.select(date=pl.col("ex_date").cast(pl.Date), div=pl.col("value").cast(pl.Float64))
    return prices.total_return(d.drop_nulls("close").sort("date"), divs)


def edge_of(d, w, cost, sign=1.0):
    """Edge per window: sign x return, less cost, less the same-sign normal return of the same calendar span."""
    if w.is_empty():
        return w
    base = per_calendar_day(d.filter(pl.col("date").is_between(w["entry"].min(), w["exit"].max())).select("date", "close"))
    return w.with_columns(edge=sign * pl.col("ret") - cost - sign * pl.col("span") * base)


def line(label, w, extra=""):
    e = w["edge"].to_list()
    t = t_stat(e) if len(e) > 2 else float("nan")
    print(f"  {label:<26} {w.height:>3} yrs {w['year'].min()}-{w['year'].max()}  mean {w['ret'].mean():+.2%}  "
          f"edge {sum(e) / len(e):+.2%}  t {t:+.2f}  up {(w['ret'] > 0).mean():.0%}{extra}")


def etfs():
    print("\nLiquid ETFs, total return, 0.05% round trip (Hirsch | danw Dec 24 -> Jan 5, close to close):")
    for ticker in ("SPY", "QQQ", "IWM", "DIA", "TLT", "IEF", "LQD", "HYG", "GLD", "SLV", "USO", "DBC", "UUP", "FXE"):
        d = etf_frame(ticker)
        h = edge_of(d, hirsch_windows(d.select("date", "close")).filter(pl.col("year") <= LAST_YEAR), COST_ETF)
        hi, lo = d["high"], d["low"]
        worst = h.with_columns(wret=pl.Series(lo.gather(h["exit_i"]) / hi.gather(h["entry_i"]) - 1))
        line(f"{ticker} Hirsch", h, f"  worst fill mean {worst['wret'].mean() - COST_ETF:+.2%}")
        line(f"{ticker} Hirsch since 2010", h.filter(pl.col("year") >= 2010))
        dw = edge_of(d, dated_windows(d.select("date", "close")).filter(pl.col("year") <= LAST_YEAR), COST_ETF)
        line(f"{ticker} Dec 24 -> Jan 5", dw)


def dx():
    w, skipped, _ = futures_windows(DATA / "futures" / "DX", "DX")
    print("\nDollar index future (DX), long the dollar, 0.05% round trip, Line 4's contract rule:")
    line("DX", w, f"  (skipped {skipped})")
    cur = pl.read_csv(prices.need(DATA.parent / "santa_out" / "windows.csv")).filter(pl.col("line") == "currencies")
    y = cur.group_by("year").agg(pl.col("edge").mean()).join(w.select("year", dx=pl.col("edge")), on="year")
    print(f"  correlation of DX's yearly edge with Line 4's six currencies: {y.select(pl.corr('edge', 'dx')).item():+.2f} "
          f"({y.height} yrs; a dollar index should be close to -1)")


def bonds():
    win = pl.read_csv(prices.need(DATA.parent / "santa_out" / "windows.csv"))
    yearly = lambda ln: win.filter(pl.col("line") == ln).group_by("year").agg(pl.col("edge").mean())
    b = yearly("bonds").rename({"edge": "bond"})
    sp = series(DATA / "seen" / "SP500.csv")
    spw = edge_of(sp, hirsch_windows(sp), 0.001).select("year", sp="edge")
    eq = yearly("equities").rename({"edge": "exus"})
    j = b.join(spw, on="year").join(eq, on="year", how="left")
    print("\nBonds against equities over the same windows (pooled bond edge vs S&P 500 / Line 1 edge):")
    print(f"  corr(bond, S&P 500) {j.select(pl.corr('bond', 'sp')).item():+.2f} over {j.height} yrs; "
          f"corr(bond, Line 1) {j.drop_nulls().select(pl.corr('bond', 'exus')).item():+.2f} over {j.drop_nulls().height} yrs")
    for up, label in ((True, "S&P window up"), (False, "S&P window down")):
        s = j.filter((pl.col("sp") > 0) == up)
        print(f"  bond edge when {label:<16} {s['bond'].mean():+.2%} ({s.height} yrs)")
    print("  (risk appetite predicts a negative correlation: bonds fall when equities rally; supply predicts bonds up)")


def vol():
    print("\nVolatility over the window:")
    for borrow in (0.0, BORROW):
        parts = []
        for ticker, lo, hi in (("VIXY", 2011, 2017), ("VXX", 2018, LAST_YEAR)):
            d = etf_frame(ticker)
            w = hirsch_windows(d.select("date", "close")).filter(pl.col("year").is_between(lo, hi))
            w = edge_of(d, w, COST_ETF, sign=-1.0).with_columns(edge=pl.col("edge") - borrow * pl.col("span") / 365)
            parts.append(w.with_columns(ret=-pl.col("ret") - borrow * pl.col("span") / 365))
        line(f"short VIXY/VXX, borrow {borrow:.0%}", pl.concat(parts, how="diagonal_relaxed"))
    for name in ("VIX", "STOXX_V2TX"):
        d = load_csv(DATA / "vol" / f"{name}.csv").select("date", "close").drop_nulls().sort("date")
        d = d.filter(pl.col("close") > 0)
        w = hirsch_windows(d).filter(pl.col("year") <= LAST_YEAR)
        lr = d.with_columns(r=(pl.col("close").shift(-7) / pl.col("close")).log(), s=(pl.col("date").shift(-7) - pl.col("date")).dt.total_days()).drop_nulls()
        per_day = lr["r"].mean() / lr["s"].mean()
        w = w.with_columns(ret=(1 + pl.col("ret")).log(), edge=(1 + pl.col("ret")).log() - pl.col("span") * per_day)
        line(f"{name} log change", w)


def december():
    print("\nDecember so far (last November close -> entry close) vs the window's edge; slope per year across"
          " markets, then mean and t across years:")
    groups = {"13 judged MSCI": {n: index_series(DATA / "judged" / f"MSCI_{c}.csv") for c, n in MSCI.items()},
              "29 seen indices": {n: series(DATA / "seen" / f"{c}.csv") for c, n in SEEN.items()}}
    for label, data in groups.items():
        rows = []
        for name, d in data.items():
            w = edge_of(d, hirsch_windows(d), 0.001)
            if w.is_empty():
                continue
            nov = d.filter(pl.col("date").dt.month() == 11).group_by(year=pl.col("date").dt.year()).agg(nov=pl.col("close").last())
            entry_close = d["close"].gather(w["entry_i"])
            w = w.with_columns(entry_close=pl.Series(entry_close)).join(nov, on="year")
            rows.append(w.select("year", "edge", x=pl.col("entry_close") / pl.col("nov") - 1, market=pl.lit(name)))
        a = pl.concat(rows).filter(pl.col("year") <= LAST_YEAR)
        slopes = []
        for y, g in a.group_by("year"):
            if g.height >= 5 and g["x"].std() > 0:
                slopes.append(g.select(pl.cov("x", "edge") / pl.col("x").var()).item())
        pooled = a.select(pl.cov("x", "edge") / pl.col("x").var()).item()
        n = len(slopes)
        mean = sum(slopes) / n
        print(f"  {label:<16} {n} yrs: mean yearly slope {mean:+.3f} (t {t_stat(slopes):+.2f}); pooled slope {pooled:+.3f}; "
              f"a negative slope = a weak December so far is followed by a stronger window")
        for lo, hi, lab in ((-1, -0.02, "Dec so far < -2%"), (-0.02, 0.02, "-2% .. +2%"), (0.02, 1, "> +2%")):
            s = a.filter(pl.col("x").is_between(lo, hi, closed="left"))
            print(f"    {lab:<18} {s.height:>4} market-years, mean edge {s['edge'].mean():+.2%}")


if __name__ == "__main__":
    which = sys.argv[1:] or ["etfs", "dx", "bonds", "vol", "december"]
    for name in which:
        globals()[name]()
