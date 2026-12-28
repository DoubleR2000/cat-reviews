"""Prices for every review: where a series' clean history starts, and total-return prices with dividends added back.

Daily bars carry `close` (split-adjusted) and `RealClose` (as traded). Dividends are as-traded amounts, so each
is divided by the previous as-traded close. The stored files are never changed: adjusting happens here, in the run.
"""
from pathlib import Path

import polars as pl

# The folders our own scripts and RealTest write to: {folder: (study, the command that fills it)}.
RUN = "python run.py --live"
MADE_BY = {"santa_out": ("santa_rally", RUN), "santa_sectors_out": ("santa_sectors", RUN), "gold_turn_out": ("gold_turn", RUN),
           "outside_month_out": ("outside_month", RUN), "month_end_panic_out": ("month_end_panic", RUN),
           "rsi_out": ("rsi_powerzones", RUN), "rsi_2026-12-05/rt": ("rsi_powerzones", RUN),
           "century_out": ("century_industry_trends", "python rt_export.py --live"),
           "century_latest_out": ("century_industry_trends", "python rt_export.py --live"),
           "aaa_out": ("adaptive_allocation", RUN)}
FROM_REALTEST = ("rt_trades.csv", "trades.csv", "rt_stats.csv", "stats.csv", "scan.csv")


def need(path):
    """The path if it is there; otherwise stop with what is missing and how to get it."""
    path = Path(path)
    if path.exists():
        return path
    folder = path.parent.name
    study, command = MADE_BY.get(folder) or MADE_BY.get(f"{path.parent.parent.name}/{folder}") or (None, None)
    if study and path.name in FROM_REALTEST:
        how = f"RealTest writes it: see the steps for our own study in replications/{study}/README.md."
    elif study:
        how = f"Python writes it: run `{command}` in replications/{study}/."
    else:
        how = ("Prices are not included. The study's README.md lists every file it needs.\n"
               "To run a rule on your own prices, use the your_prices.py in its folder: INSTALL.md says how.")
    raise SystemExit(f"Missing file: {path.resolve()}\n{how}")


def clean_start(daily, max_gap_days=10, min_bars=225):
    """First date from which no gap exceeds `max_gap_days` calendar days and no full year has under `min_bars` bars.

    The first and last (partial) years are not judged on their bar count.
    """
    d = daily.sort("date").with_columns(gap=(pl.col("date") - pl.col("date").shift(1)).dt.total_days())
    years = d.group_by(year=pl.col("date").dt.year()).len().sort("year")
    first_year, last_year = years["year"][0], years["year"][-1]
    thin = years.filter((pl.col("len") < min_bars) & pl.col("year").is_between(first_year + 1, last_year - 1))
    start = d["date"][0]
    gaps = d.filter(pl.col("gap") > max_gap_days)
    if gaps.height:
        start = max(start, gaps["date"].max())
    if thin.height:
        after = d.filter(pl.col("date").dt.year() > thin["year"].max())
        start = max(start, after["date"][0])
    return start


def dividends_in_price_units(divs, listing_currency):
    """Dividend amounts in the listing's price unit: a GBP dividend on a pence (GBX) line is multiplied by 100."""
    other = set(divs["currency"].unique().to_list()) - {listing_currency, None}
    if listing_currency == "GBX":
        other -= {"GBP"}
    if other:
        raise ValueError(f"dividends in {sorted(other)} on a {listing_currency} line: no conversion rule")
    scale = pl.when(pl.col("currency") == "GBP").then(100.0) if listing_currency == "GBX" else pl.lit(1.0)
    if listing_currency == "GBX":
        scale = scale.otherwise(1.0)
    return divs.select("date", div=pl.col("value") * scale)


def total_return(daily, divs):
    """OHLC scaled so each day's close-to-close move includes that day's dividend; the last close is unchanged.

    divs: date, div (as-traded, in the price unit). Day return = close/prev close - 1 + div / prev RealClose.
    """
    by_day = divs.group_by("date").agg(pl.col("div").sum())
    d = daily.sort("date").join(by_day, on="date", how="left").with_columns(pl.col("div").fill_null(0.0))
    ret = (pl.col("close") / pl.col("close").shift(1) - 1 + pl.col("div") / pl.col("RealClose").shift(1)).fill_null(0.0)
    d = d.with_columns(index=(1 + ret).cum_prod())
    d = d.with_columns(factor=pl.col("index") / pl.col("index").last() * pl.col("close").last() / pl.col("close"))
    return d.with_columns([pl.col(c) * pl.col("factor") for c in ("open", "high", "low", "close")]).drop("div", "index", "factor")
