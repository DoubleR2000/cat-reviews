"""The experiments behind the two lessons on t: docs/learn/quant/t-value.md and docs/learn/quant/t-traps.md.

Each one builds strategies where we set the truth, then asks what t says about them. Seeded, so anyone re-running gets the
same numbers. Prints each result; --live also writes numbers.json, which the pages quote,
and the made-up returns.csv. README.md here has the set-up.

    python sims.py          # prints
    python sims.py --live   # also writes numbers.json and returns.csv
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import bar  # noqa: E402

SEED = 2026
DAYS, MONTHS = 252, 12                          # trading days and months in a year
NINE = (3, -1, 3, -1, 1, 3, -1, 3, -1)          # the nine trades worked by hand, in %
OUR_BAR = bar.tradeable_t(12)                   # the site's own pass mark at its twelfth test, 2.64


def t_of(x, axis=-1):
    """Average ÷ (scatter ÷ root of how many)."""
    return x.mean(axis) / (x.std(axis, ddof=1) / np.sqrt(x.shape[axis]))


# ── page 2: Meet Mister t ─────────────────────────────────────────────────

def worthless_lines(lines=1000, years=10, scatter=0.10, made=0.05):
    """Strategies that make nothing on average. How many still made `made` a year or more?"""
    monthly = np.random.default_rng(SEED).normal(0, scatter / np.sqrt(MONTHS), (lines, years * MONTHS))
    yearly = monthly.mean(axis=1) * MONTHS
    money = 10_000 * np.prod(1 + monthly, axis=1)
    return {"lines": lines, "as_good": int((yearly >= made).sum()), "best_money": float(money.max()),
            "theory": float(stats.norm.sf(made / (scatter / np.sqrt(years))))}


def nine_trades(trades=NINE):
    """The sum done by hand on the page. `chance`: how often nine worthless trades reach that t."""
    x = np.array(trades, float)
    t = t_of(x)
    return {"average": float(x.mean()), "scatter": float(x.std(ddof=1)), "swing": float(x.std(ddof=1) / np.sqrt(len(x))),
            "t": float(t), "chance": float(stats.t.sf(t, len(x) - 1)), "chance_many": float(stats.norm.sf(t))}


def nine_worthless(runs=100_000, trades=9, scatter=2.0):
    """Nine worthless trades made up again and again. How often is their average within luck's usual swing of zero, and t >= 1.5?"""
    x = np.random.default_rng(SEED).normal(0, scatter, (runs, trades))
    return {"runs": runs, "within_swing": int((abs(x.mean(axis=1)) <= scatter / np.sqrt(trades)).sum()), "t_1_5": int((t_of(x) >= 1.5).sum())}


def sqrt_n(scatter=0.03, sizes=(5, 20, 80, 320), draws=4000):
    """How far the average of n worthless trades usually lands from zero, next to scatter ÷ √n."""
    rng = np.random.default_rng(SEED)
    return {"scatter": scatter, "swing": {str(n): float(rng.normal(0, scatter, (draws, n)).mean(axis=1).std()) for n in sizes},
            "formula": {str(n): scatter / n ** 0.5 for n in sizes}}


def levels(runs=100_000, months=120, at=(1, 2, 3, 4)):
    """How often a worthless strategy reaches each t: ten years of months thrown `runs` times, and the bell curve."""
    rng = np.random.default_rng(SEED)
    ts = np.concatenate([t_of(rng.normal(0, 1, (runs // 10, months))) for _ in range(10)])
    return {"runs": runs, "thrown": {str(t): int((ts >= t).sum()) for t in at},
            "theory": {str(t): float(stats.norm.sf(t)) for t in at}}


def sharpe_years(sharpe=0.5, t=2.0, runs=4000):
    """A real strategy of this Sharpe needs (t ÷ Sharpe)² years for its typical t to be `t`. How often does it get there?"""
    years = (t / sharpe) ** 2
    r = np.random.default_rng(SEED).normal(sharpe / np.sqrt(MONTHS), 1, (runs, round(MONTHS * years)))
    return {"sharpe": sharpe, "years": years, "reached": int((t_of(r) >= t).sum()), "runs": runs}


def example_returns(years=10, average=0.05, scatter=0.10, cash=0.02):
    """The made-up file returns.csv: ten years of days with exactly this yearly average, above cash, and this scatter."""
    z = np.random.default_rng(SEED).normal(size=years * DAYS)
    z = (z - z.mean()) / z.std(ddof=1)
    return average / DAYS + z * scatter / np.sqrt(DAYS), cash / DAYS


def one_clock():
    """The same ten years read as days and as months of 21 days: more rows, not more proof."""
    days, _ = example_returns()
    months = days.reshape(-1, DAYS // MONTHS).sum(axis=1)
    return {"days": len(days), "t_days": float(t_of(days)), "months": len(months), "t_months": float(t_of(months))}


def write_example(path):
    excess, cash = example_returns()
    first = np.busday_offset("2016-01-04", np.arange(len(excess)))
    rows = [f"{d},{r + cash:.8f},{cash:.8f}" for d, r in zip(first, excess)]
    path.write_text("date,return,cash\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")


# ── page 3: When Mister t gets it wrong ───────────────────────────────────

def fat_tails(runs=20_000, trades=80, df=3):
    """Worthless trades with more extreme results on both sides, equally. How often is t >= 2?"""
    rng = np.random.default_rng(SEED)
    return {"bell": float((t_of(rng.normal(0, 1, (runs, trades))) >= 2).mean()),
            "fat": float((t_of(rng.standard_t(df, (runs, trades))) >= 2).mean())}


def crash_seller(runs=10_000, months=60, premium=0.01, noise=0.01, crash=-0.35, p=0.03):
    """About +1% a month, and 3 months in 100 a loss of 35%. On average it loses money."""
    rng = np.random.default_rng(SEED)
    r = rng.normal(premium, noise, (runs, months))
    hit = rng.random((runs, months)) < p
    r[hit] = crash
    ts, quiet = t_of(r), ~hit.any(axis=1)
    return {"true_mean": (1 - p) * premium + p * crash, "passed": int((ts >= 2).sum()), "runs": runs, "quiet": int(quiet.sum()),
            "no_crash": (1 - p) ** months, "passed_with_crash": int(((ts >= 2) & ~quiet).sum()), "median_t_quiet": float(np.median(ts[quiet])),
            "best_t_with_crash": float(ts[~quiet].max())}


def daily_crash(runs=10_000, years=6, crash=0.20, every=5, noise=0.003):
    """Six years of days and an average of exactly zero: small gains, and one crash about every `every` years."""
    rng = np.random.default_rng(SEED)
    p = 1 / (every * DAYS)
    gain = p * crash / (1 - p)                  # what the quiet days must make for the average to be zero
    passed, met = 0, []
    for _ in range(10):
        r = rng.normal(gain, noise, (runs // 10, years * DAYS))
        hit = rng.random(r.shape) < p
        r[hit] = -crash
        ok = t_of(r) >= 2
        passed += int(ok.sum())
        met += [int(n) for n in hit.sum(axis=1)[ok] if n]
    return {"runs": runs, "years": years, "crash": crash, "every": every, "gain_a_day": gain, "passed": passed / runs,
            "passed_with_crash": len(met), "crashes_they_met": float(np.median(met)) if met else 0.0, "no_crash": (1 - p) ** (years * DAYS)}


def streaks(carry=0.3, runs=10_000, years=6):
    """Worthless days that each carry a share of the day before. How often is t >= 2, on the days and on months of 21 days?"""
    rng = np.random.default_rng(SEED)
    passed = monthly = 0
    for _ in range(10):
        x = rng.normal(0, 1, (runs // 10, years * DAYS))
        x[:, 0] /= np.sqrt(1 - carry ** 2)      # start as spread out as every later day
        for i in range(1, x.shape[1]):
            x[:, i] += carry * x[:, i - 1]
        passed += int((t_of(x) >= 2).sum())
        monthly += int((t_of(x.reshape(len(x), -1, DAYS // MONTHS).sum(axis=2)) >= 2).sum())
    return {"carry": carry, "runs": runs, "passed": passed / runs, "monthly": monthly / runs,
            "theory": float(stats.norm.sf(2 * np.sqrt((1 - carry) / (1 + carry))))}


def streak_grid(carries=(0.0, 0.1, 0.2, 0.3)):
    """The same worthless days with no carry, a little, and more."""
    return {str(c): {k: v for k, v in streaks(c).items() if k in ("passed", "monthly")} for c in carries}


def carry_of_example():
    """How much of a day the next one carries in returns.csv. Its days are independent, so this is near zero."""
    days, _ = example_returns()
    return {"carry": float(np.corrcoef(days[:-1], days[1:])[0, 1])}


def bad_day(loss=0.20):
    """The account of returns.csv with one more day in it: a loss of 20%."""
    days, _ = example_returns()
    x = np.append(days, -loss)
    return {"before": float(t_of(days)), "after": float(t_of(x)), "yearly_after": float(x.mean() * DAYS),
            "scatter_after": float(x.std(ddof=1) * np.sqrt(DAYS))}


def base_rate(batches=1000, ideas=1000, real=100, trades=80):
    """1,000 ideas, 100 of them real (an edge t >= 2 finds half the time). Of those that pass, how many are fake?"""
    rng = np.random.default_rng(SEED)
    df = trades - 1
    draw = lambda n, shift: (rng.normal(0, 1, (batches, n)) + shift) / np.sqrt(rng.chisquare(df, (batches, n)) / df)  # noqa: E731
    dead, alive = draw(ideas - real, 0), draw(real, 2)
    count = lambda x, level: float((x >= level).sum(axis=1).mean())  # noqa: E731
    return {"ideas": ideas, "real": real, **{name: {"level": level, "fake": count(dead, level), "real": count(alive, level)}
                                             for name, level in (("two", 2.0), ("bar", OUR_BAR))}}


def just_passed(ideas=1000, real=100, trades=80, t=2.0):
    """The same mix, but for an idea whose t is just 2 and not more: how likely is it to be worthless?"""
    dead, alive = (ideas - real) * stats.t.pdf(t, trades - 1), real * stats.nct.pdf(t, trades - 1, 2)
    return {"worthless": float(dead / (dead + alive)), "real_reaches_3": float(stats.nct.sf(3, trades - 1, 2))}


def base_rate_mixes(reals=(10, 100, 500)):
    """The same 1,000 ideas and the same t >= 2, with few, some or many real ones among them."""
    return {str(n): base_rate(real=n)["two"] for n in reals}


def tries(batches=4000, counts=(1, 10, 50, 1000)):
    """The best t among this many worthless strategies, typically, and how often it is 2 or more. `bar`: our pass mark after so many."""
    rng = np.random.default_rng(SEED)
    out = {}
    for k in counts:
        best = np.concatenate([rng.normal(0, 1, (batches // 10, k)).max(axis=1) for _ in range(10)])
        out[str(k)] = {"typical": float(np.median(best)), "passed": float((best >= 2).mean()), "bar": bar.tradeable_t(k)}
    return out


def copies(times=4):
    """The nine trades, each written down `times` times: as if four funds that move together were four separate bets."""
    return nine_trades(NINE * times)


def crash_grid(cases=((0.20, 5, 6), (0.20, 5, 20), (0.10, 1, 6), (0.05, 0.25, 6))):
    """daily_crash with (size, one every so many years, years of data) changed."""
    return [{k: v for k, v in daily_crash(crash=c, every=e, years=y).items() if k in ("crash", "every", "years", "passed", "passed_with_crash", "crashes_they_met")}
            for c, e, y in cases]


def crash_noise(noises=(0.003, 0.006, 0.01)):
    """daily_crash with ordinary days that move more. The bigger they are, the harder the tiny gain is to see."""
    return {str(n): {"passed": daily_crash(noise=n)["passed"]} for n in noises}


def costs(average=0.0005, scatter=0.01, trades=10_000, cost=0.001):
    """A tiny real profit on very many trades, before and after paying 0.05% to buy and 0.05% to sell."""
    swing = scatter / np.sqrt(trades)
    return {"before": average / swing, "after": (average - cost) / swing}


def died_halfway(runs=4000, half=200, edge=0.01, scatter=0.03):
    """An edge that worked for 200 trades and was gone for the next 200. Does t on all 400 notice?"""
    rng = np.random.default_rng(SEED)
    first, second = rng.normal(edge, scatter, (runs, half)), rng.normal(0, scatter, (runs, half))
    whole = t_of(np.concatenate([first, second], axis=1))
    alive = t_of(rng.normal(edge / 2, scatter, (runs, half)))        # an edge half as big that never died: same t on all 400
    return {"runs": runs, "passed_whole": float((whole >= 2).mean()), "median_t_whole": float(np.median(whole)),
            "median_t_first": float(np.median(t_of(first))), "median_t_second": float(np.median(t_of(second))),
            "alive_second_median": float(np.median(alive)), "alive_second_below_2": float((alive < 2).mean()),
            "dead_second_below_1": float((t_of(second) < 1).mean()), "alive_second_below_1": float((alive < 1).mean())}


def healthy_half(sharpe=0.5, years=5):
    """An ordinary strategy with nothing wrong with it: how often is t below 1 on this many years?"""
    return {"typical": float(sharpe * np.sqrt(years)), "below_1": float(stats.norm.cdf(1 - sharpe * np.sqrt(years)))}


SIMS = {f.__name__: f for f in (worthless_lines, nine_trades, nine_worthless, sqrt_n, levels, sharpe_years, one_clock, fat_tails, crash_seller,
                                daily_crash, crash_grid, crash_noise, bad_day, streaks, streak_grid,
                                carry_of_example, base_rate, just_passed, base_rate_mixes, tries, copies, costs,
                                died_halfway, healthy_half)}


def main(argv):
    numbers = {name: f() for name, f in SIMS.items()}
    for name, r in numbers.items():
        print(name, json.dumps(json.loads(json.dumps(r), parse_float=lambda x: round(float(x), 4))))
    if "--live" in argv:
        (HERE / "numbers.json").write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf-8")
        write_example(HERE / "returns.csv")
        print("wrote numbers.json and returns.csv")
    else:
        print("Would write numbers.json and returns.csv. Add --live.")


if __name__ == "__main__":
    main(sys.argv[1:])
