"""I-073 Double 7's, in the order of PLAN.md: the book reproduced, the instrument checked, then the three judged lines.

    python run.py          # prints everything, writes nothing
    python run.py --live   # also writes numbers.json beside this file

Stops before any judged number when the book is not reproduced (PLAN.md, Act 1) or the truncation test fails.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

import data
import engine as eng

HERE = Path(__file__).resolve().parent
BOOK_END = date(2007, 12, 31)
AFTER = date(2008, 1, 1)
LINE2 = (date(1950, 1, 1), date(1993, 1, 1))
BAR = {1: 2.85, 2: 2.87, 3: 2.88}               # tools/bar.py 23, 24, 25 (PLAN.md)
BOOK = {"SPY": (153, 0.804, 0.0085, 122.36), "QQQ": (68, 0.794, 0.0093, 31.30),
        "FXI": (26, 0.769, 0.0141, 33.20), "EWZ": (63, 0.810, 0.0182, 52.75)}
TOL_TRADES, TOL_AVG = 5, 0.0010                 # PLAN.md Act 1 stop rule


def dates(a):
    return a["date"].astype("datetime64[D]")


def d64(x):
    return np.datetime64(x, "D")


def trend_on(a, n=200, ref=None):
    """Close above its n-day SMA; `ref` (a polars frame with date, close) supplies the series to read it on."""
    if ref is None:
        return a["close"] > eng.sma(a["close"], n)
    r = ref.with_columns(sma=pl.col("close").rolling_mean(n)).select("date", up=pl.col("close") > pl.col("sma"))
    j = pl.DataFrame({"date": a["date"]}).with_columns(pl.col("date").cast(pl.Date)).join(r, on="date", how="left")
    return j["up"].fill_null(False).to_numpy()


def cut(a, last):
    keep = dates(a) <= d64(last)
    return {k: v[keep] for k, v in a.items()}


def from_(t, a, start, stop=None):
    """Trades whose entry signal falls in [start, stop)."""
    d = dates(a)
    return [(i, j) for i, j in t if d[i] >= d64(start) and (stop is None or d[i] < d64(stop))]


# ---------------------------------------------------------------- Act 1: the book, reproduced
def book_table(ticker):
    """The book's basis: prices as traded (QQQ split-adjusted), every bar from inception, to 2007-12-31, close fills,
    no costs. SPY's 200-day SMA is read on the S&P 500 index."""
    basis = "split_adjusted" if ticker == "QQQ" else "as_traded"
    a = cut(data.arrays(data.frame(ticker, basis, clean=False)), BOOK_END)
    ref = data.sp500() if ticker == "SPY" else None
    t = eng.trades(a["close"], trend_on(a, ref=ref))
    r = eng.returns(t, a, "close")
    pts = float(sum(a["close"][j] - a["close"][i] for i, j in t))
    return {"trades": len(t), "win_rate": float((r > 0).mean()), "avg": float(r.mean()), "points": pts}


def chapter_2():
    """Ch. 2 Rule 1 on the S&P 500, 1995-2007: enter on a 10-day closing low, leave on a close above the 10-day SMA, no filter."""
    s = data.sp500().filter(pl.col("date") <= BOOK_END)
    a = data.arrays(s)
    c = a["close"]
    flags = c > eng.sma(c, 10)
    entry = eng.at_low(c, 10) & (dates(a) >= d64("1995-01-01"))
    t = eng.run(entry, lambda i: eng.first_after(flags, i))
    r = eng.returns(t, a, "close")
    held = sum(j - i for i, j in t) / int((dates(a) >= d64("1995-01-01")).sum())
    return {"trades": len(t), "win_rate": float((r > 0).mean()),
            "points": float(sum(c[j] - c[i] for i, j in t)), "time_in": held}


def act_1():
    print("Act 1. The book, reproduced (prices as traded, close fills, no costs, to 2007)")
    out, ok = {}, True
    for tk, (n, win, avg, pts) in BOOK.items():
        r = book_table(tk)
        out[tk] = r
        fine = abs(r["trades"] - n) <= TOL_TRADES and abs(r["avg"] - avg) <= TOL_AVG
        ok &= fine
        print(f"  {tk}: ours {r['trades']} / {r['win_rate']:.1%} / {r['avg']:+.2%} / {r['points']:.2f} pts"
              f"   book {n} / {win:.1%} / {avg:+.2%} / {pts:.2f}   {'ok' if fine else 'OFF'}")
    c2 = chapter_2()
    out["chapter_2"] = c2
    print(f"  ch. 2 (S&P, 10-day, no filter, 1995-2007): {c2['trades']} trades, {c2['win_rate']:.1%} right, "
          f"{c2['points']:.2f} pts, {c2['time_in']:.1%} of days held   book 73.5% / 1,048.70 pts / 28.81%")
    return out, ok


# ---------------------------------------------------------------- Act 2: the instrument
def act_2():
    print("Act 2. The instrument")
    a = data.arrays(data.frame("SPY"))
    full = from_(eng.trades(a["close"], trend_on(a)), a, AFTER)
    checks = {}
    for last in ("2012-12-31", "2018-12-31", "2023-06-30"):
        b = cut(a, last)
        part = from_(eng.trades(b["close"], trend_on(b)), b, AFTER)
        before = [(i, j) for i, j in full if dates(a)[j] <= d64(last)]
        checks[last] = part == before
        print(f"  truncation at {last}: {len(before)} trades before the cut, "
              f"{'identical' if part == before else 'DIFFERENT'} when later bars are removed")
    pt = data.arrays(data.frame("SPY", "split_adjusted"))
    tp = from_(eng.trades(pt["close"], trend_on(pt)), pt, AFTER)
    sig_tr = {dates(a)[i] for i, _ in full}
    sig_pr = {dates(pt)[i] for i, _ in tp}
    print(f"  SPY from 2008, signal on total-return vs price-only closes: {len(full)} vs {len(tp)} trades, "
          f"{len(sig_tr & sig_pr)} entries shared")
    return {"truncation": checks, "tr_trades": len(full), "price_trades": len(tp),
            "shared_entries": len(sig_tr & sig_pr)}, all(checks.values())


# ---------------------------------------------------------------- Act 3: the judged lines
def one_line(a, trend, t, fill, cost, lo, hi=None):
    """Net trades against every trend day's same-fill return over the trades' median hold, days in [lo, hi)."""
    net = eng.returns(t, a, fill, cost)
    kept = [(i, j) for i, j in t if fill != "next_open" or j + 1 < len(a["open"])]
    h = int(np.median([j - i for i, j in kept]))
    d = dates(a)
    keep = (d >= d64(lo)) & (True if hi is None else d < d64(hi))
    base = eng.baseline(a, trend, h, fill, keep)
    return net, base, h, kept


def same_length(a, t, fill, cost, lo, hi=None):
    """Each trade's net return and its own yardstick: the average uptrend return over as many days as it lasted.
    The judged baseline uses one length, the median hold, and the average trade lasts longer than the median one."""
    d = dates(a)
    years = (d >= d64(lo)) & ((d < d64(hi)) if hi else True)
    held = np.array([j - i for i, j in t])
    base = {h: eng.baseline(a, trend_on(a), h, fill, years).mean() for h in set(held.tolist())}
    return eng.returns(t, a, fill, cost), np.array([base[h] for h in held]), held


def report(name, net, base, h, tstat, bar, extra=""):
    edge = float(net.mean() - base.mean())
    v = eng.verdict(edge, tstat, len(net), bar)
    print(f"  {name}: {len(net)} trades, mean {net.mean():+.3%} net, baseline {base.mean():+.3%} over {h} bars, "
          f"edge {edge:+.3%}, t {tstat:.2f} (bar {bar}){extra} -> {v}")
    return {"trades": len(net), "trade_mean": float(net.mean()), "baseline_mean": float(base.mean()),
            "hold_bars": h, "edge": edge, "t": tstat, "bar": bar, "verdict": v,
            "win_rate": float((net > 0).mean())}


def line_1():
    a = data.arrays(data.frame("SPY"))
    tr = trend_on(a)
    t = from_(eng.trades(a["close"], tr), a, AFTER)
    net, base, h, _ = one_line(a, tr, t, "next_open", data.COST["USD"], AFTER)
    out = report("Line 1, SPY 2008 on, next open, 0.05% a side", net, base, h, eng.welch_t(net, base), BAR[1])
    out["first"], out["last"] = str(dates(a)[t[0][0]]), str(dates(a)[-1])
    close = eng.returns(t, a, "close", data.COST["USD"])
    bc = eng.baseline(a, tr, h, "close", dates(a) >= d64(AFTER))
    out["close_fill"] = {"trade_mean": float(close.mean()), "edge": float(close.mean() - bc.mean()),
                         "t": eng.welch_t(close, bc)}
    print(f"     beside it, close fills: edge {out['close_fill']['edge']:+.3%}, t {out['close_fill']['t']:.2f}")
    return out


def line_2():
    s = data.sp500()
    a = data.arrays(s)
    tr = trend_on(a)
    t = from_(eng.trades(a["close"], tr), a, *LINE2)
    net, base, h, _ = one_line(a, tr, t, "close", 0.0005, *LINE2)
    return report("Line 2, S&P 500 index 1950-1992, close, 0.05% a side", net, base, h, eng.welch_t(net, base), BAR[2])


def line_3():
    nets, excess, weeks, bars_held, per = [], [], [], [], {}
    frames = {tk: data.arrays(data.frame(tk)) for tk in data.EU_UK}
    trades_by = {}
    for tk, a in frames.items():
        tr = trend_on(a)
        t = [(i, j) for i, j in from_(eng.trades(a["close"], tr), a, AFTER) if j + 1 < len(a["open"])]
        trades_by[tk] = (a, tr, t)
        bars_held += [j - i for i, j in t]
    h = int(np.median(bars_held))                              # one hold for the pool (PLAN.md, fixed in code)
    bases = []
    for tk, (a, tr, t) in trades_by.items():
        cost = data.COST[data.currency(tk)]
        net = eng.returns(t, a, "next_open", cost)
        base = eng.baseline(a, tr, h, "next_open", dates(a) >= d64(AFTER))
        nets.append(net)
        bases.append(base)
        excess.append(net - base.mean())
        weeks.append(eng.iso_week(dates(a)[[i for i, _ in t]]))
        per[tk] = {"trades": len(net), "edge": float(net.mean() - base.mean()), "t": eng.welch_t(net, base)}
    net, base = np.concatenate(nets), np.concatenate(bases)
    ex, wk = np.concatenate(excess), np.concatenate(weeks)
    tc = eng.clustered_t(ex, wk)
    out = report("Line 3, 8 Europe/UK ETFs pooled, 2008 on, next open, 0.10% a side", net, base, h, tc, BAR[3],
                 f", {len(np.unique(wk))} entry weeks")
    out["edge"] = float(ex.mean())                             # each trade against its own market's baseline
    out["verdict"] = eng.verdict(out["edge"], tc, len(net), BAR[3])
    out["unclustered_welch_t"] = eng.welch_t(net, base)
    out["entry_weeks"] = int(len(np.unique(wk)))
    out["per_market"] = per
    print(f"     edge against each market's own baseline {out['edge']:+.3%}; unclustered Welch t "
          f"{out['unclustered_welch_t']:.2f}; verdict {out['verdict']}")
    for tk, r in per.items():
        print(f"     {tk}: {r['trades']} trades, edge {r['edge']:+.3%}, t {r['t']:.2f}")
    return out


def main(live):
    numbers = {"made": str(date.today()), "data": str(data.COPY.name)}
    numbers["act_1"], ok = act_1()
    if not ok:
        raise SystemExit("STOP: the book is not reproduced within 5 trades and 0.10 pp (PLAN.md, Act 1)")
    numbers["act_2"], ok = act_2()
    if not ok:
        raise SystemExit("STOP: the truncation test failed: the rule sees the future")
    print("Act 3. The judged lines")
    numbers["line_1"], numbers["line_2"], numbers["line_3"] = line_1(), line_2(), line_3()
    if live:
        (HERE / "numbers.json").write_text(json.dumps(numbers, indent=1, default=str) + "\n")
        print("wrote numbers.json")


if __name__ == "__main__":
    main("--live" in sys.argv)
