"""I-063 sectors: the three judged spread lines of PLAN.md (timestamped before this run), then what is only reported.

    C:\\Python311\\python.exe run.py          # prints the verdicts and tables, writes nothing
    C:\\Python311\\python.exe run.py --live   # also writes numbers.json, every window and the RealTest series

Judged data: the dated copy data/rt/santa_sectors_2026-12-08/ (nine Select Sector SPDRs with dividends, the 19
STOXX Europe 600 supersector net-return indices). The European funds and their indices are reported only.
"""
import json
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "santa_rally"), str(HERE), str(HERE.parents[1] / "tools")]
import run as santa  # noqa: E402  (I-063's run.py: its folder is first on the path)
from bar import tradeable_t  # noqa: E402
from mechanisms import edge_of  # noqa: E402
from rules import drop_closed_days, hirsch_windows  # noqa: E402
from spreads import group_spread, rank_spread, with_ytd  # noqa: E402

DATA = HERE.parents[1] / "data" / "rt" / "santa_sectors_2026-12-08"
OUT = HERE.parents[1] / "data" / "rt" / "santa_sectors_out"
COST = 0.0005                                    # round trip (assumed)
EDGE_BAR, T_BAR, MIN_YEARS = 0.005, 2.71, 20     # PLAN.md; tools/bar.py 15
LAST = santa.LAST_YEAR

US = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
US_LATE = ["XLRE", "XLC"]
EU = {"SX3R": "Food & beverage", "SX4R": "Chemicals", "SX6R": "Utilities", "SX7R": "Banks",
      "SX86R": "Real estate", "SX8R": "Technology", "SXAR": "Autos & parts", "SXDR": "Health care",
      "SXER": "Energy", "SXFR": "Financial services", "SXIR": "Insurance", "SXKR": "Telecoms", "SXMR": "Media",
      "SXNR": "Industrial goods", "SXOR": "Construction & materials", "SXPR": "Basic resources",
      "SXQR": "Personal & household", "SXRR": "Retail", "SXTR": "Travel & leisure"}
US_CYC, US_DEF = ["XLK", "XLY", "XLB", "XLI", "XLF"], ["XLP", "XLU", "XLV"]
EU_CYC, EU_DEF = ["SX8R", "SXAR", "SXPR", "SXNR", "SX7R"], ["SX3R", "SX6R", "SXDR", "SXKR"]
FUNDS = {"EWU": "UKX", "ISF": "UKX", "EWG": "DAX", "FEZ": "SX5E", "EXW1": "SX5E",
         "VGK": "SXXR", "EZU": "SXXR", "EXSA": "SXXR", "IMEU": "SXXR"}
SECTOR_BAR = tradeable_t(15 + len(US) + len(EU))   # each sector alone, on top of the 15 tests


def etf_frame(ticker):
    isin = pl.read_csv(DATA / "etf" / "etfs.csv").filter(pl.col("ticker") == ticker)["isin"][0]
    d = santa.load_csv(DATA / "etf" / f"{ticker}_{isin}.csv").select("date", "open", "high", "low", "close", "RealClose")
    divs = santa.load_csv(DATA / "etf" / "dividends" / f"{isin}.csv").filter(pl.col("type") == "div")
    divs = divs.select(date=pl.col("ex_date").cast(pl.Date), div=pl.col("value").cast(pl.Float64))
    return santa.prices.total_return(d.drop_nulls("close").sort("date"), divs)


def index_frame(code):
    path = DATA / "stoxx" / f"{code}.csv" if code.startswith("SX") and code != "SX5E" else santa.DATA / "seen" / f"{code}.csv"
    return drop_closed_days(santa.load_csv(path).select("date", "close").drop_nulls().sort("date"))


def windows(d, name, first, last=LAST):
    """Hirsch windows of one series in [first, last], with edge and year-to-date rank."""
    w = hirsch_windows(d.select("date", "close")).filter(pl.col("year").is_between(first, last))
    return with_ytd(d, edge_of(d, w, COST)).with_columns(market=pl.lit(name))


def judge(label, s):
    edge, t = s["spread"].mean(), santa.t_stat(s["spread"].to_list())
    if s.height < MIN_YEARS:
        v = "Too few trades"
    elif edge >= EDGE_BAR and t >= T_BAR:
        v = "Tradeable"
    else:
        v = "Marginal" if edge > 0 else "Avoid"
    print(f"\n{label}: {v}  |  {s.height} years {s['year'].min()}-{s['year'].max()}, mean yearly spread {edge:+.2%}, "
          f"t {t:+.2f}, spread > 0 in {(s['spread'] > 0).mean():.0%} of years")
    return {"line": label, "verdict": v, "years": s.height, "first": s["year"].min(), "last": s["year"].max(),
            "spread": edge, "t": t, "share_positive": float((s["spread"] > 0).mean())}


def quick(label, s, col="spread"):
    e = s[col].to_list()
    t = santa.t_stat(e) if len(e) > 2 else float("nan")
    print(f"  {label:<46} {len(e):>3} yrs  {sum(e) / len(e):+.2%}  t {t:+.2f}")
    return {"label": label, "years": len(e), "mean": sum(e) / len(e), "t": t}


def sector_table(title, w, names):
    print(f" {title} (bar for one sector alone: t >= {SECTOR_BAR:.2f})")
    out = []
    for m, g in w.group_by("market"):
        e = g["edge"].to_list()
        out.append({"market": m[0], "name": names.get(m[0], m[0]), "years": g.height, "first": g["year"].min(),
                    "edge": sum(e) / len(e), "t": santa.t_stat(e), "up": float((g["ret"] > 0).mean())})
    for r in sorted(out, key=lambda r: -r["edge"]):
        print(f"  {r['name']:<26} {r['years']:>3} yrs from {r['first']}  edge {r['edge']:+.2%}  t {r['t']:+.2f}  "
              f"up {r['up']:.0%}")
    return out


def by_decade(label, s):
    g = (s.with_columns(decade=pl.col("year") // 10 * 10).group_by("decade")
         .agg(n=pl.len(), m=pl.col("spread").mean()).sort("decade"))
    print(f"  {label}: " + "  ".join(f"{r['decade']}s {r['m']:+.2%} ({r['n']})" for r in g.iter_rows(named=True)))


def split_at_turn(frames, w):
    """Raw returns of each window's December part (entry -> last December close) and January part (first January
    close -> exit). The day from the last December close to the first January close is in neither."""
    rows = []
    for r in w.iter_rows(named=True):
        d = frames[r["market"]]
        dec = d.filter(pl.col("date").is_between(r["entry"], r["exit"]) & (pl.col("date").dt.year() == r["year"]))
        jan = d.filter(pl.col("date").is_between(r["entry"], r["exit"]) & (pl.col("date").dt.year() == r["year"] + 1))
        rows.append({"dec": dec["close"][-1] / dec["close"][0] - 1, "jan": jan["close"][-1] / jan["close"][0] - 1})
    return w.with_columns(pl.DataFrame(rows))


def turn_spreads(frames, w, n):
    """Per year: losers minus winners (ranked as line 1/2) on the December part and on the January part."""
    w = split_at_turn(frames, w.drop_nulls("ytd"))
    out = {}
    for part in ("dec", "jan"):
        s = rank_spread(w.with_columns(edge=pl.col(part)), n)
        out[part] = s
    return out


def common_calendar(frames, min_series):
    """Every series on one calendar: the days at least `min_series` of them hold, each carried forward."""
    days = pl.concat([d.select("date") for d in frames.values()]).group_by("date").len()
    cal = days.filter(pl.col("len") >= min_series).select("date").sort("date")
    out = {}
    for name, d in frames.items():
        j = cal.join_asof(d.select("date", "close").sort("date"), on="date", strategy="backward")
        out[name] = j.filter(pl.col("date") >= d["date"].min()).drop_nulls("close")
    return out


def on_dates(ix, fw):
    """The index over the fund's own entry and exit dates (its last close on or before each), with the index's own
    normal week as the baseline."""
    ix = ix.select("date", "close").sort("date")
    at = lambda col: (fw.select("year", date=col).sort("date")  # noqa: E731
                      .join_asof(ix, on="date", strategy="backward").sort("year")["close"])
    w = fw.select("year", "entry", "exit", "span").sort("year").with_columns(
        ret=at(pl.col("exit")) / at(pl.col("entry")) - 1)
    return edge_of(ix, w, COST)


def write_rt(frames):
    (OUT / "rt").mkdir(parents=True, exist_ok=True)
    for ticker, d in frames.items():
        d.select(Date=pl.col("date").dt.strftime("%Y-%m-%d"), Open="open", High="high", Low="low", Close="close",
                 Volume=pl.lit(0)).write_csv(OUT / "rt" / f"{ticker}.csv")


def main(live=False):
    res = {}
    us_frames = {t: etf_frame(t) for t in US + US_LATE}
    eu_frames = {c: index_frame(c) for c in EU}
    us = pl.concat([windows(us_frames[t], t, 1999) for t in US], how="diagonal_relaxed")
    eu = pl.concat([windows(eu_frames[c], c, 1992) for c in EU], how="diagonal_relaxed")

    # ---------- judged ----------
    s1, s2 = rank_spread(us, 3), rank_spread(eu, 5)
    us_cd = group_spread(us, US_CYC, US_DEF).rename({"spread": "us"})
    eu_cd = group_spread(eu.filter(pl.col("year") >= 1999), EU_CYC, EU_DEF).rename({"spread": "eu"})
    s3 = us_cd.join(eu_cd, on="year").select("year", spread=(pl.col("us") + pl.col("eu")) / 2)
    res["line1"] = judge("Line 1  US, the year's losers - winners (bottom 3 - top 3 of 9 SPDRs)", s1)
    res["line2"] = judge("Line 2  Europe, the year's losers - winners (bottom 5 - top 5 STOXX supersectors)", s2)
    res["line3"] = judge("Line 3  cyclical - defensive, US and Europe pooled", s3)

    # ---------- reported, not judged ----------
    rep = res["reported"] = {}
    print("\nReported, not judged")
    print(" Each half of line 3:")
    rep["l3_us"] = quick("US cyclical - defensive", us_cd, "us")
    rep["l3_eu"] = quick("Europe cyclical - defensive", eu_cd, "eu")
    print(" Europe from 1999 (after STOXX's back-calculation):")
    rep["l2_1999"] = quick("Line 2 from 1999", s2.filter(pl.col("year") >= 1999))
    print(" Line 1 with XLRE and XLC once they exist (still bottom 3 - top 3):")
    us_all = pl.concat([us] + [windows(us_frames[t], t, 1999) for t in US_LATE], how="diagonal_relaxed")
    rep["l1_all"] = quick("US losers - winners, 9 to 11 SPDRs", rank_spread(us_all, 3))
    print(" By decade (mean yearly spread, years):")
    for label, s in (("Line 1 US losers - winners", s1), ("Line 2 Europe losers - winners", s2),
                     ("Line 3 cyclical - defensive", s3)):
        by_decade(label, s)
    print(" Losers - winners, raw return, split at the turn (window dressing: winners lead in December?):")
    for label, frames, w, n in (("US", us_frames, us, 3), ("Europe", eu_frames, eu, 5)):
        parts = turn_spreads(frames, w, n)
        rep[f"turn_{label}"] = {p: quick(f"{label} {p} part", parts[p]) for p in ("dec", "jan")}
    print(" Year-to-date losers and winners, what each sector was (times in the bottom / top group):")
    for label, s in (("US", s1), ("Europe", s2)):
        lo = pl.Series(",".join(s["losers"]).split(",")).value_counts().sort(["count", ""], descending=[True, False])
        hi = pl.Series(",".join(s["winners"]).split(",")).value_counts().sort(["count", ""], descending=[True, False])
        print(f"  {label} losers:  " + ", ".join(f"{r[0]} {r[1]}" for r in lo.head(5).iter_rows()))
        print(f"  {label} winners: " + ", ".join(f"{r[0]} {r[1]}" for r in hi.head(5).iter_rows()))
    names = {**{t: t for t in US + US_LATE}, **EU}
    us_full = pl.concat([windows(us_frames[t], t, 1999) for t in US + US_LATE], how="diagonal_relaxed")
    rep["us_sectors"] = sector_table("US sectors, each alone, 1999-2025 (XLRE, XLC from launch)", us_full, names)
    rep["eu_sectors"] = sector_table("European supersectors, each alone, 1992-2025", eu, names)
    print(" Pooled sector edge (equal weight), for comparison with the index:")
    rep["us_pooled"] = quick("US nine SPDRs, equal weight", us.group_by("year").agg(spread=pl.col("edge").mean()).sort("year"))
    rep["eu_pooled"] = quick("Europe supersectors, equal weight",
                             eu.group_by("year").agg(spread=pl.col("edge").mean()).sort("year"))
    sxxr = windows(index_frame("SXXR"), "SXXR", 1992)
    rep["sxxr"] = quick("STOXX Europe 600 net return", sxxr.rename({"edge": "spread"}))

    print(" Europe, equal-weight supersectors, by period (STOXX computed 1992-98 itself):")
    eu_eq = eu.group_by("year").agg(spread=pl.col("edge").mean()).sort("year")
    for a, b in ((1992, 1998), (1999, 2025), (2010, 2025)):
        rep[f"eu_pooled_{a}"] = quick(f"Europe equal weight {a}-{b}", eu_eq.filter(pl.col("year").is_between(a, b)))
    print(" Europe on a common calendar (days held by at least 10 supersectors, each carried forward):")
    eu_c = common_calendar(eu_frames, 10)
    eu_cw = pl.concat([windows(eu_c[c], c, 1992) for c in EU], how="diagonal_relaxed")
    rep["l2_common"] = quick("Line 2 on the common calendar", rank_spread(eu_cw, 5))
    rep["eu_pooled_common"] = quick("Europe equal weight, common calendar",
                                    eu_cw.group_by("year").agg(spread=pl.col("edge").mean()).sort("year"))

    print(" European funds against their own index, same years (fund total return; index as shown):")
    print("  (index A: its own trading days; index B: on the fund's entry and exit dates)")
    rep["funds"] = []
    for fund, idx in FUNDS.items():
        f = etf_frame(fund)
        first = f["date"].min().year + 1
        fw = windows(f, fund, first)
        ix = index_frame(idx)
        iw = windows(ix, idx, first).select("year", iedge="edge")
        same = on_dates(ix, fw).select("year", sedge="edge", sret="ret")
        j = fw.select("year", "edge", "ret").join(iw, on="year").join(same, on="year")
        row = {"fund": fund, "index": idx, "years": j.height, "first": j["year"].min(), "edge": j["edge"].mean(),
               "t": santa.t_stat(j["edge"].to_list()), "index_edge": j["iedge"].mean(),
               "index_t": santa.t_stat(j["iedge"].to_list()), "gap": (j["edge"] - j["iedge"]).mean(),
               "index_same_dates": j["sedge"].mean(), "gap_same_dates": (j["edge"] - j["sedge"]).mean(),
               "gap_same_dates_t": santa.t_stat((j["edge"] - j["sedge"]).to_list()),
               "return_gap_same_dates": (j["ret"] - j["sret"]).mean(),
               "return_gap_same_dates_t": santa.t_stat((j["ret"] - j["sret"]).to_list()),
               "different_entry": int((fw["entry"] != windows(ix, idx, first)["entry"]).sum())
               if fw.height == iw.height else None}
        rep["funds"].append(row)
        print(f"  {fund:<5} vs {idx:<5} {row['years']:>3} yrs from {row['first']}  fund {row['edge']:+.2%} "
              f"(t {row['t']:+.2f})  index A {row['index_edge']:+.2%} (t {row['index_t']:+.2f})  gap {row['gap']:+.2%}"
              f"  |  index B {row['index_same_dates']:+.2%}  gap {row['gap_same_dates']:+.2%} "
              f"(t {row['gap_same_dates_t']:+.2f}); raw return gap {row['return_gap_same_dates']:+.2%} "
              f"(t {row['return_gap_same_dates_t']:+.2f})  entry days differ in {row['different_entry']} yrs")

    if live:
        OUT.mkdir(parents=True, exist_ok=True)
        (HERE / "numbers.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        pl.concat([us_full.with_columns(region=pl.lit("US")), eu.with_columns(region=pl.lit("Europe"))],
                  how="diagonal_relaxed").drop("entry_i", "exit_i").write_csv(OUT / "windows.csv")
        write_rt({t: us_frames[t] for t in US})
        print(f"\nwrote numbers.json, {OUT / 'windows.csv'} and the RealTest series")
    return res


if __name__ == "__main__":
    main("--live" in sys.argv)
