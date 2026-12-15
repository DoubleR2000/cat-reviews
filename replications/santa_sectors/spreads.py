"""I-063 sectors: year-to-date ranks and the spreads between groups of series (PLAN.md, "The measure").

Windows are one row per series-year with `market`, `year`, `entry`, `edge` (and `ytd` once added).
"""
import polars as pl


def with_ytd(d, w):
    """Add each window's year-to-date return: the entry close over the last close of the previous year, minus 1.
    Only prices up to the entry are read. A window with no previous-year close gets null."""
    d = d.sort("date")
    rows = []
    for year, entry in zip(w["year"].to_list(), w["entry"].to_list()):
        before = d.filter(pl.col("date").dt.year() < year)
        at = d.filter(pl.col("date") == entry)
        rows.append(at["close"][0] / before["close"][-1] - 1 if before.height and at.height else None)
    return w.with_columns(ytd=pl.Series(rows, dtype=pl.Float64))


def rank_spread(w, n):
    """Per year: mean edge of the n lowest year-to-date series minus the mean edge of the n highest."""
    out = []
    for year, g in w.drop_nulls("ytd").group_by("year"):
        if g.height < 2 * n:
            continue
        g = g.sort("ytd")
        losers, winners = g.head(n), g.tail(n)
        out.append({"year": year[0], "spread": losers["edge"].mean() - winners["edge"].mean(),
                    "losers": ",".join(losers["market"]), "winners": ",".join(winners["market"])})
    return pl.DataFrame(out).sort("year") if out else pl.DataFrame()


def group_spread(w, group_a, group_b):
    """Per year: mean edge of group A minus mean edge of group B, in years where both have a series."""
    a = w.filter(pl.col("market").is_in(group_a)).group_by("year").agg(a=pl.col("edge").mean())
    b = w.filter(pl.col("market").is_in(group_b)).group_by("year").agg(b=pl.col("edge").mean())
    return a.join(b, on="year").select("year", spread=pl.col("a") - pl.col("b")).sort("year")
