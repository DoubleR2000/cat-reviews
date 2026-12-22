"""I-065: the ten funds' total-return bars as RealTest price files, on the days all ten traded.

    C:\\Python311\\python.exe rt_export.py          # says what it would write
    C:\\Python311\\python.exe rt_export.py --live   # writes data/rt/aaa_rt/

The bars are the same ones Python reads (data.wide: dividends added back), so the C library inside RealTest sees
exactly Python's closes, and every symbol has the same dates (the library reads fund N's close on this symbol's bar).
"""
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "tools")]
from data import wide  # noqa: E402

OUT = HERE.parents[2] / "data" / "rt" / "aaa_rt"
TICK = 0.0001                       # without it RealTest rounds every fill to the cent
VOLUME = 1_000_000_000


def bars():
    markets = pl.read_csv(HERE.parent / "markets.csv")
    fields = {f: wide(markets, field=f) for f in ("open", "high", "low", "close")}
    return markets["ticker"].to_list(), fields


def price_csv(symbol, fields):
    c = fields["close"]
    lines = ["Date,Open,High,Low,Close,Volume"]
    for i, day in enumerate(c["date"]):
        o, h, low, cl = (fields[f][symbol][i] for f in ("open", "high", "low", "close"))
        lines.append(f"{day},{o:.8f},{h:.8f},{low:.8f},{cl:.8f},{VOLUME}")
    return "\n".join(lines) + "\n"


def main(argv):
    symbols, fields = bars()
    assert all(fields[f]["date"].equals(fields["close"]["date"]) for f in fields), "fields on different dates"
    files = {f"{s}.csv": price_csv(s, fields) for s in symbols}
    if "--live" not in argv:
        print(f"Would write {len(files)} price files and symbols.csv to {OUT}. Add --live to write them.")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
    (OUT / "symbols.csv").write_text("\n".join(["Symbol,Name,Type,TickSize"] + [f"{s},{s},Stock,{TICK}"
                                                                               for s in symbols]) + "\n",
                                     encoding="utf-8")
    d = fields["close"]["date"]
    print(f"Wrote {len(files)} price files and symbols.csv to {OUT} ({d[0]} to {d[-1]}).")


if __name__ == "__main__":
    main(sys.argv[1:])
