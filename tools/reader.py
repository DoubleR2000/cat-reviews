"""What every study's your_prices.py shares: reading a reader's price files, and checking RealTest lists the same trades.

A study supplies its rule: a frame of trades with `market`, `entry`, `exit`, `ret` (gross), and `rule` when it has
several, named as the strategies in its rt/your_prices.rts.
"""
import argparse
import math
import re
import sys
from datetime import date
from pathlib import Path

import polars as pl

DATA = Path(__file__).resolve().parents[1] / "data"
MY_PRICES, MY_FUNDS = DATA / "my_prices", DATA / "my_funds"
MADE_UP = "MADE_UP"                              # the example files' names start with this
PRICES = ("open", "high", "low", "close")
DATE_FORMATS = {"YMD": ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"), "DMY": ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"),
                "MDY": ("%m/%d/%Y", "%m-%d-%Y", "%m.%d.%Y")}
OUTSIDE_THE_BAR = 0.01                           # a close this far beyond its high or low: columns on different bases
RETURN_TOLERANCE = 1e-4                          # RealTest prints prices to 2 or 4 decimals
CENT = 0.01
FIRST_DATE = date(1900, 1, 1)                    # where the RealTest scripts start
LONG_GAP = 10                                    # calendar days without a price: longer than nearly every holiday
SAME_BASIS = 0.03                                # opens leaning further than this from their closes: another basis
ODD_DAYS = 0.02                                  # share of days with a price outside the bar that a good file may have
NEVER_ODD = 0.20                                 # ... but no price this far outside
STILL_OPEN = ("end of test", "end of data")      # why RealTest closed a trade that no rule had closed


class BadPrices(Exception):
    """A price file or trade list a script can't use, with what to change."""


def _parsed_date(order):
    return pl.coalesce([pl.col("date").str.to_date(f, strict=False) for f in DATE_FORMATS[order]])


def read_prices(path, order="YMD", needed=("close",)):
    """`date` and the prices the file holds (at least `needed`), oldest first."""
    header = path.read_text(encoding="utf-8-sig", errors="replace").split("\n", 1)[0]
    raw = pl.read_csv(path, separator=";" if ";" in header else ",", infer_schema_length=0, encoding="utf8-lossy",
                      truncate_ragged_lines=True)
    names = {c.strip().strip("\ufeff").lower(): c for c in raw.columns}
    missing = [c for c in ("date", *needed) if c not in names]
    if missing:
        raise BadPrices(f"{path.name}: no {' or '.join(missing)} column. Its columns are: {', '.join(raw.columns)}")
    kept = [c for c in PRICES if c in names]
    _mention_adjusted_close(path.name, raw, names)
    text = raw.select(date=pl.col(names["date"]).str.strip_chars().str.slice(0, 10),
                      **{c: pl.col(names[c]).str.strip_chars() for c in kept})
    blank = {c: pl.col(c).fill_null("").str.to_lowercase().is_in(["", "null", "nan"]) for c in needed}
    text = text.filter(pl.col("date").fill_null("") != "")
    no_close = text.filter(blank["close"])
    if no_close.height:
        first = no_close.select(_parsed_date(order)).to_series().min()
        print(f"{path.name}: rows left out for having no close: {no_close.height}, the first on {first}. "
              "If the market was open that day, the trades around it are wrong.")
    text = text.filter(~blank["close"])
    d = text.select(date=_parsed_date(order),
                    **{c: pl.col(c).cast(pl.Float64, strict=False) for c in kept})
    d = d.with_columns(date=pl.when(pl.col("date").dt.year() > 99).then(pl.col("date")))    # a year 0025 is a 2025 misread
    early = d["date"].fill_null(FIRST_DATE) < FIRST_DATE
    if early.any():
        print(f"{path.name}: {early.sum()} rows before {FIRST_DATE} are left out, as in RealTest: the last is {d.filter(early)['date'].max()}.")
        d, text = d.filter(~early), text.filter(~early)
    for c in needed:
        holes = text.filter(blank[c])
        if holes.height:
            raise BadPrices(f"{path.name}: no {c} on {holes['date'][0]}, though there is a close. Fill it in or delete the row")
    for column in ("date", *needed):
        bad = text.filter(d[column].is_null())
        if bad.height:
            hint = f" as {order}; try --dates DMY or --dates MDY" if column == "date" else " as a number"
            raise BadPrices(f"{path.name}: can't read the {column} {bad[column][0]!r}{hint}")
    d = d.sort("date")
    _refuse_impossible(path.name, d, needed)
    return d


def _refuse_impossible(name, d, needed):
    if d.is_empty():
        raise BadPrices(f"{name}: no prices in it")
    if d["date"].is_duplicated().any():
        raise BadPrices(f"{name}: {d.filter(pl.col('date').is_duplicated())['date'][0]} appears twice")
    for c in needed:
        if (d[c] <= 0).any():
            raise BadPrices(f"{name}: a price of zero or less ({c}) on {d.filter(pl.col(c) <= 0)['date'][0]}")
    _refuse_two_bases(name, d, needed)


def _refuse_two_bases(name, d, needed):
    """Columns adjusted differently: many days outside the bar, or opens that lean one way from their closes.

    A volatile market's opens are far from its closes too, but on both sides.
    """
    same_way = "Open, high, low and close must all be adjusted the same way"
    if {"high", "low"} <= set(d.columns) and len(needed) > 1:
        for c in (c for c in needed if c in ("open", "close")):
            out = d.filter((pl.col(c) > pl.col("high") * (1 + OUTSIDE_THE_BAR)) | (pl.col(c) < pl.col("low") * (1 - OUTSIDE_THE_BAR)))
            furthest = max((out[c] / out["high"] - 1).max() or 0, (1 - out[c] / out["low"]).max() or 0)
            if out.height > ODD_DAYS * d.height or furthest > NEVER_ODD:
                raise BadPrices(f"{name}: the {c} is outside the day's high and low on {out['date'][0]} and {out.height - 1} other days. {same_way}")
            if out.height:
                print(f"{name}: the {c} is outside the day's high and low on {out['date'][0]}"
                      + (f" and {out.height - 1} other days" if out.height > 1 else "") + ". Check it.")
    if "open" in needed:
        lean = d["open"] / d["close"] - 1
        for part in (lean, lean.head(250)):                  # an adjusted column has drifted furthest in the oldest year
            if abs(part.median()) > SAME_BASIS + 0.15 / math.sqrt(len(part)):
                raise BadPrices(f"{name}: the opens are mostly {part.median():+.0%} from the closes. {same_way}")


def _mention_adjusted_close(name, raw, names):
    """Python uses Close, and RealTest an adjusted close as well: say so when the file holds one that differs."""
    adjusted = next((c for n, c in names.items() if re.sub(r"[\s_]", "", n) in ("adjclose", "adjustedclose")), None)
    if not adjusted:
        return
    close, adj = (pl.col(c).str.strip_chars().cast(pl.Float64, strict=False) for c in (names["close"], adjusted))
    if raw.select(((adj / close - 1).abs() > OUTSIDE_THE_BAR).any()).item():
        print(f"{name}: this script uses the Close column and leaves {adjusted} out, so dividends are not counted. RealTest "
              "may use it, and then the two differ. INSTALL.md, section 4, says what to do.")


def _mention_gaps(market, d):
    gap = d.with_columns(before=pl.col("date").shift(1)).filter((pl.col("date") - pl.col("before")).dt.total_days() > LONG_GAP)
    if gap.height:
        longest = gap.sort(pl.col("date") - pl.col("before"))[-1].row(0, named=True)
        print(f"{market}: no prices between {longest['before']} and {longest['date']}"
              + (f", nor in {gap.height - 1} other stretches of over {LONG_GAP} days" if gap.height > 1 else "")
              + ". If the market was open, the trades around it are wrong.")


def symbol(stem):
    """RealTest's name for a file's market: spaces, brackets and commas become an underscore."""
    return re.sub(r"[\s(),_]+", "_", stem)


def read_markets(files, order, needed):
    markets = {}
    for f in files:
        name = symbol(f.stem)
        if name.upper() in (m.upper() for m in markets):
            raise BadPrices(f"two files for {name}: keep one of them")
        markets[name] = read_prices(f, order, needed)
        _mention_gaps(name, markets[name])
    return markets


def percent(text):
    value = float(text)
    if not (math.isfinite(value) and value >= 0):
        raise ValueError(text)
    return value


def price_files(paths):
    files = []
    for p in map(Path, paths):
        if not p.exists():
            raise BadPrices(f"{p}: no such file or folder")
        files += sorted(p.glob("*.csv")) if p.is_dir() else [p]
    if not files:
        raise BadPrices(f"no .csv file in {', '.join(map(str, paths))}")
    yours = [f for f in files if not f.name.startswith(MADE_UP)]
    if yours and len(yours) < len(files):
        print("The MADE_UP files are left out, now that yours are here. Move them out: RealTest would trade them.\n")
        return yours
    return files


def parser(description, folder=MY_PRICES, cost=0.10):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("prices", nargs="*", default=[str(folder)],
                   help=f"CSV files, or a folder of them (default data/{folder.name})")
    p.add_argument("--cost", type=percent, default=cost, help=f"round-trip cost in %% (default {cost:.2f})")
    p.add_argument("--dates", choices=sorted(DATE_FORMATS), default="YMD", help="order of the dates in your files")
    p.add_argument("--compare", help="RealTest's trade list, to check both engines agree")
    return p


def run(body, options, argv=None, needed=("close",)):
    """Read the markets, then `body(options, markets)`; its exit code, or 2 and a plain sentence when it can't go on."""
    a = options.parse_args(argv)
    try:
        markets = read_markets(price_files(a.prices), a.dates, needed)
        if a.compare and not Path(a.compare).exists():
            raise BadPrices(f"{a.compare}: no such file. Import and test rt/your_prices.rts in RealTest first")
        if any(m.startswith(MADE_UP) for m in markets):
            print("The MADE_UP prices only check your install. Their results mean nothing.\n")
        return body(a, markets)
    except (BadPrices, pl.exceptions.PolarsError) as e:
        print(f"Stopped. {e}", file=sys.stderr)
        return 2


def realtest_trades(path):
    """RealTest's closed trades, with a short's return as the short earned it; one still open on the last bar is left out."""
    rt = pl.read_csv(path, infer_schema_length=0)
    if not {"Symbol", "DateIn", "PriceIn", "DateOut", "PriceOut", "Reason"} <= set(rt.columns):
        raise BadPrices(f"{path}: not a RealTest trade list")
    rule = pl.col("Strategy") if "Strategy" in rt.columns else pl.lit("")
    short = pl.col("Side") == "Short" if "Side" in rt.columns else pl.lit(False)
    return rt.filter(~pl.col("Reason").is_in(STILL_OPEN)).select(
        rule=rule, short=short, market=pl.col("Symbol").str.to_uppercase(), entry=pl.col("DateIn").str.to_date(),
        rt_exit=pl.col("DateOut").str.to_date(), price_in=pl.col("PriceIn").cast(pl.Float64),
        price_out=pl.col("PriceOut").cast(pl.Float64)).with_columns(
        rt_ret=(pl.col("price_out") / pl.col("price_in") - 1) * pl.when("short").then(-1).otherwise(1)).drop("short")


def differences(trades, rt):
    """What differs between Python's trades and RealTest's, as printable lines."""
    keys = ["rule", "market", "entry"] if "rule" in trades.columns else ["market", "entry"]
    ours = trades.with_columns(pl.col("market").str.to_uppercase()).select(*keys, "exit", "ret")
    both = ours.join(rt, on=keys, how="full", coalesce=True).sort(keys)
    lines = []
    for r in both.iter_rows(named=True):
        what = " ".join(str(r[k]) for k in keys)
        if r["ret"] is None or r["price_in"] is None:
            lines.append(f"{what}: only in {'RealTest' if r['ret'] is None else 'Python'}")
        elif r["exit"] != r["rt_exit"]:
            lines.append(f"{what}: exit {r['exit']} in Python, {r['rt_exit']} in RealTest")
        else:
            rounding = CENT / r["price_in"]                    # half a cent at each end
            if abs(r["rt_ret"] - r["ret"]) > RETURN_TOLERANCE + rounding * (2 + abs(r["ret"])) / 2:
                lines.append(f"{what}: return {r['ret']:+.2%} in Python, {r['rt_ret']:+.2%} in RealTest")
    return lines


def compare(trades, rt, what="trades"):
    """Print whether both engines list the same trades; the exit code, 1 when they don't."""
    lines = differences(trades, rt)
    print(f"\nPython and RealTest: {'AGREE' if not lines else 'DISAGREE'} on {trades.height} {what}")
    for line in lines[:20]:
        print("  " + line)
    return 1 if lines else 0


def show_trades(trades):
    keys = [k for k in ("rule", "market") if k in trades.columns]
    print("".join(f"{k.capitalize():<22}" for k in keys) + f"{'Entry':<12}{'Exit':<12}{'Return':>9}")
    for r in trades.sort(*keys, "entry").iter_rows(named=True):
        print("".join(f"{r[k]:<22}" for k in keys) + f"{r['entry']!s:<12}{r['exit']!s:<12}{r['ret']:>+9.2%}")


def show_summary(trades, cost, ordinary):
    """One line per rule and market. `ordinary`: {(rule, market): what the market returned over any such stretch}."""
    keys = [k for k in ("rule", "market") if k in trades.columns]
    print("\n" + "".join(f"{k.capitalize():<22}" for k in keys)
          + f"{'Trades':>7}{'Won':>7}{'Average':>10}{'Ordinary':>10}{'Edge':>9}   (after a {cost:.2%} round trip)")
    net = trades.with_columns(net=pl.col("ret") - cost)
    for r in (net.group_by(keys).agg(n=pl.len(), won=(pl.col("net") > 0).mean(), mean=pl.col("net").mean())
              .sort(keys).iter_rows(named=True)):
        base = ordinary[tuple(r[k] for k in keys)]
        print("".join(f"{r[k]:<22}" for k in keys)
              + f"{r['n']:>7}{r['won']:>7.0%}{r['mean']:>+10.2%}{base:>+10.2%}{r['mean'] - base:>+9.2%}")
