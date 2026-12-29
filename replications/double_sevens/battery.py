"""I-073 Double 7's: the reported tests of PLAN.md, Acts 4 to 8 (nothing here is judged).

    python battery.py          # prints everything, writes nothing
    python battery.py --live   # also writes battery.json beside this file

Unless a test says otherwise: next-open fills, 0.05% a side (0.10% Europe/UK), total-return prices, entries from
2008-01-01, each trade set against every trend day's same-fill return over the trades' median hold.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

import data
import engine as eng
from run import AFTER, cut, d64, dates, from_, trend_on

HERE = Path(__file__).resolve().parent
RNG = np.random.default_rng(73)
I041 = data._load_module("rsi_powerzones_rules", data.RSI / "rules.py")
_cache = {}


def arr(tk):
    if tk not in _cache:
        _cache[tk] = data.arrays(data.frame(tk))
    return _cache[tk]


def cost(tk):
    return data.COST[data.currency(tk)]


def kept(t, a, fill="next_open"):
    return [(i, j) for i, j in t if fill != "next_open" or j + 1 < len(a["open"])]


def stats(a, trend, t, c, lo=AFTER, hi=None, fill="next_open", base_keep=None):
    """n, mean, edge, Welch t, win rate, median hold for trades t (already filtered) against trend days in [lo, hi)."""
    t = kept(t, a, fill)
    if len(t) < 2:
        return {"n": len(t)}
    net = eng.returns(t, a, fill, c)
    h = int(np.median([j - i for i, j in t]))
    d = dates(a)
    keep = (d >= d64(lo)) & ((d < d64(hi)) if hi else True)
    if base_keep is not None:
        keep &= base_keep
    base = eng.baseline(a, trend, h, fill, keep)
    if len(base) < 2:
        return {"n": len(t)}
    return {"n": len(t), "mean": float(net.mean()), "edge": float(net.mean() - base.mean()),
            "t": eng.welch_t(net, base), "win": float((net > 0).mean()), "hold": h, "base": float(base.mean())}


def fmt(s):
    if "edge" not in s:
        return f"{s.get('n', 0)} trades"
    return f"{s['n']} trades, edge {s['edge']:+.2%}, t {s['t']:.2f}, win {s['win']:.0%}, hold {s['hold']}"


def pooled(rows):
    """rows: [(net array, baseline mean, entry dates)] -> edge, clustered t, n, and the t with one value a day."""
    ex = np.concatenate([n - b for n, b, _ in rows if len(n)])
    dd = np.concatenate([e for n, _, e in rows if len(n)])
    if len(ex) < 2:
        return {"n": len(ex)}
    wk = eng.iso_week(dd)
    by_day = pl.DataFrame({"d": dd, "x": ex}).group_by("d").agg(pl.col("x").mean())["x"].to_numpy()
    return {"n": int(len(ex)), "edge": float(ex.mean()), "t_week": eng.clustered_t(ex, wk),
            "days": int(len(by_day)), "t_day": float(by_day.mean() / (by_day.std(ddof=1) / np.sqrt(len(by_day))))}


def pool_markets(tickers, lo=AFTER, fill="next_open", exit_fn=None):
    rows, per = [], {}
    for tk in tickers:
        a = arr(tk)
        tr = trend_on(a)
        t = kept(from_(trades_with(a, tr, exit_fn), a, lo), a, fill)
        s = stats(a, tr, t, cost(tk), lo, fill=fill)
        per[tk] = s
        if "edge" in s:
            rows.append((eng.returns(t, a, fill, cost(tk)), s["base"], dates(a)[[i for i, _ in t]]))
    return pooled(rows), per


def trades_with(a, tr, exit_fn=None, n=7):
    if exit_fn is None:
        return eng.trades(a["close"], tr, n, n)
    return eng.run(eng.entries_ok(a["close"], tr, n), exit_fn(a))


# ---------------------------------------------------------------- exits (PLAN.md 15)
def _after_book(a, flag_fn):
    c = a["close"]
    book, extra = eng.book_exit_flags(c, 7), flag_fn(a)

    def at(i):
        j = eng.first_after(book, i)
        return None if j is None else eng.first_after(extra, j)
    return at


def _first(flags):
    return lambda i: eng.first_after(flags, i)


def _min_exit(*fns):
    def at(i):
        js = [f(i) for f in fns]
        return None if any(j is None for j in js) else min(js)
    return at


def _fixed(n_bars, length):
    return lambda i: i + n_bars if i + n_bars < length else None


def _book_or(a, flags):
    return _min_exit(_first(eng.book_exit_flags(a["close"], 7)), _first(flags))


def exit_families():
    def down(a):
        c = a["close"]
        return np.r_[False, c[1:] < c[:-1]]

    def below(m):
        return lambda a: a["close"] < eng.sma(a["close"], m)

    def stop(a):
        c = a["close"]
        lvl = c - 2 * eng.atr(a["high"], a["low"], c, 20)

        def at(i):
            book = eng.first_after(eng.book_exit_flags(c, 7), i)
            hit = eng.first_after(c < lvl[i], i)
            js = [j for j in (book, hit) if j is not None]
            return min(js) if book is not None else None
        return at
    fam = {
        "15a price": {
            "book: 7-day high": None,
            "first down close after the high": lambda a: _after_book(a, down),
            "close below 5-day SMA after the high": lambda a: _after_book(a, below(5)),
            "close below 10-day SMA after the high": lambda a: _after_book(a, below(10)),
            "close below 20-day SMA after the high": lambda a: _after_book(a, below(20)),
            "10-day high": lambda a: _first(eng.book_exit_flags(a["close"], 10)),
            "20-day high": lambda a: _first(eng.book_exit_flags(a["close"], 20)),
            "RSI(2) above 70": lambda a: _first(eng.wilder_rsi(a["close"], 2) > 70)},
        "15b protective": {
            "book + close below 200-day SMA": lambda a: _book_or(a, a["close"] < eng.sma(a["close"], 200)),
            "book + disaster stop 2x ATR(20)": stop},
        "15c time": {**{f"fixed {k} days": (lambda k: lambda a: _fixed(k, len(a["close"])))(k) for k in range(1, 21)},
                     **{f"book + {k}-day time stop": (lambda k: lambda a: _min_exit(
                         _first(eng.book_exit_flags(a["close"], 7)), _fixed(k, len(a["close"]))))(k)
                        for k in (5, 10, 20)}}}
    return fam


def exits(us, eu):
    out = {}
    a = arr("SPY")
    tr = trend_on(a)
    for fam, ex in exit_families().items():
        out[fam] = {}
        print(f"  {fam}")
        for name, fn in ex.items():
            t_all = trades_with(a, tr, fn)
            spy = stats(a, tr, from_(t_all, a, AFTER), cost("SPY"))
            book = stats(a, tr, from_(t_all, a, "1993-01-01", AFTER), 0.0, "1993-01-01", AFTER, fill="close")
            usp, _ = pool_markets(us, exit_fn=fn)
            eup, _ = pool_markets(eu, exit_fn=fn)
            days_in = sum(j - i for i, j in from_(t_all, a, AFTER)) / int((dates(a) >= d64(AFTER)).sum())
            out[fam][name] = {"spy": spy, "book_years": book, "us47": usp, "eu8": eup, "time_in": days_in}
            if fam != "15c time" or name.startswith("book") or name in ("fixed 1 days", "fixed 3 days",
                                                                        "fixed 5 days", "fixed 7 days",
                                                                        "fixed 10 days", "fixed 20 days"):
                print(f"    {name:40} SPY {fmt(spy)}, in {days_in:.0%} | 1993-07 edge {book.get('edge', 0):+.2%}"
                      f" | US47 edge {usp.get('edge', 0):+.2%} t {usp.get('t_week', 0):.2f}"
                      f" | EU8 edge {eup.get('edge', 0):+.2%} t {eup.get('t_week', 0):.2f}")
    fam = out["15a price"] | out["15b protective"]
    rank_book = sorted(fam, key=lambda k: -fam[k]["book_years"].get("edge", -9))
    best = rank_book[0]
    rank_after = sorted(fam, key=lambda k: -fam[k]["spy"].get("edge", -9))
    out["pick_on_book_years"] = {"best_1993_2007": best, "its_rank_after_2008": rank_after.index(best) + 1,
                                 "of": len(fam)}
    print(f"  best exit on 1993-2007 (of {len(fam)}): {best}; its rank on SPY from 2008: "
          f"{rank_after.index(best) + 1}")
    return out


# ---------------------------------------------------------------- the N grid (PLAN.md 14)
def n_grid():
    a = arr("SPY")
    out = {"filters": {}, "book_years": {}, "after": {}}
    print("  Double N on SPY 2008 on (edge %, t) by trend filter")
    for f in (None, 100, 150, 200, 250):
        tr = np.ones(len(a["close"]), bool) if f is None else trend_on(a, f)
        row = {}
        for n in range(2, 41):
            row[n] = stats(a, tr, from_(eng.trades(a["close"], tr, n, n), a, AFTER), cost("SPY"))
        out["filters"][str(f)] = row
        pos = sum(1 for s in row.values() if s.get("edge", -1) > 0)
        print(f"    filter {str(f):4}: positive edge {pos}/39; N=7 {fmt(row[7])}; "
              f"N 5-10 mean edge {np.mean([row[n].get('edge', 0) for n in range(5, 11)]):+.2%}")
    tr = trend_on(a)
    for n in range(2, 41):
        t = eng.trades(a["close"], tr, n, n)
        out["book_years"][n] = stats(a, tr, from_(t, a, "1993-01-01", AFTER), 0.0, "1993-01-01", AFTER, fill="close")
        out["after"][n] = out["filters"]["200"][n]
    eb = np.array([out["book_years"][n].get("edge", np.nan) for n in range(2, 41)])
    ea = np.array([out["after"][n].get("edge", np.nan) for n in range(2, 41)])
    rk = lambda x: np.argsort(np.argsort(-x))
    rho = float(np.corrcoef(rk(eb), rk(ea))[0, 1])
    r7 = int(rk(eb)[5]) + 1
    near = [out["book_years"][n].get("edge", 0) for n in range(5, 11)]
    out["rank_7_book_years"], out["rank_corr"] = r7, rho
    print(f"  in 1993-2007 (book's fill, no cost): N=7 ranks {r7} of 39, edge {eb[5]:+.2%}; N=5-10 edges "
          + " ".join(f"{x:+.2%}" for x in near))
    print(f"  rank correlation of N=2..40, 1993-2007 vs 2008 on: {rho:+.2f}")
    grid = {}
    for ni in range(2, 21):
        for no in range(2, 21):
            grid[f"{ni},{no}"] = stats(a, tr, from_(eng.trades(a["close"], tr, ni, no), a, AFTER), cost("SPY"))
    pos = sum(1 for s in grid.values() if s.get("edge", -1) > 0)
    out["entry_exit_grid"] = grid
    print(f"  entry-N x exit-N (2..20 each) on SPY 2008 on: positive edge in {pos} of {len(grid)} cells")
    return out


# ---------------------------------------------------------------- Act 4: rival explanations
def random_entries():
    a = arr("SPY")
    tr = trend_on(a)
    flags = eng.book_exit_flags(a["close"], 7)
    t = kept(from_(eng.trades(a["close"], tr), a, AFTER), a)
    real = eng.returns(t, a, "next_open", cost("SPY")).mean()
    days = np.flatnonzero(tr & (dates(a) >= d64(AFTER)))
    pool = []
    for d in days:
        j = eng.first_after(flags, d)
        if j is not None and j + 1 < len(a["open"]):
            pool.append(a["open"][j + 1] / a["open"][d + 1] - 1 - 2 * cost("SPY"))
    pool = np.array(pool)
    means = np.array([RNG.choice(pool, len(t), replace=False).mean() for _ in range(10_000)])
    p = float(((means >= real).sum() + 1) / 10_001)
    print(f"  random uptrend entries, same exit: their mean {pool.mean():+.2%} a trade, the signal's {real:+.2%}; "
          f"share of 10,000 random sets at least as good: {p:.3f}")
    return {"signal_mean": float(real), "random_mean": float(pool.mean()), "p": p}


def daily_pnl(a, t, c):
    """Daily returns of holding the trades (in at the next open, out at the next open after the exit signal)."""
    o, cl = a["open"], a["close"]
    r = np.zeros(len(cl))
    for i, j in kept(t, a):
        r[i + 1] += cl[i + 1] / o[i + 1] - 1 - c
        for k in range(i + 2, j + 1):
            r[k] += cl[k] / cl[k - 1] - 1
        r[j + 1] += o[j + 1] / cl[j] - 1 - c
    return r


def perf(r, d):
    eq = np.cumprod(1 + r)
    years = len(r) / 252
    dd = eq / np.maximum.accumulate(eq) - 1
    sd = r.std(ddof=1) * np.sqrt(252)
    return {"cagr": float(eq[-1] ** (1 / years) - 1), "vol": float(sd),
            "sharpe": float(r.mean() * 252 / sd) if sd else float("nan"), "max_dd": float(dd.min())}


def i041_overlap():
    a = arr("SPY")
    tr = trend_on(a)
    d = dates(a)
    t = kept(from_(eng.trades(a["close"], tr), a, AFTER), a)
    pf = pl.DataFrame({"date": a["date"], "close": a["close"]}).with_columns(pl.col("date").cast(pl.Date))
    it = I041.trades(pf)
    ix = {x: k for k, x in enumerate(pf["date"].to_list())}
    t41 = [(ix[e], ix[x]) for e, x in zip(it["entry"].to_list(), it["exit"].to_list()) if e >= AFTER]
    e41 = np.array([i for i, _ in t41])
    near = np.mean([np.any(np.abs(e41 - i) <= 5) for i, _ in t])
    keep = d >= d64(AFTER)
    r7, r41 = daily_pnl(a, t, cost("SPY"))[keep], daily_pnl(a, t41, cost("SPY"))[keep]
    mkt = np.r_[0, a["close"][1:] / a["close"][:-1] - 1][keep]
    both = (r7 != 0) | (r41 != 0)
    corr = float(np.corrcoef(r7[both], r41[both])[0, 1])
    X = np.column_stack([np.ones(len(r7)), r41, mkt])
    beta, *_ = np.linalg.lstsq(X, r7, rcond=None)
    res = r7 - X @ beta
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * res.var(ddof=3))
    combo = perf(0.5 * r7 + 0.5 * r41, d[keep])
    alone41, alone7, bh = perf(r41, d[keep]), perf(r7, d[keep]), perf(mkt, d[keep])
    out = {"entries_within_5_bars": float(near), "daily_corr_when_either_holds": corr,
           "alpha_daily": float(beta[0]), "alpha_t": float(beta[0] / se[0]), "beta_i041": float(beta[1]),
           "beta_spy": float(beta[2]), "i041": alone41, "d7": alone7, "half_half": combo, "buy_hold": bh,
           "i041_trades": len(t41), "d7_trades": len(t)}
    print(f"  I-041 on SPY 2008 on: {len(t41)} trades; {near:.0%} of Double 7 entries within 5 bars of an I-041 entry;"
          f" daily P&L correlation {corr:.2f}")
    print(f"  Double 7 daily on I-041 and SPY: alpha {beta[0] * 252:+.2%} a year (t {beta[0] / se[0]:.2f}), "
          f"beta to I-041 {beta[1]:.2f}, to SPY {beta[2]:.2f}")
    for k, v in (("I-041", alone41), ("Double 7", alone7), ("half each", combo), ("buy and hold", bh)):
        print(f"    {k:12} CAGR {v['cagr']:+.1%}, vol {v['vol']:.1%}, Sharpe {v['sharpe']:.2f}, max DD {v['max_dd']:.0%}")
    return out


def trend_variants():
    a = arr("SPY")
    c = a["close"]
    s200 = eng.sma(c, 200)
    variants = {"above 200-day (book)": c > s200, "below 200-day": c < s200, "no filter": np.ones(len(c), bool),
                "12-month return > 0": np.r_[np.zeros(252, bool), c[252:] > c[:-252]]}
    out = {}
    for name, tr in variants.items():
        s = stats(a, tr, from_(eng.trades(c, tr), a, AFTER), cost("SPY"))
        out[name] = s
        print(f"  {name:22} SPY 2008 on: {fmt(s)}")
    sp = data.arrays(data.sp500())
    for name, fn in (("above 200-day (book)", lambda x: x > eng.sma(x, 200)),
                     ("below 200-day", lambda x: x < eng.sma(x, 200)), ("no filter", lambda x: np.ones(len(x), bool))):
        tr = fn(sp["close"])
        s = stats(sp, tr, from_(eng.trades(sp["close"], tr), sp, "1950-01-01"), 0.0005, "1950-01-01", fill="close")
        out["S&P 1950 on, " + name] = s
        print(f"  S&P 1950 on (close), {name:20}: {fmt(s)}")
    pooled_below, _ = pool_markets_trend(lambda c: c < eng.sma(c, 200))
    out["US47 below 200-day"] = pooled_below
    print(f"  US 47 ETFs, below 200-day: edge {pooled_below.get('edge', 0):+.2%}, t {pooled_below.get('t_week', 0):.2f}")
    return out


def pool_markets_trend(trend_fn, tickers=None):
    rows = []
    for tk in tickers or US:
        a = arr(tk)
        tr = trend_fn(a["close"])
        t = kept(from_(eng.trades(a["close"], tr), a, AFTER), a)
        s = stats(a, tr, t, cost(tk))
        if "edge" in s:
            rows.append((eng.returns(t, a, "next_open", cost(tk)), s["base"], dates(a)[[i for i, _ in t]]))
    return pooled(rows), None


def calendar_and_overnight():
    a = arr("SPY")
    tr = trend_on(a)
    d = dates(a)
    t = kept(from_(eng.trades(a["close"], tr), a, AFTER), a)
    month = d.astype("datetime64[M]")
    pos = np.zeros(len(d), int)
    neg = np.zeros(len(d), int)
    for m in np.unique(month):
        idx = np.flatnonzero(month == m)
        pos[idx] = np.arange(1, len(idx) + 1)
        neg[idx] = np.arange(len(idx), 0, -1)
    tom = (neg <= 5) | (pos <= 3)
    net = eng.returns(t, a, "next_open", cost("SPY"))
    ent = np.array([i for i, _ in t])
    up_days = tr & (d >= d64(AFTER))
    prof = np.log1p(net)
    out = {"entries_turn_of_month": float(tom[ent].mean()), "uptrend_days_turn_of_month": float(tom[up_days].mean()),
           "profit_share_turn_of_month": float(prof[tom[ent]].sum() / prof.sum())}
    print(f"  turn of month (last 5, first 3 days): {out['entries_turn_of_month']:.0%} of entries, "
          f"{out['profit_share_turn_of_month']:.0%} of profit, {out['uptrend_days_turn_of_month']:.0%} of uptrend days")
    o, c = a["open"], a["close"]
    on, ss = [], []
    for i, j in t:
        on.append(sum(np.log(o[k] / c[k - 1]) for k in range(i + 2, j + 2)))
        ss.append(sum(np.log(c[k] / o[k]) for k in range(i + 1, j + 1)))
    h = int(np.median([j - i for i, j in t]))
    days = np.flatnonzero(up_days)
    days = days[days + 1 + h < len(o)]
    bon = np.array([np.log(o[d0 + 2:d0 + 2 + h] / c[d0 + 1:d0 + 1 + h]).sum() for d0 in days])
    bss = np.array([np.log(c[d0 + 1:d0 + 1 + h] / o[d0 + 1:d0 + 1 + h]).sum() for d0 in days])
    out |= {"trade_overnight": float(np.mean(on)), "trade_session": float(np.mean(ss)),
            "base_overnight": float(bon.mean()), "base_session": float(bss.mean())}
    print(f"  per trade (log, before costs): overnight {np.mean(on):+.2%}, session {np.mean(ss):+.2%}; "
          f"uptrend days over {h} bars: overnight {bon.mean():+.2%}, session {bss.mean():+.2%}")
    return out


def luck_and_risk():
    a = arr("SPY")
    tr = trend_on(a)
    d = dates(a)
    t = kept(from_(eng.trades(a["close"], tr), a, AFTER), a)
    net = eng.returns(t, a, "next_open", cost("SPY"))
    order = np.argsort(-net)
    lg = np.log1p(net)
    share = {k: float(lg[order[:k]].sum() / lg.sum()) for k in (3, 5, 10)}
    rest = [t[k] for k in sorted(order[5:])]
    without = stats(a, tr, rest, cost("SPY"))
    worst = [(str(d[t[k][0]]), float(net[k])) for k in np.argsort(net)[:5]]
    m3 = ((net - net.mean()) ** 3).mean() / net.std() ** 3
    keep = d >= d64(AFTER)
    r7 = daily_pnl(a, t, cost("SPY"))[keep]
    mkt = np.r_[0, a["close"][1:] / a["close"][:-1] - 1][keep]
    inn = r7 != 0
    beta_in = float(np.cov(r7[inn], mkt[inn])[0, 1] / mkt[inn].var(ddof=1))
    time_in = sum(j - i for i, j in t) / len(r7)            # from the open bought to the open sold
    strat, bh = perf(r7, None), perf(mkt, None)
    scaled = perf(mkt * time_in, None)
    wins, losses = net[net > 0], net[net <= 0]
    out = {"best_share": share, "without_best_5": without, "worst_5": worst, "skew": float(m3),
           "beta_in_trade": beta_in, "time_in": time_in, "strategy": strat, "buy_hold": bh,
           "buy_hold_scaled": scaled, "avg_win": float(wins.mean()), "avg_loss": float(losses.mean()),
           "worst": float(net.min()), "best": float(net.max())}
    print(f"  best 3/5/10 trades make {share[3]:.0%} / {share[5]:.0%} / {share[10]:.0%} of the summed log return; "
          f"without the best 5: {fmt(without)}")
    print(f"  skew {m3:.2f}; avg win {wins.mean():+.2%}, avg loss {losses.mean():+.2%}; worst trades "
          + ", ".join(f"{x} {r:+.1%}" for x, r in worst))
    print(f"  in-trade beta {beta_in:.2f}; time in market {time_in:.0%}")
    for k, v in (("Double 7", strat), ("buy and hold", bh), ("B&H x time in", scaled)):
        print(f"    {k:14} CAGR {v['cagr']:+.1%}, vol {v['vol']:.1%}, Sharpe {v['sharpe']:.2f}, max DD {v['max_dd']:.0%}")
    return out


def decay():
    sp = data.arrays(data.sp500())
    tr = trend_on(sp)
    out = {"sp500_decades": {}, "spy_rolling_5y": {}}
    for y in range(1930, 2030, 10):
        lo, hi = f"{y}-01-01", f"{y + 10}-01-01"
        s = stats(sp, tr, from_(eng.trades(sp["close"], tr), sp, lo, hi), 0.0005, lo, hi, fill="close")
        out["sp500_decades"][f"{y}s"] = s
        print(f"  S&P {y}s (close fill): {fmt(s)}")
    a = arr("SPY")
    ta = trend_on(a)
    t = eng.trades(a["close"], ta)
    for y in range(1998, 2027):
        lo, hi = f"{y - 5}-01-01", f"{y}-01-01"
        out["spy_rolling_5y"][y - 1] = stats(a, ta, from_(t, a, lo, hi), cost("SPY"), lo, hi)
    print("  SPY rolling 5-year edge (next open), ending: "
          + " ".join(f"{k}:{v.get('edge', 0):+.1%}" for k, v in out["spy_rolling_5y"].items() if k % 3 == 1))
    for name, lo, hi in (("1993-2008", "1993-01-01", "2009-01-01"), ("2009 on", "2009-01-01", None)):
        s = stats(a, ta, from_(t, a, lo, hi), cost("SPY"), lo, hi)
        out[name] = s
        print(f"  SPY {name}: {fmt(s)}")
    return out


# ---------------------------------------------------------------- Act 6: the why
def quintile_codes(x, k, min_hist=252):
    """Each day's bucket (0..k-1) from breakpoints of the series' own history up to that day (expanding); -1 before."""
    out = np.full(len(x), -1)
    hist = []
    import bisect
    for i, v in enumerate(x):
        if np.isnan(v):
            continue
        if len(hist) >= min_hist:
            pct = bisect.bisect_right(hist, v) / len(hist)
            out[i] = min(int(pct * k), k - 1)
        bisect.insort(hist, v)
    return out


def realized_vol(c, n):
    lr = np.r_[np.nan, np.diff(np.log(c))]
    s = pl.Series(lr).rolling_std(n).to_numpy()
    return s


def by_bucket(tickers, code_fn, k, lo=AFTER):
    """Pooled edge by bucket: each trade against trend days of the same market and bucket."""
    out = {}
    for b in range(k):
        rows = []
        for tk in tickers:
            a = arr(tk)
            tr = trend_on(a)
            code = code_fn(a)
            if code is None:
                continue
            t = [(i, j) for i, j in kept(from_(eng.trades(a["close"], tr), a, lo), a) if code[i] == b]
            s = stats(a, tr, t, cost(tk), lo, base_keep=(code == b))
            if "edge" in s:
                rows.append((eng.returns(t, a, "next_open", cost(tk)), s["base"], dates(a)[[i for i, _ in t]]))
        out[b] = pooled(rows)
    return out


def the_why():
    out = {}
    vx = data.vix()
    vmap = dict(zip(vx["date"].to_list(), vx["vix"].to_list()))

    def vix_code(a):
        v = np.array([vmap.get(x, np.nan) for x in a["date"].astype("datetime64[D]").astype(object)])
        return quintile_codes(v, 3)
    for lo in ("1993-01-01", AFTER):
        r = by_bucket(["SPY"], vix_code, 3, lo)
        out[f"vix_spy_from_{lo}"] = r
        print(f"  VIX tercile at entry, SPY from {str(lo)[:4]} (low/mid/high): "
              + " | ".join(f"{v.get('n', 0)} trades edge {v.get('edge', 0):+.2%} t {v.get('t_week', 0):.1f}"
                           for v in r.values()))
    for n in (21, 42, 63):
        for name, tks in (("SPY", ["SPY"]), ("US 47", US)):
            r = by_bucket(tks, lambda a, n=n: quintile_codes(realized_vol(a["close"], n), 5), 5)
            out[f"vol{n}_{name}"] = r
            print(f"  {n}-day volatility quintile, {name}: "
                  + " | ".join(f"Q{b + 1} {v.get('n', 0)} e {v.get('edge', 0):+.2%} t {v.get('t_week', 0):.1f}"
                               for b, v in r.items()))
    for n in (20, 50):
        def vol_code(a, n=n):
            v = a["volume"]
            if np.nanmax(v) <= 0:
                return None
            ratio = v / eng.sma(v, n)
            return quintile_codes(np.where(np.isfinite(ratio), ratio, np.nan), 5)
        for name, tks in (("SPY", ["SPY"]), ("US 47", US), ("EU/UK 8 (one venue)", data.EU_UK)):
            r = by_bucket(tks, vol_code, 5)
            out[f"volume{n}_{name}"] = r
            print(f"  volume / {n}-day avg quintile, {name}: "
                  + " | ".join(f"Q{b + 1} {v.get('n', 0)} e {v.get('edge', 0):+.2%} t {v.get('t_week', 0):.1f}"
                               for b, v in r.items()))
    return out


# ---------------------------------------------------------------- Act 7: does it travel?
US = data.MARKETS.filter(pl.col("currency") == "USD")["ticker"].to_list()


def travel():
    out = {"groups": {}, "funds": {}}
    groups = {g: data.MARKETS.filter(pl.col("group") == g)["ticker"].to_list()
              for g in data.MARKETS["group"].unique(maintain_order=True)}
    groups["Sectors (SPDR, incl. XLRE, XLC)"] = groups.pop("US sectors") + ["XLRE", "XLC"]
    groups["Industries"] = data.SECTORS.filter(pl.col("group") == "Industries")["ticker"].to_list()
    groups["All US (47 + 24)"] = US + data.SECTORS["ticker"].to_list()
    for g, tks in groups.items():
        p, per = pool_markets(tks)
        out["groups"][g] = p
        out["funds"].update(per)
        pos = sum(1 for s in per.values() if s.get("edge", -1) > 0)
        print(f"  {g}: {p.get('n', 0)} trades, edge {p.get('edge', 0):+.2%}, t(week) {p.get('t_week', 0):.2f}, "
              f"t(day) {p.get('t_day', 0):.2f}; {pos} of {len(per)} funds positive")
    print("  each fund (edge, t): " + "; ".join(f"{k} {v.get('edge', 0):+.2%} {v.get('t', 0):.1f}"
                                              for k, v in out["funds"].items()))
    return out


def crowding():
    tks = US + data.SECTORS["ticker"].to_list()
    days = {}
    for tk in tks:
        a = arr(tk)
        for i, j in kept(from_(eng.trades(a["close"], trend_on(a)), a, AFTER), a):
            for x in a["date"][i + 1:j + 2]:
                days[x] = days.get(x, 0) + 1
    v = np.array(list(days.values()))
    out = {"median_open": float(np.median(v)), "p90_open": float(np.percentile(v, 90)), "max_open": int(v.max()),
           "funds": len(tks)}
    print(f"  positions open at once across {len(tks)} US funds: median {out['median_open']:.0f}, "
          f"90th pct {out['p90_open']:.0f}, max {out['max_open']}")
    a = arr("SPY")
    t = kept(from_(eng.trades(a["close"], trend_on(a)), a, AFTER), a)
    yrs = (len(a["close"]) - int(np.argmax(dates(a) >= d64(AFTER)))) / 252
    dv = np.median(a["volume"][dates(a) >= d64(AFTER)] * a["close"][dates(a) >= d64(AFTER)])
    out |= {"spy_trades_a_year": len(t) / yrs, "spy_median_dollar_volume": float(dv)}
    print(f"  SPY: {len(t) / yrs:.1f} trades a year; median daily dollar volume ${dv / 1e9:.0f}bn")
    return out


def bootstrap():
    a = arr("SPY")
    tr = trend_on(a)
    t = kept(from_(eng.trades(a["close"], tr), a, AFTER), a)
    s = stats(a, tr, t, cost("SPY"))
    ex = eng.returns(t, a, "next_open", cost("SPY")) - s["base"]
    n, blk = len(ex), 5
    means = []
    for _ in range(10_000):
        starts = RNG.integers(0, n - blk + 1, n // blk + 1)
        means.append(np.concatenate([ex[k:k + blk] for k in starts])[:n].mean())
    lo, hi = np.percentile(means, [2.5, 97.5])
    print(f"  Line 1 block bootstrap (blocks of 5 trades): edge {ex.mean():+.2%}, 95% range {lo:+.2%} to {hi:+.2%}, "
          f"share <= 0: {np.mean(np.array(means) <= 0):.1%}")
    return {"edge": float(ex.mean()), "lo": float(lo), "hi": float(hi), "share_le_0": float(np.mean(np.array(means) <= 0))}


# ---------------------------------------------------------------- hold length taken out (review, 2026-12-15)
def per_bar(tickers, exit_fn=None, n=7, lo=AFTER, hi=None, fill="next_open", c=None):
    """Summed excess return (each trade against its market's baseline) over the summed bars held: an edge per bar
    in the market, so a rule that only holds longer does not look better."""
    ex, bars = 0.0, 0
    for tk in tickers:
        a = arr(tk)
        tr = trend_on(a)
        t = kept(from_(trades_with(a, tr, exit_fn, n), a, lo, hi), a, fill)
        cc = cost(tk) if c is None else c
        s = stats(a, tr, t, cc, lo, hi, fill=fill)
        if "edge" not in s:
            continue
        ex += float((eng.returns(t, a, fill, cc) - s["base"]).sum())
        bars += sum(j - i for i, j in t)
    return ex / bars if bars else float("nan")


def hold_neutral():
    out = {"exits": {}, "n": {}}
    print("  edge per bar held (bp), SPY / US 47 / EU 8 (book exit first):")
    for fam, ex in exit_families().items():
        for name, fn in ex.items():
            if fam == "15c time" and not name.startswith("book") and name not in ("fixed 5 days", "fixed 10 days"):
                continue
            r = {k: per_bar(v, fn) for k, v in (("spy", ["SPY"]), ("us47", US), ("eu8", data.EU_UK))}
            out["exits"][name] = r
            print(f"    {name:40} {r['spy'] * 1e4:+.1f} / {r['us47'] * 1e4:+.1f} / {r['eu8'] * 1e4:+.1f}")
    a = arr("SPY")
    tr = trend_on(a)
    for n in range(2, 41):
        out["n"][n] = {"book_years": per_bar(["SPY"], None, n, "1993-01-01", AFTER, "close", 0.0),
                       "after": per_bar(["SPY"], None, n)}
    eb = np.array([out["n"][n]["book_years"] for n in range(2, 41)])
    ea = np.array([out["n"][n]["after"] for n in range(2, 41)])
    tb = np.array([stats(a, tr, from_(eng.trades(a["close"], tr, n, n), a, "1993-01-01", AFTER), 0.0, "1993-01-01",
                         AFTER, fill="close").get("t", np.nan) for n in range(2, 41)])
    rk = lambda x: np.argsort(np.argsort(-x))
    out["rank_7_per_bar_book_years"] = int(rk(eb)[5]) + 1
    out["rank_7_t_book_years"] = int(rk(tb)[5]) + 1
    out["rank_corr_per_bar"] = float(np.corrcoef(rk(eb), rk(ea))[0, 1])
    print(f"  N=2..40 per bar held: in 1993-2007 N=7 ranks {out['rank_7_per_bar_book_years']} of 39 "
          f"(by t: {out['rank_7_t_book_years']}); rank correlation 1993-2007 vs 2008 on {out['rank_corr_per_bar']:+.2f}")
    print("    per bar, 1993-2007 (bp): " + " ".join(f"{n}:{out['n'][n]['book_years'] * 1e4:+.1f}" for n in range(2, 16)))
    print("    per bar, 2008 on (bp):   " + " ".join(f"{n}:{out['n'][n]['after'] * 1e4:+.1f}" for n in range(2, 16)))
    return out


def autocorr():
    """Day-to-day autocorrelation of the S&P 500's log returns, by decade (Line 2's reading)."""
    sp = data.sp500()
    lr = np.diff(np.log(sp["close"].to_numpy()))
    yr = sp["date"].dt.year().to_numpy()[1:]
    out = {}
    for y in range(1930, 2030, 10):
        x = lr[(yr >= y) & (yr < y + 10)]
        out[f"{y}s"] = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    print("  S&P 500 day-to-day autocorrelation by decade: " + " ".join(f"{k} {v:+.2f}" for k, v in out.items()))
    return out


def main(live):
    out = {"made": str(date.today())}
    print("Act 3 (rest). Fills")
    a = arr("SPY")
    tr = trend_on(a)
    t = from_(eng.trades(a["close"], tr), a, AFTER)
    fills = {}
    for f in ("close", "next_open", "worst"):
        net = eng.returns(kept(t, a, f), a, f, cost("SPY"))
        fills[f] = float(net.mean())
    s = stats(a, tr, t, 0.0)
    fills["break_even_cost_a_side"] = s["edge"] / 2
    out["fills"] = fills
    print(f"  SPY 2008 on, mean a trade after 0.05% a side: close {fills['close']:+.2%}, next open "
          f"{fills['next_open']:+.2%}, worst fills {fills['worst']:+.2%}; edge before costs {s['edge']:+.2%}, "
          f"so the break-even cost is {fills['break_even_cost_a_side']:.2%} a side")
    out["bootstrap"] = bootstrap()
    print("Act 4. Is it really this signal?")
    out["random_entries"] = random_entries()
    out["i041"] = i041_overlap()
    out["trend"] = trend_variants()
    out["calendar_overnight"] = calendar_and_overnight()
    out["luck_risk"] = luck_and_risk()
    print("Act 5. Robust, or one lucky setting?")
    out["n_grid"] = n_grid()
    out["exits"] = exits(US, data.EU_UK)
    out["decay"] = decay()
    print("Act 6. Does the why hold?")
    out["why"] = the_why()
    print("Act 7. Does it travel?")
    out["travel"] = travel()
    print("Act 8. Would I trade it?")
    out["crowding"] = crowding()
    print("Review additions: hold length taken out, and Line 2's autocorrelation")
    out["hold_neutral"] = hold_neutral()
    out["autocorr"] = autocorr()
    if live:
        (HERE / "battery.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
        print("wrote battery.json")


if __name__ == "__main__":
    main("--live" in sys.argv)
