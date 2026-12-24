"""I-063 Santa Claus rally: the four judged lines of PLAN.md (timestamped before this run).

    python run.py          # prints the verdicts, writes nothing
    python run.py --live   # also writes numbers.json and every window to data/rt/santa_out/

Reads only the dated copy data/rt/santa_2026-12-08/ (judged MSCI indices; Barchart futures contracts).
"""
import json
import math
import os
import sys
from bisect import bisect_left
from datetime import timedelta
from pathlib import Path

import polars as pl

from rules import CLEAR_DAYS, WINDOW_BARS, delivery_month, drop_closed_days, hirsch_windows, per_calendar_day, yearly_edges

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import prices  # noqa: E402  (shared helper, not copied)

DATA = HERE.parents[1] / "data" / "rt" / "santa_2026-12-08"
OUT = HERE.parents[1] / "data" / "rt" / "santa_out"
FIRST_YEAR_INDICES = 1997                        # Line 1: 1997 -> 2025
LAST_YEAR = 2025                                 # the window that closes in January 2026
GAP_DAYS = 14
COST_INDEX, COST_FUTURES = 0.001, 0.0005        # round trip
T_ONE_SIDED, T_TWO_SIDED = 2.58, 2.81            # tools/bar.py 10 and 20

MSCI = {"105765": "Morocco", "105767": "Indonesia", "105768": "Malaysia", "105769": "Thailand", "133717": "UAE",
        "860800": "Philippines", "914400": "Sri Lanka", "920800": "Denmark", "934800": "Hungary", "957800": "Norway",
        "958600": "Pakistan", "971000": "South Africa", "979200": "Turkey"}
FUTURES = {
    "bonds": (("ZT", "ZF", "ZN", "ZB", "GG"), 0.002),
    "commodities": (("CL", "NG", "RB", "HO", "GC", "SI", "HG", "ZC", "ZS", "ZW", "LE", "HE", "KC", "SB", "CT"), 0.005),
    "currencies": (("E6", "J6", "B6", "A6", "D6", "S6"), 0.002),
}


def load_csv(path):
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    return pl.read_csv(prices.need(path), try_parse_dates=True, infer_schema_length=10000)


# ---------- equities: MSCI indices ----------

def index_series(path):
    """The judged series as used: closed days removed, from its clean start."""
    d = drop_closed_days(load_csv(path).select("date", "close").drop_nulls().sort("date"))
    return d.filter(pl.col("date") >= prices.clean_start(d, max_gap_days=GAP_DAYS))


def write_rt_series():
    """RealTest reads the same cleaned series (closes only, open = high = low = close: the earlier rows have nothing else)."""
    (OUT / "rt").mkdir(parents=True, exist_ok=True)
    for code, name in MSCI.items():
        d = index_series(DATA / "judged" / f"MSCI_{code}.csv")
        d.select(Date=pl.col("date").dt.strftime("%Y-%m-%d"), Open="close", High="close", Low="close", Close="close",
                 Volume=pl.lit(0)).write_csv(OUT / "rt" / f"{name.replace(' ', '_')}.csv")


def index_windows(path, market):
    d = index_series(path)
    w = hirsch_windows(d)
    if w.is_empty():
        return w
    w = w.filter(pl.col("year").is_between(FIRST_YEAR_INDICES, LAST_YEAR))
    span_data = d.filter(pl.col("date").is_between(w["entry"].min(), w["exit"].max()))
    base = per_calendar_day(span_data)
    return w.with_columns(market=pl.lit(market), base=pl.col("span") * base,
                          edge=pl.col("ret") - COST_INDEX - pl.col("span") * base)


# ---------- futures: one window inside one contract ----------

class Root:
    """A futures root's contracts by delivery month, with the trading calendar they make together."""

    def __init__(self, folder):
        self.closes = {}
        prices.need(folder)
        for f in sorted(folder.glob("*.csv")):
            month = delivery_month(f.name)
            if month is None:
                continue
            d = load_csv(f).select("date", "close").drop_nulls()
            if d.height:
                self.closes[month] = dict(zip(d["date"].to_list(), d["close"].to_list()))
        self.months = sorted(self.closes)
        self.calendar = sorted(set().union(*[set(c) for c in self.closes.values()]))

    def contract(self, exit_date):
        i = bisect_left(self.months, exit_date + timedelta(days=CLEAR_DAYS))
        return self.months[i] if i < len(self.months) else None

    def ret(self, entry, exit_):
        month = self.contract(exit_)
        c = self.closes.get(month, {})
        if entry in c and exit_ in c and c[entry] > 0:
            return c[exit_] / c[entry] - 1, month
        return None, month


def futures_windows(folder, market, root=None, first_year=None, last_year=LAST_YEAR):
    """Hirsch windows in one root's contracts, with the baseline over the same years. A caller may pass its own
    Root (I-064 keeps main-cycle months only)."""
    root = root or Root(folder)
    cal = pl.DataFrame({"date": root.calendar, "close": [float(i + 1) for i in range(len(root.calendar))]})
    w = hirsch_windows(cal).filter((pl.col("year") <= last_year) & (pl.col("year") >= (first_year or 0)))
    rets, months = zip(*[root.ret(e, x) for e, x in zip(w["entry"], w["exit"])])
    w = w.with_columns(ret=pl.Series(rets, dtype=pl.Float64), contract=pl.Series(months))
    skipped = w.filter(pl.col("ret").is_null()).height
    w = w.drop_nulls("ret")
    # Baseline: every 7-bar window between the first entry and the last exit, under the same contract rule
    lo, hi = bisect_left(root.calendar, w["entry"].min()), bisect_left(root.calendar, w["exit"].max())
    base_r, base_s = [], []
    for i in range(lo, hi - WINDOW_BARS + 1):
        e, x = root.calendar[i], root.calendar[i + WINDOW_BARS]
        r, _ = root.ret(e, x)
        if r is not None:
            base_r.append(r)
            base_s.append((x - e).days)
    per_day = (sum(base_r) / len(base_r)) / (sum(base_s) / len(base_s))
    w = w.with_columns(market=pl.lit(market), base=pl.col("span") * per_day,
                       edge=pl.col("ret") - COST_FUTURES - pl.col("span") * per_day)
    return w, skipped, len(base_r)


# ---------- pooling and verdicts ----------

def t_stat(x):
    n = len(x)
    mean = sum(x) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in x) / (n - 1))
    return mean / (sd / math.sqrt(n))


def verdict_equities(yearly, min_years=20):
    if yearly.height < min_years:
        return "Too few trades"
    edge, t = yearly["edge"].mean(), t_stat(yearly["edge"].to_list())
    if edge >= 0.005 and t >= T_ONE_SIDED:
        return "Tradeable"
    return "Marginal" if edge > 0 else "Avoid"


def verdict_two_sided(yearly, threshold, min_years=20):
    if yearly.height < min_years:
        return "Too few trades"
    edge, t = yearly["edge"].mean(), t_stat(yearly["edge"].to_list())
    if abs(edge) >= threshold and abs(t) >= T_TWO_SIDED:
        return f"Tradeable ({'long' if edge > 0 else 'short'})"
    return "Marginal" if abs(t) >= 2.0 else "Avoid"


def summarise(name, windows, min_markets, verdict):
    yearly = yearly_edges(windows.select("market", "year", "edge"), min_markets=min_markets)
    per_market = (windows.group_by("market").agg(years=pl.len(), first=pl.col("year").min(),
                                                 mean_ret=pl.col("ret").mean(), mean_edge=pl.col("edge").mean(),
                                                 win=(pl.col("ret") > 0).mean())
                  .sort("market"))
    out = {"line": name, "years": yearly.height, "first_year": yearly["year"].min(), "last_year": yearly["year"].max(),
           "mean_yearly_edge": yearly["edge"].mean(), "t": t_stat(yearly["edge"].to_list()),
           "years_edge_positive": float((yearly["edge"] > 0).mean()), "verdict": verdict(yearly),
           "per_market": per_market.to_dicts()}
    print(f"\n{name}: {out['verdict']}  |  {out['years']} years {out['first_year']}-{out['last_year']}, "
          f"mean yearly edge {out['mean_yearly_edge']:+.2%}, t {out['t']:+.2f}, "
          f"edge > 0 in {out['years_edge_positive']:.0%} of years")
    for r in per_market.iter_rows(named=True):
        print(f"   {r['market']:<13} {r['years']:>3} windows from {r['first']}  mean return {r['mean_ret']:+.2%}  "
              f"edge {r['mean_edge']:+.2%}  up {r['win']:.0%}")
    return out


def main(live=False):
    results = {}
    eq = pl.concat([index_windows(DATA / "judged" / f"MSCI_{code}.csv", name) for code, name in MSCI.items()],
                   how="diagonal_relaxed")
    results["equities"] = summarise("Line 1  equities, 13 unseen MSCI countries", eq, 5, verdict_equities)
    all_windows = [eq.with_columns(line=pl.lit("equities"))]
    for line, (roots, threshold) in FUTURES.items():
        parts, skipped, base_n = [], {}, {}
        for r in roots:
            w, skipped[r], base_n[r] = futures_windows(DATA / "futures" / r, r)
            parts.append(w)
        fw = pl.concat(parts, how="diagonal_relaxed")
        results[line] = summarise(f"Line {2 + list(FUTURES).index(line)}  {line} futures", fw, 3,
                                  lambda y, th=threshold: verdict_two_sided(y, th))
        results[line].update(windows_skipped=skipped, baseline_windows=base_n)
        print(f"   windows skipped (not inside one contract): {sum(skipped.values())}")
        all_windows.append(fw.with_columns(line=pl.lit(line)))
    if live:
        OUT.mkdir(parents=True, exist_ok=True)
        pl.concat(all_windows, how="diagonal_relaxed").drop("entry_i", "exit_i").write_csv(OUT / "windows.csv")
        write_rt_series()
        (HERE / "numbers.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
        print(f"\nwrote {OUT / 'windows.csv'} and numbers.json")
    return results


if __name__ == "__main__":
    main(live="--live" in sys.argv)
