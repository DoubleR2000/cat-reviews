"""I-063 Line 1: how sure the yearly edges let us be, without assuming a bell curve. Pure functions on a list of
yearly edges; reports.py inference() runs them on the real years.

- bootstrap_ci: the 2.5th and 97.5th percentiles of the mean over resampled years (with replacement).
- wild_bootstrap_beats: how many of `runs` no-effect worlds reach the observed t. Each world keeps every year's
  size but flips its sign at random around the mean (Rademacher weights), so fat tails and skew are kept.
- sign_test_p: the chance of at least `up` positive years out of `n` if up and down were a coin toss.
- lag1_autocorrelation: does one year's edge predict the next? Near 0 means the years are independent looks.
- newey_west_t: the t when nearby years may be linked, up to `lags` years apart.
- block_bootstrap_ci: the interval when whole blocks of neighbouring years are drawn, so links inside a block are kept.
- trend_p: how often the same edges in a random order trend, up or down, at least as strongly as they did.
- break_p: how often the same edges in a random order hold a break at least as sharp, at its sharpest cut. Taking the
  sharpest cut in the shuffled years too is what pays for having chosen the year.
"""
import math
import random

RUNS = 20000
SEED = 2026


def _t(x):
    n = len(x)
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m / (sd / math.sqrt(n))


def bootstrap_ci(edges, runs=RUNS, seed=SEED):
    rng, n = random.Random(seed), len(edges)
    means = sorted(sum(rng.choice(edges) for _ in range(n)) / n for _ in range(runs))
    return means[int(0.025 * runs)], means[int(0.975 * runs) - 1]


def wild_bootstrap_beats(edges, runs=RUNS, seed=SEED):
    rng = random.Random(seed)
    m = sum(edges) / len(edges)
    observed, centred = _t(edges), [v - m for v in edges]
    return sum(_t([c * rng.choice((-1, 1)) for c in centred]) >= observed for _ in range(runs))


def sign_test_p(up, n):
    return sum(math.comb(n, k) for k in range(up, n + 1)) / 2 ** n


def lag1_autocorrelation(x):
    a, b = x[:-1], x[1:]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    return cov / math.sqrt(sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b))


def newey_west_t(x, lags):
    n, m = len(x), sum(x) / len(x)
    dev = [v - m for v in x]
    long_run = sum(d * d for d in dev) / (n - 1)               # n - 1, as in the plain t: at 0 lags they are the same
    for lag in range(1, lags + 1):
        long_run += 2 * (1 - lag / (lags + 1)) * sum(a * b for a, b in zip(dev, dev[lag:])) / (n - 1)
    return m / math.sqrt(long_run / n)


def block_bootstrap_ci(edges, block, runs=RUNS, seed=SEED):
    """Blocks run past the last year into the first, so every year is drawn equally often."""
    rng, n = random.Random(seed), len(edges)
    ring = edges + edges[:block]
    means = []
    for _ in range(runs):
        drawn = []
        while len(drawn) < n:
            start = rng.randrange(n)
            drawn += ring[start:start + block]
        means.append(sum(drawn[:n]) / n)
    means.sort()
    return means[int(0.025 * runs)], means[int(0.975 * runs) - 1]


def _share_as_large(statistic, edges, runs, seed):
    """The share of random orders of the years in which `statistic` is at least what it is in the real order."""
    rng, observed, order = random.Random(seed), statistic(edges), list(edges)
    reached = 0
    for _ in range(runs):
        rng.shuffle(order)
        reached += statistic(order) >= observed
    return reached / runs


def trend_p(edges, runs=RUNS, seed=SEED):
    middle = (len(edges) - 1) / 2
    return _share_as_large(lambda x: abs(sum((i - middle) * v for i, v in enumerate(x))), edges, runs, seed)


def sharpest_break(x, margin):
    """The largest |Welch t| between the years before and after a cut, over every cut leaving `margin` years a side."""
    n, total, squares = len(x), sum(x), sum(v * v for v in x)
    before = before_squares = best = 0.0
    for k, v in enumerate(x[:n - margin], start=1):
        before += v
        before_squares += v * v
        if k < margin:
            continue
        after = total - before
        early = (before_squares - before ** 2 / k) / (k - 1) / k
        late = (squares - before_squares - after ** 2 / (n - k)) / (n - k - 1) / (n - k)
        best = max(best, abs(before / k - after / (n - k)) / math.sqrt(early + late))
    return best


def break_p(edges, margin, runs=RUNS, seed=SEED):
    return _share_as_large(lambda x: sharpest_break(x, margin), edges, runs, seed)
