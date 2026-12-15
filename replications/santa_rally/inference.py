"""I-063 Line 1: how sure the yearly edges let us be, without assuming a bell curve. Pure functions on a list of
yearly edges; reports.py inference() runs them on the real years.

- bootstrap_ci: the 2.5th and 97.5th percentiles of the mean over resampled years (with replacement).
- wild_bootstrap_beats: how many of `runs` no-effect worlds reach the observed t. Each world keeps every year's
  size but flips its sign at random around the mean (Rademacher weights), so fat tails and skew are kept.
- sign_test_p: the chance of at least `up` positive years out of `n` if up and down were a coin toss.
- lag1_autocorrelation: does one year's edge predict the next? Near 0 means the years are independent looks.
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
