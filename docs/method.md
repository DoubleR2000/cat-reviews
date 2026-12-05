# How we test

Every review follows the same steps, so a verdict means the same thing on every page.

## 1. The verdict lines come before the run

Before any backtest, the numbers that would make the idea **Tradeable**, **Marginal** or **Avoid** are written down:
what is measured, against what baseline, on which years, and the thresholds. From the sixth review on they are
committed to the public repo (`PLAN.md`) before the run, so the history shows they came first. Each page says
when its lines were set, and how that can be checked.

## 2. Judged out of the author's sample

An idea shown on 1990–2020 is judged on the years before and after. In-sample results are reported, never
judged: almost every published rule looks good on the data it was found on.

## 3. After costs, against a baseline

A trade has to beat an ordinary day, month or window of the same market, not zero. Costs are stated on each page
(0.05% round trip for liquid index ETFs). The statistic is the edge (idea minus baseline) and its Welch t.

## 4. Two engines must agree

Every idea runs in a small Python backtester and in [RealTest](https://mhptrading.com/). The two must list the
same trades with the same returns. When they don't, one of them is wrong, and finding out which has so far always
turned up a trap worth writing down.

## 5. The verdicts

| Verdict | Meaning |
|---|---|
| <span class="verdict tradeable">Tradeable</span> | A real edge out of sample, large and significant: worth implementing. |
| <span class="verdict marginal">Marginal</span> | Above the baseline but short of Tradeable: harmless, not worth the effort. |
| <span class="verdict avoid">Avoid</span> | No better than the baseline, or worse: trading it will hurt you. |
| <span class="verdict few">Too few trades</span> | Not enough cases to say anything. |

## What we don't publish

Price data: our vendors' terms don't allow it. Each study's README names the series it needs. Book text: rules
are described in our own words, with the book cited.
