"""Does the C library choose what Python chooses? Calls rtdll.dll the way RealTest does, without RealTest.

    C:\\Python311\\python.exe check_rt.py      # every setting below, every signal; writes nothing

Build first: build.cmd "the RealTest folder". For each setting, the library's weight and its extra outputs are
compared with rules.schedule on the same closes, signal by signal. Exit code 1 if any weight differs by more than
TOLERANCE, or the library sends back an error code.
"""
import ctypes
import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "tools")]
import rules  # noqa: E402
from data import wide  # noqa: E402

LIBRARY = HERE / "rtdll.dll"
TOLERANCE = 1e-4          # Python's minimum variance is an iterative solver; the library's is exact
OUTPUTS = ["aaa_rank", "aaa_mom", "aaa_vol", "aaa_pick", "aaa_port_vol", "aaa_invested", "aaa_held", "aaa_signal"]
METHODS = {"min_variance": 1, "mva": 2, "inverse_vol": 3, "equal": 4, "vol_sized": 5}
# name: (top_n, mom_days, cov_days, vol_days, mean_age, weigher, vol_target, every)
SETTINGS = {"the book's (35.7)": (5, 126, 60, 0, 0, "min_variance", 0, 0),
            "Varadi's MVA, 20 days": (5, 126, 20, 0, 0, "mva", 0, 0),
            "6-month correlations, 60-day vol": (5, 126, 126, 60, 0, "min_variance", 0, 0),
            "decay-weighted, average age 20": (5, 126, 126, 0, 20, "min_variance", 0, 0),
            "Varadi 2012: 120 / 20": (5, 120, 20, 0, 0, "min_variance", 0, 0),
            "all ten, 1% a day (35.3)": (10, 126, 60, 0, 0, "vol_sized", 0, 0),
            "top 5 inverse vol": (5, 126, 60, 0, 0, "inverse_vol", 0, 0),
            "top 5 equal (35.5)": (5, 126, 60, 0, 0, "equal", 0, 0),
            "weekly, 8% cap": (5, 126, 60, 0, 0, "min_variance", 0.08, 1),
            "top 3": (3, 126, 60, 0, 0, "min_variance", 0, 0)}


class Bar(ctypes.Structure):
    _fields_ = [("date", ctypes.c_int), ("time", ctypes.c_int)] + [
        (name, ctypes.c_double) for name in ("open", "high", "low", "close", "volume", "extra", "split")]


class Item(ctypes.Structure):
    _fields_ = [("values", ctypes.POINTER(ctypes.c_double)), ("name", ctypes.c_char * 64), ("kind", ctypes.c_int)]


class Call(ctypes.Structure):
    _fields_ = [("bars", ctypes.POINTER(Bar)), ("values", ctypes.POINTER(ctypes.c_double)),
                ("args", ctypes.POINTER(ctypes.c_double)), ("arg_count", ctypes.c_int), ("bar_count", ctypes.c_int),
                ("strings", ctypes.POINTER(ctypes.c_char_p)), ("items", ctypes.POINTER(Item)),
                ("item_count", ctypes.c_int)]


def call_library(library, dates, prices, fund, args):
    """One symbol's call: returns its weight column and its extra outputs, as RealTest would hold them."""
    count = len(dates)
    bars = (Bar * count)()
    for n, day in enumerate(dates):
        bars[n].date = day.year * 10000 + day.month * 100 + day.day
        bars[n].split = 1.0
    columns = {f"px_{i + 1}": np.ascontiguousarray(prices[:, i], dtype=np.float64) for i in range(prices.shape[1])}
    columns["slot"] = np.full(count, fund + 1.0)
    columns.update({name: np.full(count, np.nan) for name in OUTPUTS})
    items = (Item * len(columns))()
    for it, (name, column) in zip(items, columns.items()):
        it.values = column.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
        it.name = name.encode()
    out = np.full(count, np.nan)
    strings = (ctypes.c_char_p * (1 + len(args)))(b"aaa", *([None] * len(args)))
    numbers = (ctypes.c_double * (1 + len(args)))(0.0, *args)
    call = Call(bars, out.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), numbers, 1 + len(args), count,
                strings, items, len(columns))
    library.DllDataCalc(ctypes.byref(call))
    return out, {name: columns[name] for name in OUTPUTS}


def compare(library, closes, name, setting):
    top_n, mom, cov, vol_days, age, weigher, target, every = setting
    names, dates = rules.assets(closes), closes["date"].to_list()
    prices = closes.select(names).to_numpy()
    args = [top_n, mom, cov, vol_days, age, METHODS[weigher], target, every, 0.01]
    got = {f: call_library(library, dates, prices, f, args) for f in range(len(names))}
    signals = [dates[b - 1] for b in range(1, len(dates)) if got[0][1]["aaa_signal"][b] == 1]
    want = rules.schedule(closes, top_n, mom, cov, weigher, dates=signals, vol_target=target or None,
                          vol_days=vol_days or None, mean_age=age or None)
    worst, bad = 0.0, []
    for d in signals:
        b = dates.index(d) + 1
        lib = np.array([got[f][0][b] for f in range(len(names))])
        py = np.array([want[d].get(a, 0.0) for a in names])
        gap = float(np.abs(lib - py).max())
        picked = {a for a, f in zip(names, range(len(names))) if got[f][1]["aaa_pick"][b] == 1}
        if gap > TOLERANCE or picked != set(want[d]):
            bad.append((d, gap))
        worst = max(worst, gap)
    errors = any((got[f][0] < 0).any() for f in got)
    print(f"{name:34} {len(signals):4} signals, largest weight gap {worst:.2e}, "
          f"{len(bad)} differ{'; ERROR CODE' if errors else ''}" + (f"  first: {bad[:3]}" if bad else ""))
    return not bad and not errors and len(signals) > 0


def main():
    library = ctypes.CDLL(str(LIBRARY))
    closes = wide(pl.read_csv(HERE.parent / "markets.csv"))
    ok = [compare(library, closes, name, s) for name, s in SETTINGS.items()]
    print(f"{sum(ok)} of {len(ok)} settings agree")
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
