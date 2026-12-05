"""Kenneth French's daily files: 48 value-weighted industries, market, T-bill.

Reads only the dated folder it is given; refuses to run inside the tests.
"""
import io
import os
import zipfile
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[2] / "data" / "french" / "2026-10-27"
INDUSTRIES = "48_Industry_Portfolios_daily_CSV.zip"
FACTORS = "F-F_Research_Data_Factors_daily_CSV.zip"
MISSING = (-99.99, -999.0)


def load(folder=DATA, start=19260701, end=20240331):
    """dates (int yyyymmdd), names, industry returns (T x 48, decimal, NaN = no firms),
    market return and T-bill return (decimal), aligned on the industry dates."""
    if os.environ.get("RESEARCH_TESTS"):
        raise RuntimeError("real data is never read inside the tests")
    names, ind_dates, ind = _section(Path(folder) / INDUSTRIES, "Average Value Weighted Returns -- Daily")
    _, f_dates, fac = _section(Path(folder) / FACTORS, None)
    keep = (ind_dates >= start) & (ind_dates <= end)
    factors = dict(zip(f_dates, fac))
    rows = np.array([factors[d] for d in ind_dates[keep]])
    mkt_rf, rf = rows[:, 0], rows[:, 3]
    return ind_dates[keep], names, ind[keep], mkt_rf + rf, rf


def _section(path, title):
    """The first table of the file, or the one under `title`, as (columns, dates, values/100)."""
    text = zipfile.ZipFile(path).read(zipfile.ZipFile(path).namelist()[0]).decode("latin-1")
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if (title in l if title else l.startswith(",")))
    header = lines[start + 1 if title else start].split(",")[1:]
    body = []
    for line in lines[(start + 2 if title else start + 1):]:
        if not line.strip()[:8].isdigit():
            break
        body.append(line)
    table = np.loadtxt(io.StringIO("\n".join(body)), delimiter=",")
    values = table[:, 1:]
    values[np.isin(values, MISSING)] = np.nan
    return [h.strip() for h in header], table[:, 0].astype(int), values / 100
