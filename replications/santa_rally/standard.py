"""I-063 Line 1, the review standard's steps 6-10 (REVIEW_STANDARD.md). Prints only.

    python standard.py

6. Fills: Hirsch's close-to-close; one bar later in and out; break-even extra cost a side; the worst prices (entry
   bar's high, exit bar's low) on the windows whose two bars carry a high and a low, all of them from 2012 on.
7. Against buy and hold: the 13 countries, 1/13 of capital each, held only in the window, vs the same 13 held all the
   time (and scaled to the window's time invested). Local-currency price indices, no dividends, no FX.
8. Trade statistics on the 340 net trades.
9. Signal or exit: see reports.py attacks (the same window slid to 228 other places in the year).
10. Truncation: windows before a cut date are unchanged when every later bar is removed.
"""
import sys
from pathlib import Path

import polars as pl

from rules import hirsch_windows, yearly_edges
from run import COST_INDEX, DATA, FIRST_YEAR_INDICES, LAST_YEAR, MSCI, T_ONE_SIDED, index_series, index_windows, load_csv

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import perf  # noqa: E402

CUTS = ("2005-06-30", "2015-06-30", "2020-06-30")
SHOWN = ("cagr", "vol", "sharpe", "sortino", "max_dd", "calmar", "ulcer", "longest_dd_days", "best_year", "worst_year",
         "invested")


def windows_and_series():
    out = {}
    for code, name in MSCI.items():
        d = index_series(DATA / "judged" / f"MSCI_{code}.csv")
        w = hirsch_windows(d).filter(pl.col("year").is_between(FIRST_YEAR_INDICES, LAST_YEAR))
        out[name] = (d, w)
    return out


def fills(data):
    print("\n6. Fills (Line 1, pooled per year):")
    for k, label in ((0, "close of the 6th-last -> close of the 2nd January day"), (1, "one bar later, in and out")):
        rows = []
        for name, (d, w) in data.items():
            c = d["close"]
            e, x = w["entry_i"] + k, w["exit_i"] + k
            ok = x < d.height
            rows.append(pl.DataFrame({"market": name, "year": w["year"].filter(ok),
                                      "ret": c.gather(x.filter(ok)) / c.gather(e.filter(ok)) - 1 - COST_INDEX}))
        y = pl.concat(rows).group_by("year").agg(pl.col("ret").mean())
        print(f"  {label:<55} mean net trade {y['ret'].mean():+.2%}")
    windows = index_windows_all()
    print(f"  break-even extra cost a side (mean trade edge / 2): {windows['edge'].mean() / 2:.2%}")
    yearly = yearly_edges(windows.select("market", "year", "edge"))["edge"]
    to_the_bar = yearly.mean() - T_ONE_SIDED * yearly.std() / len(yearly) ** 0.5
    print(f"  extra cost a side at which t falls to {T_ONE_SIDED}: {to_the_bar / 2:.2%}")
    worst_fills()


def at_worst_prices(windows, bars):
    """Net trades at the close and at the worst prices, for the windows whose entry and exit bars have a range."""
    ranged = bars.drop_nulls(["high", "low"])
    held = (windows.join(ranged.select("market", entry="date", dearest="high"), on=["market", "entry"])
            .join(ranged.select("market", exit="date", cheapest="low"), on=["market", "exit"]))
    return held.select("market", "year", close=pl.col("ret") - COST_INDEX,
                       worst=pl.col("cheapest") / pl.col("dearest") - 1 - COST_INDEX)


def worst_fills():
    bars = pl.concat([load_csv(DATA / "judged" / f"MSCI_{c}.csv")
                      .select("date", pl.col("high", "low").cast(pl.Float64), market=pl.lit(n)) for c, n in MSCI.items()])
    windows = index_windows_all()
    t = at_worst_prices(windows, bars)
    print(f"  worst prices, {t.height} windows with a high and a low ({t['year'].min()}-{t['year'].max()}): "
          f"{t['worst'].mean():+.2%} a trade against {t['close'].mean():+.2%} at the closes; "
          f"{windows.height - t.height} windows have closes only, {windows.filter(pl.col('year') >= t['year'].min()).height - t.height} "
          "of them in those years")


def index_windows_all():
    return pl.concat([index_windows(DATA / "judged" / f"MSCI_{c}.csv", n) for c, n in MSCI.items()], how="diagonal_relaxed")


def portfolio(data):
    strat, hold = [], []
    unit = 1 / len(data)
    for name, (d, w) in data.items():
        d = d.filter(pl.col("date") >= pl.date(FIRST_YEAR_INDICES, 1, 1))
        trades = w.select("entry", "exit", added=pl.lit(None, dtype=pl.Date))
        strat.append(perf.strategy_returns(d, trades, COST_INDEX / 2, unit=unit))
        hold.append(perf.buy_and_hold_returns(d).with_columns(ret=pl.col("ret") * unit, invested=pl.col("invested") * unit))
    agg = lambda parts: (pl.concat(parts).group_by("date").agg(pl.col("ret").sum(), pl.col("invested").sum()).sort("date")
                         .filter(pl.col("date") <= pl.date(LAST_YEAR + 1, 1, 31)))
    s, h = agg(strat), agg(hold)
    scaled = h.with_columns(ret=pl.col("ret") * s["invested"].mean() / pl.col("invested").mean(),
                            invested=pl.col("invested") * s["invested"].mean() / pl.col("invested").mean())
    print(f"\n7. Against buy and hold, 13 countries x 1/13, {s['date'][0]} -> {s['date'][-1]} (local currency, price only):")
    print("  " + " ".join(f"{k:>9}" for k in ("", *SHOWN)))
    years = (s["date"][-1] - s["date"][0]).days / 365.25
    for label, r in (("Santa", s), ("hold", h), ("hold sc.", scaled)):
        st = perf.stats(r)
        print("  " + f"{label:>9}" + " ".join(f"{st[k]:>9.4f}" if not isinstance(st[k], int) else f"{st[k]:>9}" for k in SHOWN))
    for label, r in (("Santa", s), ("hold", h)):
        sr = perf.stats(r)["sharpe"]       # Lo (2002), independent years: standard error = sqrt((1 + SR^2 / 2) / years)
        print(f"  Sharpe {label}: {sr:.2f}, standard error over {years:.0f} years about {((1 + sr * sr / 2) / years) ** 0.5:.1f}")


def trades_stats():
    w = index_windows_all()
    net = (w.sort("entry")["ret"] - COST_INDEX).to_list()
    st = perf.trade_stats(net)
    wins = sum(1 for x in net if x > 0)
    print(f"\n8. Trades: {len(net)}, winners {wins} ({wins / len(net):.0%}), average {sum(net) / len(net):+.2%}, "
          + ", ".join(f"{k} {v:+.4f}" if isinstance(v, float) else f"{k} {v}" for k, v in st.items()))


def truncation():
    print("\n10. Truncation: windows before the cut, recomputed with every later bar removed:")
    bad = 0
    total = 0
    for cut in CUTS:
        for code, name in MSCI.items():
            d = index_series(DATA / "judged" / f"MSCI_{code}.csv")
            full = hirsch_windows(d)
            cut_d = d.filter(pl.col("date") <= pl.lit(cut).str.to_date())
            if cut_d.height < 300:
                continue
            short = hirsch_windows(cut_d)
            a = full.filter(pl.col("exit") <= pl.lit(cut).str.to_date()).select("year", "entry", "exit", "ret")
            b = short.filter(pl.col("exit") <= pl.lit(cut).str.to_date()).select("year", "entry", "exit", "ret")
            total += a.height
            if a.rows() != b.rows():
                bad += 1
                print(f"  DIFFERS: {name} cut {cut}")
    print(f"  {total} windows checked at cuts {', '.join(CUTS)}: {'all unchanged' if bad == 0 else f'{bad} markets differ'}")
    return bad == 0


if __name__ == "__main__":
    data = windows_and_series()
    fills(data)
    portfolio(data)
    trades_stats()
    print("\n9. Signal or exit: reports.py attacks (no other place in the year reaches the turn's t).")
    sys.exit(0 if truncation() else 1)
