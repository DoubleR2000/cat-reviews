"""I-041 RSI(4) PowerZones on 55 ETFs, on total-return prices, each beside buy-and-hold; SPY judged on PLAN.md.

    C:\\Python311\\python.exe run.py          # prints the results, writes nothing
    C:\\Python311\\python.exe run.py --live   # also writes numbers.json, trades, daily returns and RealTest's CSVs

Markets: markets.csv (Connors' 47 US ETFs from The Alpha Formula, tables 5.1 and 8.1, and eight European/UK
listings). Reads only the dated copies in data/rt/rsi_2026-12-05/ (copied 2026-12-05): prices as traded, dividends in
dividends/<ISIN>.csv. Each series starts where its history is clean (prices.clean_start). Dividends are added back here (prices.total_return); the stored files are never changed.
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import perf  # noqa: E402
import prices  # noqa: E402
from rules import concentration, forward_table, judge, next_open, trades, worst_fills

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "rt" / "rsi_2026-12-05"
OUT = HERE.parents[1] / "data" / "rt" / "rsi_out"
MARKETS = pl.read_csv(HERE / "markets.csv")
COST = {"USD": 0.0005, "EUR": 0.0010, "GBX": 0.0010}   # a side: wider spreads on the European listings
SPLIT, START, END = date(2018, 1, 1), date(1900, 1, 1), date(2099, 1, 1)
PERIODS = {"to 2017": (START, SPLIT), "2018 on": (SPLIT, END)}
BOOK = {"book 1993-2017": (date(1993, 1, 1), SPLIT), "book 2009-2017": (date(2009, 1, 1), SPLIT)}


def read(row):
    """(as-traded bars from the series' clean start, its dividends in the price's unit)."""
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    d = (pl.read_csv(prices.need(DATA / f"{row['ticker']}_{row['isin']}.csv"), try_parse_dates=True, infer_schema_length=None)
         .select("date", "open", "high", "low", "close", "volume", "RealClose").sort("date"))
    d = d.filter(pl.col("date") >= prices.clean_start(d))
    path = DATA / "dividends" / f"{row['isin']}.csv"
    divs = pl.DataFrame(schema={"date": pl.Date, "div": pl.Float64})
    if path.exists():
        # Typed on read: a fund that pays nothing (GLD) has a header-only file, which would otherwise read as text.
        raw = (pl.read_csv(path, schema_overrides={"ex_date": pl.Date, "value": pl.Float64, "currency": pl.String})
               .filter(pl.col("type") == "div").rename({"ex_date": "date"}))
        divs = prices.on_bars(prices.dividends_in_price_units(raw, row["currency"]), d)
    return d, divs


def load(row):
    """(as-traded bars, total-return bars), both from the series' clean start."""
    d, divs = read(row)
    return d, prices.total_return(d, divs)


def between(t, lo, hi):
    return t.filter(pl.col("entry").is_between(lo, hi, closed="left"))


def summary(t):
    if t.is_empty():
        return {"trades": 0}
    return {"trades": t.height, "win_rate": float((t["ret"] > 0).mean()), "avg_ret": float(t["ret"].mean()),
            "avg_unit_sum": float(t["unit_sum"].mean()), "avg_net": float(t["net"].mean()),
            "net_win_rate": float((t["net"] > 0).mean()), "avg_bars": float(t["bars"].mean()),
            "two_units": float((t["units"] == 2).mean()), **perf.trade_stats(t["net"])}


def portfolio(tr, t30, cost, lo, hi):
    """The strategy and buy-and-hold over [lo, hi), plus buy-and-hold scaled to the strategy's time invested."""
    s = perf.between(perf.strategy_returns(tr, t30, cost), lo, hi)
    b = perf.between(perf.buy_and_hold_returns(tr), lo, hi)
    if s.height < 60:
        return None
    strat, bh = perf.stats(s), perf.stats(b)
    scaled = perf.stats(b.with_columns(ret=pl.col("ret") * strat["invested"], invested=pl.lit(strat["invested"])))
    return {"strategy": strat, "buy_and_hold": bh, "buy_and_hold_scaled": scaled}


def market(row, draws):
    raw, tr = load(row)
    cost = COST[row["currency"]]
    t30, t25 = trades(tr, 30, 25, 55, cost), trades(tr, 25, 20, 55, cost)
    r = {"ticker": row["ticker"], "market": row["market"], "group": row["group"], "first_bar": str(tr["date"][0]),
         "last_bar": str(tr["date"][-1]), "cost_side": cost, "periods": {}}
    for p, (lo, hi) in PERIODS.items():
        n = between(next_open(tr, t30, cost), lo, hi)
        w = between(worst_fills(tr, t30, cost), lo, hi)
        r["periods"][p] = {"30/25": summary(between(t30, lo, hi)), "25/20": summary(between(t25, lo, hi)),
                           "next_open_30/25": {"trades": n.height, "avg_net": float(n["net"].mean()) if n.height else None},
                           "worst_fills_30/25": {"trades": w.height, "avg_net": float(w["net"].mean()) if w.height else None,
                                                 "net_win_rate": float((w["net"] > 0).mean()) if w.height else None},
                           "forward": forward_table(tr, between(t30, lo, hi)["entry"], lo, hi, draws),
                           "portfolio": portfolio(tr, t30, cost, lo, hi)}
    if row["ticker"] == "SPY":
        p30, p25 = trades(raw, 30, 25, 55, cost), trades(raw, 25, 20, 55, cost)
        r["book_price_only"] = {p: {"30/25": summary(between(p30, lo, hi)), "25/20": summary(between(p25, lo, hi))}
                                for p, (lo, hi) in BOOK.items()}
        r["verdict"] = judge(tr, between(t30, SPLIT, END), SPLIT)
        r["verdict_price_only"] = judge(raw, between(p30, SPLIT, END), SPLIT)
        worst = between(t30, SPLIT, END).with_columns(net=worst_fills(tr, between(t30, SPLIT, END), cost)["net"])
        r["verdict_worst_fills"] = judge(tr, worst, SPLIT)
        v = r["verdict"]
        r["verdict"]["break_even_slip"] = v["edge"] / 2   # extra cost a side that takes the edge over the baseline to 0
        r["verdict"]["concentration"] = concentration(tr, between(t30, SPLIT, END), SPLIT)
    curves = pl.DataFrame({"date": tr["date"], "strategy": perf.strategy_returns(tr, t30, cost)["ret"],
                           "buy_and_hold": perf.buy_and_hold_returns(tr)["ret"]})
    return r, {"30_25": t30, "25_20": t25}, tr, curves


def pct(x):
    return f"{x:+.2%}" if x is not None and x == x else "   n/a"


def show(r):
    print(f"\n{r['ticker']:5} {r['market']} ({r['group']})  {r['first_bar']} -> {r['last_bar']}")
    for p, s in r["periods"].items():
        x, f = s["30/25"], s["portfolio"]
        if not x["trades"] or f is None:
            print(f"  {p:8} no trades")
            continue
        st, bh = f["strategy"], f["buy_and_hold"]
        print(f"  {p:8} n {x['trades']:4} win {x['net_win_rate']:.0%} net {pct(x['avg_net'])} next-open "
              f"{pct(s['next_open_30/25']['avg_net'])} worst {pct(s['worst_fills_30/25']['avg_net'])} | strat CAGR {pct(st['cagr'])} Sharpe {st['sharpe']:.2f} "
              f"MDD {pct(st['max_dd'])} in {st['invested']:.0%} | B&H CAGR {pct(bh['cagr'])} Sharpe {bh['sharpe']:.2f} "
              f"MDD {pct(bh['max_dd'])}")
    for key in ("verdict", "verdict_price_only", "verdict_worst_fills"):
        if key in r:
            v = r[key]
            print(f"  {key}: n {v['trades']} trade {pct(v['trade_mean'])} base {pct(v['baseline_mean'])} edge "
                  f"{pct(v['edge'])} t {v['welch_t']:+.2f} -> {v['verdict']}")
    if "verdict" in r:
        c = r["verdict"]["concentration"]
        w = c["without_best_5"]
        print(f"  profit from the best 3/5/10 trades: " + " / ".join(f"{s:.0%}" for s in c["best_share"].values())
              + f"; without the best 5: edge {pct(w['edge'])} t {w['welch_t']:+.2f} -> {w['verdict']}")


def main(argv):
    draws = 10_000
    results, all_trades, bars, curves = {}, {}, {}, {}
    for row in MARKETS.iter_rows(named=True):
        k = row["ticker"]
        results[k], all_trades[k], bars[k], curves[k] = market(row, draws)
        show(results[k])
    # Kept under SPY, the anchor: numbers.json's top-level keys are read as markets (charts.py, trade_report.py).
    overlap = perf.entry_overlap({k: t["30_25"] for k, t in all_trades.items()}, "SPY", SPLIT)
    results["SPY"]["others_overlap_2018_on"] = overlap
    print(f"\nThe other markets' trades, 2018 on, against SPY's entry weeks: {overlap}")
    if "--live" not in argv:
        print(f"\nWould write numbers.json, trades and daily returns to {OUT}, RealTest CSVs to {DATA / 'rt'}. "
              "Add --live.")
        return
    (HERE / "numbers.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    (DATA / "rt").mkdir(exist_ok=True)
    for k in results:
        for rule, t in all_trades[k].items():
            t.write_csv(OUT / f"python_{k}_{rule}.csv")
        curves[k].write_csv(OUT / f"daily_{k}.csv")
        bars[k].select("date", "open", "high", "low", "close", "volume").write_csv(
            DATA / "rt" / f"{k}.csv", date_format="%Y-%m-%d")
    # Total-return prices carry many decimals; without a TickSize our RealTest runs rounded fills to the cent.
    MARKETS.select(Symbol="ticker", Name="market", Type=pl.lit("Stock"), TickSize=pl.lit(0.000001)).write_csv(
        DATA / "rt" / "symbols.csv")
    print("Wrote numbers.json, trades, daily returns and RealTest CSVs.")


if __name__ == "__main__":
    main(sys.argv[1:])
