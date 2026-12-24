"""The review's charts, from the windows run.py and gold_turn/run.py wrote (data/rt/..._out, not in the repo).

    python charts.py          # prints what it would draw, writes nothing
    python charts.py --live   # writes docs/img/I-063/*.png and docs/files/I-063/trades.csv

years.png    Line 1 (judged): the pooled edge each year, 13 countries not looked at before.
decades.png  The 29 main indices seen before (reported): pooled edge by decade, US against the rest.
assets.png   Every judged market's average edge, by asset class.
gold.png     I-064: each market's edge split into gold's own move (beta x gold's edge) and what is left.
sectors.png  Sectors (reported): each US SPDR and each STOXX Europe 600 supersector alone, edge a year.
slide.png    Line 1's t with the same seven days slid to every place in the year (reports.slide), Hirsch's days marked.
sectors.csv  Every sector window (santa_sectors/run.py --live).
"""
import json
import sys
from pathlib import Path

import matplotlib
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from prices import need  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SANTA_OUT, GOLD_OUT = ROOT / "data" / "rt" / "santa_out", ROOT / "data" / "rt" / "gold_turn_out"
SECTORS_OUT = ROOT / "data" / "rt" / "santa_sectors_out"
IMG, FILES = ROOT / "docs" / "img" / "I-063", ROOT / "docs" / "files" / "I-063"
BLUE, GREY, RED, GREEN, GOLD = "#1f5fa8", "#888888", "#d63031", "#2e9e44", "#c9a227"
ROOT_NAMES = {"ZT": "US 2-year", "ZF": "US 5-year", "ZN": "US 10-year", "ZB": "US 30-year", "GG": "Bund",
              "CL": "Crude oil", "NG": "Natural gas", "RB": "Gasoline", "HO": "Heating oil", "GC": "Gold", "SI": "Silver",
              "HG": "Copper", "ZC": "Corn", "ZS": "Soybeans", "ZW": "Wheat", "LE": "Live cattle", "HE": "Lean hogs",
              "KC": "Coffee", "SB": "Sugar", "CT": "Cotton", "E6": "Euro", "J6": "Yen", "B6": "Sterling",
              "A6": "Australian dollar", "D6": "Canadian dollar", "S6": "Swiss franc"}
LINE_NAMES = {"equities": "Equities (13 countries)", "bonds": "Government bonds", "commodities": "Commodities",
              "currencies": "Currencies vs USD"}


def _style(ax, title, ylabel):
    ax.set_title(title, fontsize=11)
    ax.set_ylabel(ylabel)
    ax.axhline(0, color="black", lw=0.5)
    ax.spines[["top", "right"]].set_visible(False)


def windows():
    return pl.read_csv(need(SANTA_OUT / "windows.csv"), try_parse_dates=True)


def yearly(w):
    return (w.filter(pl.col("line") == "equities").group_by("year")
            .agg(edge=pl.col("edge").mean(), markets=pl.len()).filter(pl.col("markets") >= 5).sort("year"))


def years_chart(w, path):
    y = yearly(w)
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    ax.bar(y["year"], y["edge"] * 100, color=[GREEN if v > 0 else RED for v in y["edge"]], width=0.8)
    ax.axhline(y["edge"].mean() * 100, color=BLUE, ls="--", lw=1.2,
               label=f"average {y['edge'].mean() * 100:+.2f}% a year")
    _style(ax, f"Thirteen markets I hadn't looked at: the Santa window beat a normal week in "
               f"{(y['edge'] > 0).sum()} of {y.height} years",
           "edge, % (after 0.10% costs)")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return y


def decades_chart(path):
    sys.path.insert(0, str(HERE))
    from reports import US, decades
    from rules import yearly_edges
    w = decades()
    rows = []
    for us in (True, False):
        sub = w.filter(pl.col("us") == us)
        for dec in sorted(sub["decade"].unique().to_list()):
            y = yearly_edges(sub.filter(pl.col("decade") == dec).select("market", "year", "edge"), 1)
            if y.height >= 6 and dec >= 1950:
                rows.append({"us": us, "decade": dec, "edge": y["edge"].mean() * 100})
    d = pl.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    for us, colour, shift, label in ((True, BLUE, -2, "US (up to 5 indices)"), (False, GOLD, 2, "outside the US (up to 24 indices)")):
        s = d.filter(pl.col("us") == us)
        ax.bar(s["decade"] + shift, s["edge"], width=4, color=colour, label=label)
    ax.set_xticks(sorted(d["decade"].unique().to_list()))
    ax.set_xticklabels([f"{x}s" if x < 2020 else "2020-25" for x in sorted(d["decade"].unique().to_list())])
    _style(ax, "The US lost the Santa rally after 2010; elsewhere it shrank", "edge, % a year")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return d, US


def assets_chart(w, path):
    per = (w.group_by("line", "market").agg(edge=pl.col("edge").mean() * 100)
           .with_columns(o=pl.col("line").replace_strict(list(LINE_NAMES), list(range(4))))
           .sort(["o", "edge"], descending=[True, False])
           .with_columns(name=pl.col("market").replace(ROOT_NAMES)))
    colours = {"equities": GREEN, "bonds": BLUE, "commodities": GOLD, "currencies": GREY}
    fig, ax = plt.subplots(figsize=(9, 9), dpi=110)
    ax.barh(range(per.height), per["edge"], color=[colours[x] for x in per["line"]])
    ax.set_yticks(range(per.height))
    ax.set_yticklabels(per["name"], fontsize=8)
    ax.axvline(0, color="black", lw=0.5)
    from matplotlib.patches import Patch
    handles = [Patch(color=colour, label=LINE_NAMES[line]) for line, colour in colours.items()]
    ax.set_title("Average edge over a normal week, every judged market", fontsize=11)
    ax.set_xlabel("edge, % a year")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(handles=handles, frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return per


def gold_chart(path):
    rep = json.loads((ROOT / "replications" / "gold_turn" / "numbers.json").read_text(encoding="utf-8"))["reported"]
    names = ["GDXJ", "GDX", "PL", "PA"]
    labels = {"GDXJ": "Junior miners (GDXJ)", "GDX": "Gold miners (GDX)", "PL": "Platinum", "PA": "Palladium"}
    gold = [rep[f"{n} beyond gold"]["gold_part"] * 100 for n in names]
    rest = [rep[f"{n} beyond gold"]["rest"] * 100 for n in names]
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=110)
    y = range(len(names))
    ax.barh(y, gold, color=GOLD, label="gold's own year-end move x the market's beta to gold")
    ax.barh(y, rest, left=[g if r >= 0 else 0 for g, r in zip(gold, rest)], color=BLUE, label="what is left")
    ax.set_yticks(list(y))
    ax.set_yticklabels([labels[n] for n in names])
    ax.axvline(0, color="black", lw=0.5)
    ax.set_title("Most of the miners' year-end edge is gold's, which was already seen", fontsize=11)
    ax.set_xlabel("edge, % a year (2004 or launch to 2025)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.45, -0.18), ncol=2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return dict(zip(names, zip(gold, rest)))


def sectors_chart(path):
    rep = json.loads((ROOT / "replications" / "santa_sectors" / "numbers.json").read_text(encoding="utf-8"))["reported"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 6.5), dpi=110, gridspec_kw={"width_ratios": [11, 19]})
    for ax, key, title, colour in ((axes[0], "us_sectors", "US sector SPDRs, 1999 (or launch)-2025", BLUE),
                                   (axes[1], "eu_sectors", "STOXX Europe 600 sectors, 1992-2025", GREEN)):
        rows = sorted(rep[key], key=lambda r: r["edge"])
        ax.barh(range(len(rows)), [r["edge"] * 100 for r in rows], color=colour)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([f"{r['name']}  (t {r['t']:.1f})" for r in rows], fontsize=8)
        ax.axvline(0, color="black", lw=0.5)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("edge over a normal week, % a year")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Europe rises across every sector over the window; the US sectors barely move", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return {k: len(rep[k]) for k in ("us_sectors", "eu_sectors")}


def sectors_csv(path):
    cols = ["region", "market", "year", "entry", "exit", "ytd", "ret", "edge"]
    out = pl.read_csv(need(SECTORS_OUT / "windows.csv"), try_parse_dates=True).select(cols)
    out.rename({"ytd": "year_to_date_at_entry", "ret": "return_before_costs", "edge": "edge_after_costs"}).write_csv(path)
    return out.height


def slide_chart(path, bar=2.58):
    """Each bar is Line 1's t with the window moved k trading days; k = 0 is Hirsch's window."""
    from reports import slide
    r = slide()
    turn = r.filter(pl.col("k") == 0)["t"][0]
    others, near = r.filter(pl.col("k").abs() >= 7), r.filter(pl.col("k").abs() < 7)
    fig, ax = plt.subplots(figsize=(9, 4), dpi=110)
    ax.bar(others["k"], others["t"], color=GREY, width=0.9, label="the same 7 days, elsewhere in the year")
    ax.bar(near["k"], near["t"], color="#9fc7a6", width=0.9, label="overlapping the turn of the year")
    ax.bar([0], [turn], color=GREEN, width=0.9, label=f"Hirsch's days, t {turn:.2f}")
    ax.axhline(bar, color="black", lw=0.8, ls=":")
    ax.text(122, bar + 0.1, f"the bar, t {bar}", fontsize=9, ha="right")
    _style(ax, f"The window slid to {r.height} places in the year (13 unseen markets, 1997-2025)", "t across 29 years")
    ax.set_xlabel("trading days from Hirsch's entry (− earlier in the year, + later)")
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return r.height, others.height, int((others["t"] >= turn).sum()), int((others["t"] >= bar).sum()), others["t"].max()


def trades_csv(w, path):
    g = pl.read_csv(need(GOLD_OUT / "windows.csv"), try_parse_dates=True)
    cols = ["line", "market", "year", "entry", "exit", "contract", "ret", "base", "edge"]
    out = pl.concat([w.select(cols), g.with_columns(line=pl.lit("I-064 ") + pl.col("line")).select(cols)],
                    how="diagonal_relaxed")
    out = out.rename({"ret": "return_before_costs", "base": "normal_week_same_span", "edge": "edge_after_costs"})
    out.write_csv(path)
    return out.height


def main(live=False):
    w = windows()
    print(f"would draw years.png, decades.png, assets.png, gold.png, sectors.png, slide.png and write trades.csv, sectors.csv ({w.height} santa windows)")
    if not live:
        return
    IMG.mkdir(parents=True, exist_ok=True)
    FILES.mkdir(parents=True, exist_ok=True)
    y = years_chart(w, IMG / "years.png")
    print(f"years: {y.height} years, {(y['edge'] > 0).sum()} with edge > 0, mean {y['edge'].mean() * 100:+.2f}%")
    decades_chart(IMG / "decades.png")
    assets_chart(w, IMG / "assets.png")
    print("gold:", {k: tuple(round(x, 2) for x in v) for k, v in gold_chart(IMG / "gold.png").items()})
    print(f"trades.csv: {trades_csv(w, FILES / 'trades.csv')} rows")
    print("sectors:", sectors_chart(IMG / "sectors.png"), f"sectors.csv {sectors_csv(FILES / 'sectors.csv')} rows")
    n, away, beat_turn, clear_bar, best = slide_chart(IMG / "slide.png")
    print(f"slide: {n} places, {away} not touching the turn; {beat_turn} reach Hirsch's t, {clear_bar} clear 2.58, "
          f"best elsewhere {best:.2f}")


if __name__ == "__main__":
    main(live="--live" in sys.argv)
