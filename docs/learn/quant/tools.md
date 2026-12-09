# Quant notes 1 · Eight ways a backtest lies to you

Meet Dice. Dice is our worst analyst. Dice has never had an idea, never read a chart, and picks every trade at
random. We have used Dice to build tens of thousands of strategies, and a good number of them look better than
most strategies you will see sold online.

That is the trouble with backtests. Noise looks like an edge far more often than anyone expects, and every
mistake in a test tends to make the result look *better*, never worse. Nobody hunts for a bug in a backtest that is
making them money.

So this page plays a game that real prices can't play. We build fake markets **where we set the truth**: no edge
at all, or an edge of exactly the size we chose. Then we let Dice loose, run the same tools we use in every review,
and see who finds the truth. Everything is made up on purpose, and every number comes from one short, seeded
Python file, [learn/sims.py](https://github.com/DoubleR2000/cat-reviews/blob/main/learn/sims.py). Run it, and you
get the same numbers we print. Change one line, and you get your own.

## 1. Luck can look like a discovery

You test a rule. It beats the market, and its t value is 2.1. The textbooks call that significant.

Dice built **10,000 strategies with no edge at all**: trades and market drawn from the very same returns.
**223 of them reached t ≥ 2**, about 1 in 45, just where theory says (1 in 44). The luckiest reached **t = 3.73**,
the kind of number that gets a paper published. (We count one side only, t ≥ 2, because a rule claims to make
money, not to lose it. Counting either side, t ≥ 2 or t ≤ −2, doubles it to 1 in 22. Sections 1 to 5 count one
side; section 6 says when it counts both.)

![The t values of 10,000 strategies with no edge](../../img/learn/dead_strategies.png)

!!! quote "What t measures"
    **t = (average trade − average of the baseline) ÷ √( s²ₜ / nₜ + s²ᵦ / nᵦ )**

    The gap you found, divided by how much such a gap moves around by chance. *s²* is each side's variance, *n*
    its count (Welch's version, which lets the two sides spread differently).

So t ≥ 2 lets about one dead idea in 44 through. For one test, that's fair. Test 44 ideas, though, and you should
*expect* a winner made of pure noise. Keep that in mind: section 4 comes back to it.

**Try it.** Give Dice ten times the data: `t_value(trades=800)`. It's still about 1 in 44. More data makes real
edges easier to see. It doesn't make luck any rarer.

## 2. The rule you picked is the rule that got lucky

You try five versions of a rule (a different lookback, a filter) and keep the best one. Everyone does this.

Dice did the same with five worthless rules, 4,000 times. On the years used to choose, the winner reached t ≥ 2
in **about 1 in 8** runs, five times the honest rate. That is because choosing *is* testing, and you just ran five
tests. Then the winner traded years it had never seen. It reached t ≥ 2 in **1 in 41** runs, which is luck again,
and its typical t was **−0.01**. The edge didn't fade. It was never there.

That's why we never judge an idea on the years its author used to find it. Every verdict comes from years or
markets the author didn't look at.

**Try it.** `out_of_sample(rules=50)`. Fifty versions to choose from, and the winner looks significant about two
times in three, before it has traded a single day it didn't choose.

## 3. In a rising market, everything works

A rule that buys stocks makes money. Of course it does: stocks went up.

We built a market that rises **12.6%** a year, and Dice picked 500 five-day trades at random. Judged against
zero, Dice looks gifted: **2 runs in 3** come out "significant". Judged against simply holding that same market
for any five days of the same years, **1 in 71** does, which is about what luck alone gives.

!!! quote "The baseline"
    **edge = average trade − average of every window of the same length, same market, same years**

    The only thing left to differ is the rule's choice of days.

Every review names its baseline before the run. Beating zero proves nothing.

**Try it.** `baseline(drift=0)`: a flat market. Now Dice's "gift" against zero vanishes too.

## 4. Test enough ideas, and one will look brilliant

Back to section 1's 1 in 44. A site like this one tests idea after idea. What happens by the fiftieth?

Dice tested fifty dead ideas at a time, in 4,000 batches. In **2,711 of the 4,000 batches**, about two in three,
the best of the fifty reached t ≥ 2. A site that published every t ≥ 2 would announce a discovery from noise
most of the time. At **t ≥ 3.09**, the bar we use for the fiftieth idea, Dice gets through in **200 batches of
4,000**, exactly the 1 in 20 the bar is built to allow.

![The best t among 50 dead ideas, in 4,000 batches](../../img/learn/best_of_fifty.png)

!!! quote "The rising bar"
    **bar = the t that luck beats only 5% ÷ k of the time, and never below 2**

    *k* counts the ideas tested so far, this one included (Bonferroni's rule): 2.58 at the tenth, 3.09 at the
    fiftieth.

So our bar rises with every review ([How we test, section 7](../../method.md)). It makes Tradeable harder to earn
each time. That is deliberate.

The arithmetic is the easy part; the count is the hard part. The bar is only as honest as the *k* behind it. Ours
counts every idea the site has tested, related or not, which is stricter than counting only related ones. What no one
can count are the versions an author tried and threw away before publishing (ten lookbacks × five filters × four
exits is already 200). That is the other reason we judge on years the author didn't use (section 2).

## 5. A high bar has a price: it misses small edges

Section 4 protects you from Dice. It also makes real edges harder to see.

This time we planted a **real** edge: 0.50% a trade, 80 trades, each with a spread of 3%. Today's bar is
t ≥ 2.64. Out of 10,000 tries, the real edge cleared it only **about 1 in 7** times (the formula says 1 in 8). A real
edge, missed six times in seven. With 80 trades, a test like this reliably sees edges of **1.17%** or more. To see
the 0.50% edge, it needs **436** trades.

!!! quote "The smallest edge a test can see"
    **edge seen 8 times in 10 = (bar + 0.84) × spread ÷ √trades**

    0.84 is how far the typical t must sit above the bar for 8 tests in 10 to clear it.

    An approximation: it treats the trades as independent and the baseline as known exactly. Overlapping trades
    (section 6), a small baseline, or fat tails all make the real smallest edge larger than this.

So "Avoid" can mean *nothing is there*, or *too little data to tell*. From now on, every review works out which,
before the run. Our own first attempt got one wrong: we estimated that I-037's test couldn't see the author's
edge, then measured it properly and found it could, so I-037's Avoid does mean nothing is there. Estimate less;
measure more.

**Try it.** `power(trades=436)`, and the real edge clears the bar about 8 times in 10.

## 6. Twenty trades that are really one

A 20-day hold entered every day for ten years gives 2,500 trades. That feels like a mountain of evidence.

It isn't. Monday's trade and Tuesday's share 19 of their 20 days. On pure noise, the plain t of section 1 called
**2 runs in 3** significant, where the honest rate is 1 in 22. (Here we count either side, t ≥ 2 or t ≤ −2:
overlap inflates both, and 1 in 22 is the two-sided rate.) The Newey–West correction, which counts how much
neighbouring trades move together, brings it to **about 1 in 10**. That's far better, though still not perfect on
ten years of data, and we say so.

!!! quote "Newey–West: the idea, not the full estimator"
    **variance of the average trade ≈ [ variance + 2 × Σ (1 − j ÷ (L + 1)) × covariance with the trade j days
    away ] ÷ n,  j = 1 … L**

    It adds back how much each trade moves with its neighbours, out to *L* days, the near ones weighted most, and
    divides by the *n* trades as the plain version does. *L* = hold − 1 is the natural start for overlapping
    trades, but dependence can reach further: *L* is fixed before the run, and the result checked at other values.

When trades overlap, we correct for it, keep one trade at a time, or compare with random draws of the same
overlapping kind. I-041 does the last: its 5- and 10-day windows overlap, so it judges them against 10,000 sets of
random days.

**Try it.** `overlap(hold=1)`: no overlap. The plain t is honest again.

## 7. The backtest fills at the close. You won't.

A backtest buys at the close, every time, to the cent. Your broker won't.

We planted an edge of **0.70%** a trade in fake daily bars. Measured close to close, the trades show **0.62%**
(the rest is noise). Then we filled the same trades at the worst prices each bar allowed: bought at the entry day's
high, sold at the exit day's low. Now each trade **loses 0.97%**. These bars move **1.66%** from low to high on an
average day, more than twice the edge.

This is a stress test, not a forecast. Nobody gets the worst fill every time, and it says nothing about how likely
such fills are. Real execution sits between three cases: normal (spread, commission, a little slippage), adverse
(late fills, worse prices, your own order moving the market) and this extreme one. An edge that survives the extreme
can't be eaten by slippage; one that doesn't tells you how carefully you must place orders, and how large. I-041 runs
this test on all 55 of its markets.

**Try it.** A quieter market, `worst_fills(sd=0.005, gap=0.001, wick=0.001)`. The bars now move 0.58% a day,
and the same edge survives even the worst fills, just: +0.11%. What matters is the edge set against the range.

## 8. One trade did all the work

An average doesn't tell you who earned it.

We built 79 ordinary trades and **one lucky +25% trade**. That one trade made **50%** of all the profit. Take it
out, and the edge halves, from **0.61%** to **0.30%** a trade, and t drops from 1.59 to 1.30. Half the
"strategy" was one good afternoon.

!!! quote "Where the profit comes from"
    **share of the best k trades = sum of their log returns ÷ sum of all log returns**

    Log returns, so a +25% trade and the −20% that would undo it carry the same weight. Strictly this is a share
    of the summed log return, not of money made. When that sum is near zero the share swings wildly, and when it
    is zero or negative there is no profit to share: our code refuses to compute it then.

Every review now reports how much its best 3, 5 and 10 trades made, and its verdict with the best 5 removed. That
is a fragility check, not a test: the best trades are picked after seeing the results, so it is reported, never
judged. I-041's best 3 of 80 made 15% of its summed log return, and it stays Tradeable without its best 5.

**Try it.** `concentration(lucky=0.10)`. How big must one trade be before it is half the story?

## The ninth lie isn't statistical

The most common way a backtest lies is a bug, and no t value can catch it. So every review runs twice, in Python
and in RealTest, and both must list the same trades, every one: the same entry and exit dates, and the same return
for each trade. When they disagree, one is wrong, and finding out which has never yet been a waste of time. That
checks the trades. It does not by itself check the accounting around them (position sizes, cash, daily equity), and
a portfolio review has to reconcile those too. The RealTest notes will show how *(coming)*.

## What this page can't tell you

Dice's markets are tidy: returns drawn from the bell curve, the same from one year to the next. Real markets have
crashes, regimes and fat tails, so the real numbers are usually worse than these, not better. And all eight tools
judge the past. A rule that passes every one can still stop working when markets change, or when enough people
trade it. That is why every Tradeable idea is re-checked on new data each year, on its own page, in public.

Two big ways a backtest lies are not on this page, because they come from the data and the design, not the
statistics: using information that wasn't known on the day (look-ahead), and testing only the stocks that survived
(survivorship). They get a page of their own *(coming)*.

*Updated 2026-12-09, after a review of this page: one-sided and two-sided counts named (sections 1 and 6); the
Newey–West box and the power formula marked as what they are; what the rising bar counts (section 4); worst fills
called a stress test; the profit share named as a share of log return; what the two-engine check covers. No number
changed.*
