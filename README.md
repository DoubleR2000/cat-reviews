# CAT reviews

Trading ideas from books and papers, tested in the open by Riccardo Ronco. Every review ends in one of four
verdicts from CAT, the Chronos Alpha Tester:

| Verdict | Meaning |
|---|---|
| **Tradeable** | A real edge out of sample, large and significant. Whether it is worth trading is on the review's page. |
| **Marginal** | A small edge at best; harmless, not worth the effort. |
| **Avoid** | No better than the baseline, or worse. When the test was too small to see the edge, the review says so. |
| **Too few trades** | Not enough cases to say anything. |

**Website:** https://doubler2000.github.io/cat-reviews/ (one page per idea, with charts).

## How every idea is tested

1. **The verdict lines come first.** Before a backtest runs, the numbers that make it Tradeable, Marginal or Avoid are
   written down and committed (`PLAN.md` in the study's folder). The git history shows they came before the result.
2. **Out of the author's sample.** The claim is judged on data the author never used: other years, or other markets.
3. **After costs**, against a stated baseline (an ordinary day, month or window of the same market).
4. **Two engines.** Tests run in Python and, in most studies, in RealTest too, and the two lists of trades are compared one by one
   (`compare.py` in each study). Every study says what ran in both and which trades differ: they are usually traps.

## What is here

```
replications/<study>/     rules.py, run.py, compare.py, rt/*.rts (RealTest), RESULT.md, README.md (data needed)
tests/                    tests on synthetic data only: they refuse to read real data
tools/review_charts.py    the charts on the website
docs/                     the website (MkDocs Material)
```

**No price data is included.** Our series come from vendors whose terms do not allow redistribution. Each study's
README says which series it needs and where to put them, so you can re-run it on your own copy.

## Run a study

**[INSTALL.md](INSTALL.md) sets up Python and RealTest, step by step**, on your own prices.
To repeat our own test of any study, with the price files its README lists:

Python 3.11 with the packages in `requirements.txt`; RealTest for the `.rts` scripts. The tests in `tests/test_site.py` check this
website, not the studies, and need its builder (`mkdocs-material`), so the command below leaves them out.

```
python -m pip install -r requirements.txt
python -m pytest tests -q --ignore=tests/test_site.py
cd replications/<study>
python run.py            # prints the result, writes nothing
python run.py --live     # also writes its result files
```

For RealTest, and for `compare.py`, which checks the two engines against each other, follow the study's own README.

## Licence

Code: MIT (`LICENSE`). Review text and charts: CC BY 4.0. Ideas belong to the authors cited on each page; the
rules are described in our own words.
