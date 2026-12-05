"""The Tradeable bar rises with the number of ideas tested.

Test enough ideas and some pass by luck: at t >= 2 about one dead idea in forty clears the bar. So the
t-stat an idea needs for Tradeable is set by how many ideas the CAT has tested so far, this one included
(k): a one-sided Bonferroni threshold at 5% over k tests, never below 2.0. For k = 10 that is 2.58, for
k = 50 it is 3.09, close to the t > 3 Harvey, Liu & Zhu (2016) propose for new factors.

    C:\\Python311\\python.exe tools\\bar.py 12      # prints the Tradeable t-stat for the 12th idea tested
"""
import sys
from statistics import NormalDist

FLOOR = 2.0
ALPHA = 0.05


def tradeable_t(k: int) -> float:
    """Minimum t-stat for Tradeable when this is the k-th idea tested (k >= 1)."""
    if k < 1:
        raise ValueError("k counts ideas tested, this one included: at least 1")
    return max(FLOOR, NormalDist().inv_cdf(1 - ALPHA / k))


if __name__ == "__main__":
    k = int(sys.argv[1])
    print(f"Idea #{k}: Tradeable needs t >= {tradeable_t(k):.2f}")
