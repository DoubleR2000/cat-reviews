# How we test

Every review follows the same steps, so a verdict means the same thing on every page.
Every step can be repeated: the code is public and the data sources are named, so anyone can run the same
experiment and check the result ([why that matters](about.md#why-i-do-this)). The thinking behind the steps
is on [the scientific method](science.md). Each statistical tool is shown at work, on data where the answer is
known, in [Eight ways a backtest lies to you](learn/quant/tools.md).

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
We don't move it to other markets or tune it to look better; the question is whether the published claim holds.
Each review also states **why** the idea might work, one reason or more
([why that matters](science.md#every-idea-needs-a-why)).
How an idea travels to other markets is a separate test, for later.

## 4. After costs, against a baseline

A trade has to beat an ordinary day, month or window of the same market, not zero. Costs are stated on each page
(0.05% round trip for liquid index ETFs). The statistic is the edge (idea minus baseline) and its Welch t.

## 5. Two engines, compared trade by trade { #5-two-engines-must-agree }

We write the rule twice, in a small Python backtester and in [RealTest](https://mhptrading.com/), and compare the two
lists of trades one by one. Every review so far has done this, and each says how closely the two matched.

When the lists differ, we look for the reason. Sometimes it is a mistake: our first script for
[I-037](reviews/I-037.md#engines) held a 1968 trade into 1969. Sometimes both are right and follow different conventions: in
[I-041](reviews/I-041.md#engines) six trades end a day apart because of rounding in the third decimal.

Not everything is run twice. The ordinary day, the edge and its t are worked out in Python, and so are some extra
lines: in [I-063](reviews/I-063.md#engines), the futures and the STOXX sectors.

When the two agree, the rule was coded the same way twice. That says nothing about the prices, which both share, or
about whether you would have got the fill.

## 6. The verdicts

| Verdict | Meaning |
|---|---|
| <span class="verdict tradeable">Tradeable</span> | A real edge out of sample, large and significant. Whether it is worth trading is on the page: against buy and hold, with realistic fills, and where it breaks. |
| <span class="verdict marginal">Marginal</span> | Above the baseline but short of Tradeable: harmless, not worth the effort. |
| <span class="verdict avoid">Avoid</span> | No better than the baseline, or worse: trading it will hurt you. |
| <span class="verdict few">Too few trades</span> | Not enough cases to say anything. |

## 7. The Tradeable bar rises with every test { #7-the-tradeable-bar-rises-with-every-idea-tested }

Test enough ideas and some will look good by luck alone: at t ≥ 2 about one dead idea in forty clears the bar.
So the t-stat an idea needs for Tradeable depends on how many tests we have run so far, this one included: luck
alone must beat it no more than 5% ÷ that number of the time (Bonferroni's rule), and it is never below 2.

| Tests run | Tradeable needs t ≥ |
|---|---|
| 1 | 2.00 |
| 5 | 2.33 |
| 10 | 2.58 |
| 50 | 3.09 |

An idea judged on several lines counts once for each, so the count runs ahead of the number of reviews.

The bar slows luck down; it doesn't stop it. Each idea is judged once, at the bar of its day, and the early ones faced
lower bars. Test fifty dead ideas this way and, in our simulation, at least one gets through about 1 time in 6. With t ≥ 2 for all fifty it
is about 2 times in 3 ([shown here](learn/quant/tools.md#4-test-enough-ideas-and-one-will-look-brilliant)). The chance keeps creeping up as we test more.

By the fiftieth test the bar is close to the t > 3 that Harvey, Liu and Zhu (2016) proposed for new factors.
Reviews from now on state the bar they were judged against. The code is
[tools/bar.py](https://github.com/DoubleR2000/cat-reviews/blob/main/tools/bar.py).

**Could the test have said yes?** A higher bar has a cost: a real but small edge may never reach it with the cases
history gives us. So before the run each review states the smallest edge its data can detect, and the page prints
it beside the verdict. A real edge clears the bar eight times in ten when it sits 0.84 standard errors above it, so
the smallest detectable edge is (bar + 0.84) × the edge's standard error. When the source's claimed edge is smaller
than that, a Marginal or Avoid means the data can't tell, not that there is no edge. Reported, not judged.

## What we don't publish

Price data: our vendors' terms don't allow it. Each study's README names the series it needs. Book text: rules
are described in our own words, with the book cited.
