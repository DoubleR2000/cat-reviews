"""Double 7's on your own daily prices: the review's judged test, one line per fund.

    python your_prices.py                                    # every CSV in data/my_prices, trades from 2008 on
    python your_prices.py --from 1993-01-01 --to 2007-12-31  # other years
    python your_prices.py --cost 0.10 --dates DMY            # % a side; files with the day first
    python your_prices.py --trades                           # lists every trade
    python your_prices.py --compare rt/double_sevens_trades.csv   # checks RealTest lists the same trades

A file needs Date, Open, High, Low and Close; an Adj Close column, where there is one, puts the dividends in. Prints
only, writes nothing.
"""
import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

import engine as eng
from compare import python_trades, realtest_trades, side_by_side
from run import AFTER, dates, from_, one_line, same_length, trend_on

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from own_prices import DATE_FORMATS, BadPrices, adds_dividends, price_files, read_prices  # noqa: E402

FOLDER = ROOT / "data" / "my_prices"
FEW = eng.MIN_TRADES
ROUNDED = 1e-4                                       # RealTest prints a trade's gain to 0.01%
CENT = 0.01


def arrays(d):
    return {c: d[c].to_numpy() for c in d.columns}


def judge(a, cost, lo, hi=None):
    """The fund's trades with entry signals in [lo, hi), and their numbers against an ordinary uptrend stretch."""
    trend = trend_on(a)
    t = [(i, j) for i, j in from_(eng.trades(a["close"], trend), a, lo, hi) if j + 1 < len(a["open"])]
    if not t:
        return t, None
    net, base, hold, _ = one_line(a, trend, t, "next_open", cost, lo, hi)
    own = same_length(a, t, "next_open", cost, lo, hi)[1]
    return t, {"trades": len(t), "rose": int((net > 0).sum()), "mean": net.mean(), "hold": hold, "ordinary": base.mean(),
               "edge": net.mean() - base.mean(), "t": eng.welch_t(net, base) if len(net) > 1 else float("nan"),
               "same_length": (net - own).mean()}


def report(results):
    print(f"{'Fund':<10}{'Trades':>7}{'Rose':>6}{'Average':>9}{'Days':>6}{'Ordinary':>10}{'Edge':>8}{'t':>7}{'Same length':>13}")
    for name, r in results.items():
        if r is None:
            print(f"{name:<10}{0:>7}   no trade in these years (the rule needs 200 days of prices first)")
            continue
        print(f"{name:<10}{r['trades']:>7}{r['rose']:>6}{r['mean']:>+9.2%}{r['hold']:>6}{r['ordinary']:>+10.2%}{r['edge']:>+8.2%}"
              f"{r['t']:>7.2f}{r['same_length']:>+13.2%}" + (f"   under {FEW} trades: too few to judge" if r["trades"] < FEW else ""))
    print("\nAverage: a trade after costs. Ordinary: any uptrend stretch of the middle holding time (Days). Edge: the difference."
          "\nSame length: the edge when each trade is set against ordinary stretches exactly as long as itself.")


def note_dividends(files):
    without = [f.stem for f in files if not adds_dividends(f)]
    if without:
        print(f"\nNo Adj Close column: {', '.join(without)}. Dividends count there only if the prices already include them.")


def list_trades(name, a, t, cost):
    d = dates(a)
    for (i, j), r in zip(t, eng.returns(t, a, "next_open", cost)):
        print(f"{name:<10}{d[i + 1]}  {d[j + 1]}  {r:>+8.2%}")


def differences(name, a, rt, cost, lo, hi=None):
    """(what RealTest's trades and Python's don't share for one fund, as printable lines; how many they share). A trade
    still open when the years end is left out: RealTest's test stops there and has no exit for it."""
    inside = (pl.col("DateIn") >= str(lo)) & (pl.col("DateOut") < str(hi or date.max))
    j = side_by_side(python_trades(a, lo).filter(inside), rt.filter(inside), name).sort("DateIn")
    lines = []
    for r in j.iter_rows(named=True):
        what = f"{name} {r['DateIn']} to {r['DateOut']}"
        if r["py"] is None or r["PctGain"] is None:
            lines.append(f"{what}: only in {'RealTest' if r['py'] is None else 'Python'}")
            continue
        net, gain = r["py"] - 2 * cost, float(r["PctGain"].strip("%")) / 100
        if abs(net - gain) > ROUNDED + cost * abs(r["py"]) + CENT / r["pin"] * (2 + abs(r["py"])) / 2:
            lines.append(f"{what}: {net:+.2%} in Python, {gain:+.2%} in RealTest")
    return lines, j.height - sum("only in" in x for x in lines)


def compare(funds, path, cost, lo, hi):
    if not Path(path).exists():
        raise BadPrices(f"{path}: no such file. Import and test rt/double_sevens.rts in RealTest first")
    rt = realtest_trades(path).select("Symbol", "DateIn", "DateOut", "PctGain")
    apart = [f"{name}: only in RealTest's list" for name in sorted(set(rt["Symbol"]) - set(funds))]
    shared = 0
    for name, a in funds.items():
        lines, both = differences(name, a, rt, cost, lo, hi)
        apart, shared = apart + lines, shared + both
    if not apart and not shared:
        raise BadPrices(f"nothing to compare: neither the prices nor {path} have a trade in these years")
    print("\n" + "\n".join([*apart, f"Both engines list the same {shared} trades: AGREE" if not apart else
                            f"{shared} trades shared, {len(apart)} apart: DISAGREE"]))
    return 1 if apart else 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Double 7's on your own daily prices.")
    p.add_argument("folder", nargs="?", default=FOLDER, help="folder of CSVs, one per fund (default data/my_prices)")
    p.add_argument("--from", dest="lo", type=date.fromisoformat, default=AFTER, help="first signal day (default 2008-01-01)")
    p.add_argument("--to", dest="last", type=date.fromisoformat, help="last signal day")
    p.add_argument("--cost", type=float, default=0.05, help="cost of each side in %% (default 0.05)")
    p.add_argument("--dates", choices=sorted(DATE_FORMATS), default="YMD", help="order of the dates in your files")
    p.add_argument("--trades", action="store_true", help="list every trade")
    p.add_argument("--compare", help="RealTest's trade list, to check that both engines agree")
    o = p.parse_args(argv)
    cost, hi = o.cost / 100, o.last + timedelta(days=1) if o.last else None
    try:
        files = price_files(o.folder)
        funds = {f.stem: arrays(read_prices(f, o.dates)) for f in files}
        judged = {name: judge(a, cost, o.lo, hi) for name, a in funds.items()}
        if o.trades:
            for name, (t, _) in judged.items():
                list_trades(name, funds[name], t, cost)
        report({name: r for name, (_, r) in judged.items()})
        note_dividends(files)
        return compare(funds, o.compare, cost, o.lo, hi) if o.compare else 0
    except (BadPrices, pl.exceptions.PolarsError) as e:
        print(f"Stopped. {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
