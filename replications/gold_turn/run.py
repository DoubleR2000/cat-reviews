"""I-064 gold turn: the two judged lines of PLAN.md (timestamped before this run), then what is only reported.

    C:\\Python311\\python.exe run.py          # prints the verdicts, writes nothing
    C:\\Python311\\python.exe run.py --live   # also writes numbers.json, every window and the RealTest series

Judged data: the dated copy data/rt/gold_turn_2026-12-08/ (PL and PA contracts, GDX and GDXJ with dividends).
Reported only: GLD, SLV, SPY and GC, SI from the I-063 copy (seen before this test).
"""
import json
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "santa_rally"), str(HERE)]   # I-063's first, so `run` below is not this file
import run as santa  # noqa: E402
from mechanisms import edge_of, etf_frame as seen_etf  # noqa: E402
from rules import dated_windows, hirsch_windows, yearly_edges  # noqa: E402
from cycle import main_cycle  # noqa: E402

DATA = HERE.parents[1] / "data" / "rt" / "gold_turn_2026-12-08"
OUT = HERE.parents[1] / "data" / "rt" / "gold_turn_out"
COST = 0.0005                                    # round trip, futures and ETFs (assumed)
EDGE_BAR, T_BAR, MIN_YEARS = 0.005, 2.64, 20     # PLAN.md; tools/bar.py 12
LAST = santa.LAST_YEAR
METALS, MINERS = ("PL", "PA"), ("GDX", "GDXJ")
FIRST_METALS, FIRST_MINERS = 2004, 2006


class CycleRoot(santa.Root):
    """A root's contracts, main-cycle months only (the serial months are thin)."""

    def __init__(self, folder, name):
        super().__init__(folder)
        self.months = main_cycle(self.months, name)
        self.closes = {m: self.closes[m] for m in self.months}
        self.calendar = sorted(set().union(*[set(c) for c in self.closes.values()]))


def metal_windows(name, first=None, last=LAST):
    root = CycleRoot(DATA / "futures" / name, name)
    w, skipped, base_n = santa.futures_windows(None, name, root=root, first_year=first, last_year=last)
    return w, skipped, base_n, root


def etf_frame(ticker):
    isin = pl.read_csv(DATA / "etf" / "etfs.csv").filter(pl.col("ticker") == ticker)["isin"][0]
    d = santa.load_csv(DATA / "etf" / f"{ticker}_{isin}.csv").select("date", "open", "high", "low", "close", "RealClose")
    divs = santa.load_csv(DATA / "etf" / "dividends" / f"{isin}.csv").filter(pl.col("type") == "div")
    divs = divs.select(date=pl.col("ex_date").cast(pl.Date), div=pl.col("value").cast(pl.Float64))
    return santa.prices.total_return(d.drop_nulls("close").sort("date"), divs)


def etf_windows(d, ticker, first, last=LAST, dated=False):
    make = dated_windows if dated else hirsch_windows
    w = make(d.select("date", "close")).filter(pl.col("year").is_between(first, last))
    return edge_of(d, w, COST).with_columns(market=pl.lit(ticker))


def verdict(yearly):
    if yearly.height < MIN_YEARS:
        return "Too few trades"
    edge, t = yearly["edge"].mean(), santa.t_stat(yearly["edge"].to_list())
    if edge >= EDGE_BAR and t >= T_BAR:
        return "Tradeable"
    return "Marginal" if edge > 0 else "Avoid"


def show(label, w):
    e = w["edge"].to_list()
    t = santa.t_stat(e) if len(e) > 2 else float("nan")
    print(f"  {label:<34} {w.height:>3} yrs {w['year'].min()}-{w['year'].max()}  return {w['ret'].mean():+.2%}  "
          f"edge {sum(e) / len(e):+.2%}  t {t:+.2f}  up {(w['ret'] > 0).mean():.0%}")
    return {"label": label, "years": w.height, "edge": sum(e) / len(e), "t": t}


def by_decade(label, w):
    rows = (w.with_columns(decade=pl.col("year") // 10 * 10).group_by("decade")
            .agg(n=pl.len(), edge=pl.col("edge").mean(), up=(pl.col("ret") > 0).mean()).sort("decade"))
    print(f"  {label}: " + "  ".join(f"{r['decade']}s {r['edge']:+.2%} ({r['n']}, up {r['up']:.0%})"
                                     for r in rows.iter_rows(named=True)))


def daily_beta(d, gold):
    """Beta of an ETF's daily total return to GLD's, over all their common days."""
    j = d.select("date", a="close").join(gold.select("date", b="close"), on="date").sort("date")
    j = j.with_columns(pl.col("a").pct_change(), pl.col("b").pct_change()).drop_nulls()
    return j.select(pl.cov("a", "b") / pl.var("b")).item()


def window_beta(w, gold_w):
    """Beta of the window edges on gold's window edges (fitted on the same windows: flatters gold)."""
    j = w.select("year", "edge").join(gold_w, on="year")
    return j.select(pl.cov("edge", "gold") / pl.var("gold")).item()


def beyond_gold(label, w, gold_w, beta, how):
    j = w.select("year", "edge").join(gold_w, on="year").with_columns(rest=pl.col("edge") - beta * pl.col("gold"))
    out = {"beta": beta, "edge": j["edge"].mean(), "gold_part": beta * j["gold"].mean(), "rest": j["rest"].mean(),
           "rest_t": santa.t_stat(j["rest"].to_list()), "corr": j.select(pl.corr("edge", "gold")).item()}
    print(f"  {label:<5} {how} {beta:.2f}; edge {out['edge']:+.2%} = gold part {out['gold_part']:+.2%} + rest "
          f"{out['rest']:+.2%} (t {out['rest_t']:+.2f}); correlation of window edges {out['corr']:.2f}")
    return out


def write_rt(frames):
    (OUT / "rt").mkdir(parents=True, exist_ok=True)
    for ticker, d in frames.items():
        d.select(Date=pl.col("date").dt.strftime("%Y-%m-%d"), Open="open", High="high", Low="low", Close="close",
                 Volume=pl.lit(0)).write_csv(OUT / "rt" / f"{ticker}.csv")


def main(live=False):
    results, windows = {}, []

    # ---------- judged ----------
    metals, skipped, roots = [], {}, {}
    for name in METALS:
        w, skipped[name], _, roots[name] = metal_windows(name, FIRST_METALS)
        metals.append(w)
    metals = pl.concat(metals, how="diagonal_relaxed")
    results["metals"] = santa.summarise("Line 1  metals, PL + PA", metals, 1, verdict)
    results["metals"]["windows_skipped"] = skipped
    print(f"   windows skipped (not inside one contract): {sum(skipped.values())}; contracts used: "
          + ", ".join(f"{m}: {sorted(set(metals.filter(pl.col('market') == m)['contract'].dt.month().to_list()))}"
                      for m in METALS))
    frames = {t: etf_frame(t) for t in MINERS}
    miners = pl.concat([etf_windows(frames[t], t, FIRST_MINERS) for t in MINERS], how="diagonal_relaxed")
    results["miners"] = santa.summarise("Line 2  gold miners, GDX + GDXJ (total return)", miners, 1, verdict)
    windows += [metals.with_columns(line=pl.lit("metals")), miners.with_columns(line=pl.lit("miners"))]

    # ---------- reported, not judged ----------
    rep = results["reported"] = {}
    print("\nReported, not judged")
    print(" Each market alone (judged years):")
    for m, w in [(m, metals.filter(pl.col("market") == m)) for m in METALS] + \
                [(t, miners.filter(pl.col("market") == t)) for t in MINERS]:
        rep[m] = show(m, w)
    print(" Platinum and palladium before 2004 (volume not recorded before 2001):")
    early = {}
    for name in METALS:
        early[name], *_ = metal_windows(name, None, FIRST_METALS - 1)
        rep[f"{name} before 2004"] = show(f"{name} to 2003", early[name])
    print(" By decade (edge, windows, share up):")
    for name in METALS:
        by_decade(name, pl.concat([early[name], metals.filter(pl.col("market") == name)], how="diagonal_relaxed"))
    for t in MINERS:
        by_decade(t, miners.filter(pl.col("market") == t))
    print(" danw's Dec 24 -> Jan 5 (close to close):")
    for t in MINERS:
        rep[f"{t} Dec 24"] = show(f"{t} Dec 24 -> Jan 5", etf_windows(frames[t], t, FIRST_MINERS, dated=True))
    for name in METALS:
        root, judged = roots[name], metals.filter(pl.col("market") == name)
        per_day = (judged["base"] / judged["span"]).mean()
        cal = pl.DataFrame({"date": root.calendar, "close": [1.0] * len(root.calendar)})
        dw = dated_windows(cal).filter(pl.col("year").is_between(FIRST_METALS, LAST))
        rets = [root.ret(e, x)[0] for e, x in zip(dw["entry"], dw["exit"])]
        dw = dw.with_columns(ret=pl.Series(rets, dtype=pl.Float64)).drop_nulls("ret")
        dw = dw.with_columns(edge=pl.col("ret") - COST - pl.col("span") * per_day)
        rep[f"{name} Dec 24"] = show(f"{name} Dec 24 -> Jan 5", dw)
    print(" Miners: worst fill (entry bar's high, exit bar's low) and break-even cost:")
    for t in MINERS:
        d, w = frames[t], miners.filter(pl.col("market") == t)
        worst = (d["low"].gather(w["exit_i"]) / d["high"].gather(w["entry_i"]) - 1).mean() - COST
        print(f"  {t:<5} worst-fill mean return {worst:+.2%}; break-even round trip {w['edge'].mean() + COST:.2%}")
        rep[f"{t} worst fill"] = worst
    yearly = yearly_edges(miners.select("market", "year", "edge"), min_markets=1)
    print(f"  pooled miners break-even round trip {yearly['edge'].mean() + COST:.2%}")
    print(" Miners without their best years (pooled yearly edges):")
    edges = sorted(yearly["edge"].to_list(), reverse=True)
    drop_one = [santa.t_stat(edges[:i] + edges[i + 1:]) for i in range(len(edges))]
    print(f"  drop any one year: t {min(drop_one):.2f} to {max(drop_one):.2f}")
    rest = edges[2:]
    print(f"  drop the two best ({edges[0]:+.2%}, {edges[1]:+.2%}): "
          f"edge {sum(rest) / len(rest):+.2%}, t {santa.t_stat(rest):.2f}")
    print(" Seen before this test (I-063 copy), same years, for comparison:")
    for t, first in (("SPY", FIRST_MINERS), ("GLD", FIRST_MINERS), ("SLV", FIRST_MINERS)):
        rep[f"{t} (seen)"] = show(f"{t} {first}-{LAST} (seen)", etf_windows(seen_etf(t), t, first))
    seen = {}
    for r in ("GC", "SI"):
        seen[r], *_ = santa.futures_windows(santa.DATA / "futures" / r, r, first_year=FIRST_METALS)
        rep[f"{r} (seen)"] = show(f"{r} {FIRST_METALS}-{LAST} (seen, any-month rule)", seen[r])
    print(" How much is gold's own (seen) move? Each window edge less beta x gold's edge that year:")
    gld = seen_etf("GLD")
    gld_w = etf_windows(gld, "GLD", FIRST_MINERS).select("year", gold="edge")
    for t in MINERS:
        rep[f"{t} beyond gold"] = beyond_gold(t, miners.filter(pl.col("market") == t), gld_w,
                                              daily_beta(frames[t], gld), "daily beta to GLD")
    gc_w = seen["GC"].select("year", gold="edge")
    for name in METALS:
        w = metals.filter(pl.col("market") == name)
        rep[f"{name} beyond gold"] = beyond_gold(name, w, gc_w, window_beta(w, gc_w), "beta to GC over the windows")

    if live:
        OUT.mkdir(parents=True, exist_ok=True)
        pl.concat(windows, how="diagonal_relaxed").drop("entry_i", "exit_i").write_csv(OUT / "windows.csv")
        write_rt(frames)
        (HERE / "numbers.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
        print(f"\nwrote {OUT / 'windows.csv'}, {OUT / 'rt'} and numbers.json")
    return results


if __name__ == "__main__":
    main(live="--live" in sys.argv)
