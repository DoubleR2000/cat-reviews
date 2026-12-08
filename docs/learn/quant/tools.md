# Quant notes 1 · The tools behind every verdict

!!! warning "Mock page"
    A draft for review. Not linked from any review yet.

Every review ends in one word: Tradeable, Marginal, Avoid or Too few trades. Behind the word sit eight tools.
This page shows each one at work on data where **we set the true answer**, so you can see it get that answer
right and see what happens without it.

All the data here is made up on purpose. That is the point: on real prices nobody knows the true edge, so nobody can
check a tool on them. On simulated prices we do know it. Every number below comes from one short Python file,
seeded, so anyone who runs it gets the same numbers
([learn/sims.py](https://github.com/DoubleR2000/cat-reviews/blob/main/learn/sims.py)).

## 1. The t value: is the edge bigger than the noise?

**The question.** A rule's trades averaged +0.5% and the market's +0.2%. Is the gap real, or did the dice fall that
way? The t value answers by dividing the gap by how much such a gap jumps around from sample to sample.

!!! quote "The formula"
    **t = (mean of trades − mean of baseline) ÷ √( s²ₜ / nₜ + s²ᵦ / nᵦ )**

    *s²* is each group's variance and *n* its count (Welch's t, which does not assume the two spread alike).
    Big t: the gap is large next to its own wobble.

**Known answer: no edge.** We made 10,000 strategies whose 80 trades and 250 baseline days come from the same
returns. None has an edge. Still, **2.2%** of them reached t ≥ 2 (theory: 2.3%), and the luckiest reached t = 3.73.

**What it means.** t ≥ 2 on its own lets about one dead idea in forty through. That is fine for one test, and not
fine when many are tested (section 4).

*In every review*, beside every verdict.

## 2. Out of sample: judge the rule on years it never saw

**The question.** If you pick the best of several rules on some years, will it keep working on others?

**Known answer: no edge in any rule.** Each run tests five dead rules on a first stretch of data and keeps the best.
In that first stretch the chosen rule reaches t ≥ 2 in **11.8%** of runs, five times the honest rate, with a median
t of 1.12. On the second stretch the same rules clear it **2.4%** of the time, which is just luck again, with a
median t of −0.01.

**What it means.** Choosing is itself a test. The years used to choose can't also be used to judge. So every
verdict is judged on years the author didn't use: before their sample, after it, or in markets they didn't show.

*In every review*: "Judged out of the author's sample".

## 3. The baseline: better than what?

**The question.** A rule that buys a rising market makes money. Does the rule add anything?

**Known answer: no skill.** A market that drifts up 12.6% a year; 500 five-day trades entered on random days.
Judged against zero, **67.3%** of runs reach t ≥ 2: random entries look like a strategy. Judged against every
five-day window of the same market, only **1.4%** do.

!!! quote "The formula"
    **edge = mean of the rule's trades − mean of every same-length window of the same years**

    Same market, same years, same holding time. The only difference is the rule's choice of days.

**What it means.** A rule earns its verdict only for what it adds over simply being in the market for as long.

*In every review*: the baseline is named in the verdict lines.

## 4. The rising bar: the more you test, the higher t must be

**The question.** Section 1 let one dead idea in forty pass. What happens after fifty?

**Known answer: fifty dead ideas.** In **67.8%** of runs the best of the fifty reaches t ≥ 2, with a median best t
of 2.20. At the bar we set for the fiftieth idea, t ≥ 3.09, the best gets through only **5.0%** of the time, which
is the 5% the bar is built for.

!!! quote "The formula"
    **bar(k) = the t that pure luck exceeds with probability 5% ÷ k, never below 2**

    *k* counts the ideas the CAT has tested, this one included (Bonferroni's rule). k = 10 gives 2.58, k = 50
    gives 3.09.

**What it means.** A single great t means less on a site that has tested many ideas, so ours rises with every
review ([How we test, section 7](../../method.md)).

*From I-041 on*: each review states the bar it was judged against.

## 5. Power: could the test have said yes?

**The question.** The bar protects against luck. Does it also shut out real edges?

**Known answer: a real edge.** Trades with a true edge of 0.5 pp each and a spread of 3%, 80 of them, judged against
today's bar of t ≥ 2.64. The real edge clears it in only **13.4%** of runs (the formula gives 12.6%). With 80 trades
this test reliably sees edges of **1.17 pp** or more; a 0.5 pp edge needs **436** trades.

!!! quote "The formula"
    **smallest edge seen 8 times in 10 = (bar + 0.84) × spread ÷ √trades**

    0.84 is how far above the bar the average t must sit for 80% of tests to clear it.

**What it means.** When the claimed edge is smaller than what the test can see, a Marginal or Avoid means "the data
can't tell", not "no edge". Each review now says which.

*From 2026-12-08 on*: a power line in every plan.

## 6. Overlapping trades: count the evidence, not the rows

**The question.** A 20-day hold entered every day gives a trade a day. Is that 2,500 pieces of evidence?

**Known answer: no edge.** Pure noise; 20-day holds entered every day for ten years. The plain t (section 1) calls
**65%** of these runs significant, against the honest 4.6% (here: either sign). Neighbouring trades share 19 of
their 20 days, so they are nearly the same trade counted twenty times. The Newey–West correction brings it down to
**10.5%**: most of the way, not all of it, with ten years of data.

!!! quote "The formula"
    **Newey–West variance = ordinary variance + Σ (1 − j ÷ (L + 1)) × 2 × covariance at lag j,  j = 1 … L**

    It adds back how much each trade moves with its neighbours, out to *L* = hold − 1 days.

**What it means.** When trades overlap, we check the t with the correction too, or keep one trade at a time.

*In I-041*: its 5- and 10-day windows overlap, and the page says so where it compares them.

## 7. Worst fills: can slippage eat the edge?

**The question.** Backtests fill at the close. Real orders fill worse. How much worse can it get?

**Known answer: a planted edge of 0.70 pp a trade.** Measured at the closes, the trades show **0.62 pp** (the rest is
noise). Filled instead at the entry bar's high and the exit bar's low, the worst prices the bars allow, the same
trades lose **0.97 pp** each. The bars here move 1.66% from low to high on an average day, more than the edge.

**What it means.** No one gets the worst fill every time, so an edge that survives it can't be lost to slippage.
One that doesn't survive needs care with orders, and the review says how much slippage it can bear.

*In I-018 and I-041*.

## 8. Where the profit comes from: one lucky trade or many?

**The question.** A good average can rest on one trade. Does it?

**Known answer: 79 ordinary trades and one +25% trade.** The lucky trade makes **50%** of the profit. Without it the
edge falls from **0.61 pp** to **0.30 pp** a trade, and t from 1.59 to 1.30.

!!! quote "The formula"
    **share of the best k = sum of the k largest log returns ÷ sum of all log returns**

    Log returns, so a +25% trade and a −20% trade weigh the same in opposite directions.

**What it means.** Each review reports the share of the best 3, 5 and 10 trades, and the verdict with the best 5
removed. A verdict that rests on a few trades breaks easily.

*In I-041*: the best 3 of 80 trades made 15% of the profit, and it stays Tradeable without its best 5.

## And the ninth: two engines

Every review runs in Python and in RealTest, and both must list the same trades. That one isn't statistics. It
catches mistakes in the code, which no t value can. The RealTest notes show how *(coming)*.

## What these tools can't do

They measure the past. A rule that passed all eight can still stop working when the market changes or when enough
people trade it. That is why a Tradeable idea is re-checked on new data every year.
