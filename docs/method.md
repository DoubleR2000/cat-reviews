# How we test

Every review follows the same steps, so a verdict means the same thing on every page.
Every step can be repeated: the code is public and the data sources are named, so anyone can run the same
experiment and check the result ([why that matters](about.md#why-i-do-this)).

## 1. The verdict lines come before the run

Before any backtest, the numbers that would make the idea **Tradeable**, **Marginal** or **Avoid** are written down:
what is measured, against what baseline, on which years, and the thresholds. From the sixth review on they are
committed to the public repo (`PLAN.md`) before the run, so the history shows they came first. Each page says
when its lines were set, and how that can be checked.

## 2. Judged out of the author's sample

An idea shown on 1990–2020 is judged on the years before and after. In-sample results are reported, never
judged: almost every published rule looks good on the data it was found on.

## 3. The author's work, checked as published

A review tests the idea exactly as its author put it: the same market, the same rules, the same kind of data.
We don't tune it to look better; the question is whether the published claim holds. Where the author names other
markets, we test those too, and report them without judging them: they show where the idea travels.

## 4. After costs, against a baseline

A trade has to beat an ordinary day, month or window of the same market, not zero. Costs are stated on each page
(0.05% round trip for liquid index ETFs). The statistic is the edge (idea minus baseline) and its Welch t.

## 5. Two engines must agree

Every idea runs in a small Python backtester and in [RealTest](https://mhptrading.com/). The two must list the
same trades with the same returns. When they don't, one of them is wrong, and finding out which has so far always
turned up a trap worth writing down.

## 6. The verdicts

| Verdict | Meaning |
|---|---|
| <span class="verdict tradeable">Tradeable</span> | A real edge out of sample, large and significant. Whether it is worth trading is on the page: against buy and hold, with realistic fills, and where it breaks. |
| <span class="verdict marginal">Marginal</span> | Above the baseline but short of Tradeable: harmless, not worth the effort. |
| <span class="verdict avoid">Avoid</span> | No better than the baseline, or worse: trading it will hurt you. |
| <span class="verdict few">Too few trades</span> | Not enough cases to say anything. |

## 7. The Tradeable bar rises with every idea tested

Test enough ideas and some will look good by luck alone: at t ≥ 2 about one dead idea in forty clears the bar.
So the t-stat an idea needs for Tradeable depends on how many ideas we have tested so far, this one included: a
Bonferroni threshold at 5% over all of them, never below 2.

| Ideas tested | Tradeable needs t ≥ |
|---|---|
| 1 | 2.00 |
| 5 | 2.33 |
| 10 | 2.58 |
| 50 | 3.09 |

By the fiftieth idea the bar is close to the t > 3 that Harvey, Liu and Zhu (2016) proposed for new factors.
Reviews from now on state the bar they were judged against. The code is
[tools/bar.py](https://github.com/DoubleR2000/cat-reviews/blob/main/tools/bar.py).

## 8. More than a verdict

A badge is not a reason to trade. Every review also sets the idea against simply holding the same market (Sharpe,
drawdown, time invested), shows what happens with realistic and with the worst possible fills, lists every trade
for download, and has a section on where the idea breaks and why. Ideas for improving it are listed as new ideas
to test, never tuned on the same trades.

## What we don't publish

Price data: our vendors' terms don't allow it. Each study's README names the series it needs. Book text: rules
are described in our own words, with the book cited.
