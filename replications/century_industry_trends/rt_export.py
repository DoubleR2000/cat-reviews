"""Write the French data as RealTest price files, so RealTest can run the same rules.

Each industry becomes a total-return index starting at 1,000 with open = high = low = close
(French gives daily returns only); a day with no firms has no bar. The T-bill becomes the
symbol TBILL, an annual rate in percent for RiskFreeRateSym. RealTest credits day t with
the previous bar's rate x calendar days since / 365.25 (measured), while French's rate is
per trading day, so each row carries the next day's rate scaled to give back exactly
French's daily rate; a 0 is floored to 1e-6
because RealTest skips a 0 and keeps the last rate (measured in 1943).
Rebuildable from the zips at any time.

    C:\\Python311\\python.exe rt_export.py          # says what it would write
    C:\\Python311\\python.exe rt_export.py --live   # writes data/rt/century_2026-10-27/
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import french  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "data" / "rt" / "century_2026-10-27"
START_LEVEL = 1000.0
RT_YEAR_DAYS = 365.25
ZERO_RATE_FLOOR = 1e-6   # annual percent
VOLUME = 1_000_000_000
LAST_DATE = 99999999   # every date in the file; the .rts EndDate picks the period


def index_rows(dates, returns):
    """(iso date, level) for each day with a return; the level compounds from START_LEVEL."""
    level, rows = START_LEVEL, []
    for d, r in zip(dates, returns):
        if np.isnan(r):
            continue
        level *= 1 + r
        rows.append((iso(d), level))
    return rows


def price_csv(rows):
    lines = ["Date,Open,High,Low,Close,Volume"]
    lines += [f"{d},{p:.8f},{p:.8f},{p:.8f},{p:.8f},{VOLUME}" for d, p in rows]
    return "\n".join(lines) + "\n"


def rate_rows(dates, rf):
    """Each row: the next day's French rate, per calendar day until then (the last row keeps its own)."""
    days = np.array([np.datetime64(iso(d)) for d in dates])
    gap = np.append(np.diff(days).astype(int), 1)
    rate_ahead = np.append(np.asarray(rf)[1:], rf[-1])
    return [(iso(d), max(r * 100 * RT_YEAR_DAYS / n, ZERO_RATE_FLOOR)) for d, r, n in zip(dates, rate_ahead, gap)]


def iso(yyyymmdd):
    s = str(int(yyyymmdd))
    return f"{s[:4]}-{s[4:6]}-{s[6:]}"


def main(argv):
    dates, names, ind, _mkt, rf = french.load(end=LAST_DATE)
    files = {f"{name}.csv": price_csv(index_rows(dates, ind[:, j])) for j, name in enumerate(names)}
    files["TBILL.csv"] = price_csv(rate_rows(dates, rf))
    if "--live" not in argv:
        print(f"Would write {len(files)} files to {OUT}. Add --live to write them.")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
    (OUT / "symbols.txt").write_text("\n".join(n.removesuffix(".csv") for n in files) + "\n", encoding="utf-8")
    print(f"Wrote {len(files)} files + symbols.txt to {OUT}.")


if __name__ == "__main__":
    main(sys.argv[1:])
