"""The Tradeable bar rises with the number of ideas tested.

Test enough ideas and some pass by luck: at t >= 2 about one dead idea in forty clears the bar. So the
t-stat an idea needs for Tradeable is set by how many ideas the CAT has tested so far, this one included
(k): a one-sided Bonferroni threshold at 5% over k tests, never below 2.0. For k = 10 that is 2.58, for
k = 50 it is 3.09, close to the t > 3 Harvey, Liu & Zhu (2016) propose for new factors.

Power (REVIEW_STANDARD step 18, reported, not judged): a real edge whose t lands on the bar 80% of the time sits
0.84 standard errors above it, so the smallest edge a test can detect is (bar + 0.84) x standard error, and with a
spread of sd per case that takes ((bar + 0.84) x sd / edge)^2 cases.

    C:\\Python311\\python.exe tools\\bar.py 12      # prints the Tradeable t-stat for the 12th idea tested
    C:\\Python311\\python.exe tools\\bar.py 64 --sd 0.03 --edge 0.005 --cases 80   # adds the power line
"""
import argparse
import math
from statistics import NormalDist

FLOOR = 2.0
ALPHA = 0.05
POWER = 0.80
POWER_Z = NormalDist().inv_cdf(POWER)


def tradeable_t(k: int) -> float:
    """Minimum t-stat for Tradeable when this is the k-th idea tested (k >= 1)."""
    if k < 1:
        raise ValueError("k counts ideas tested, this one included: at least 1")
    return max(FLOOR, NormalDist().inv_cdf(1 - ALPHA / k))


def detectable_edge(se: float, k: int) -> float:
    """Smallest true edge that clears the k-th idea's bar 80% of the time, given the edge's standard error."""
    _positive(se=se)
    return (tradeable_t(k) + POWER_Z) * se


def cases_needed(sd: float, edge: float, k: int) -> int:
    """Fewest cases, each with spread sd, for a true edge to clear the k-th idea's bar 80% of the time."""
    _positive(sd=sd, edge=edge)
    return math.ceil(((tradeable_t(k) + POWER_Z) * sd / edge) ** 2)


def _positive(**values: float) -> None:
    for name, value in values.items():
        if not value > 0:
            raise ValueError(f"{name} must be positive, got {value}")


def _power_line(k: int, sd: float, edge: float, cases: int) -> str:
    detects = detectable_edge(sd / math.sqrt(cases), k)
    return (f"with {cases} cases this test detects edges >= {detects * 100:.2f} pp; "
            f"the claimed {edge * 100:.2f} pp needs {cases_needed(sd, edge, k)} cases")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description="The Tradeable bar for the k-th idea tested, and its power.")
    args.add_argument("k", type=int, help="ideas tested so far, this one included")
    args.add_argument("--sd", type=float, help="spread of one case's return, e.g. 0.03")
    args.add_argument("--edge", type=float, help="the edge the source claims per case, e.g. 0.005")
    args.add_argument("--cases", type=int, help="cases the judged period holds")
    a = args.parse_args()
    line = f"Idea #{a.k}: Tradeable needs t >= {tradeable_t(a.k):.2f}"
    if None not in (a.sd, a.edge, a.cases):
        line += "; " + _power_line(a.k, a.sd, a.edge, a.cases)
    print(line)
