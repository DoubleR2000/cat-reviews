# Quant notes 1 · Eight ways a backtest lies to you

Meet Dice. Dice is our worst analyst. Dice has never had an idea, never read a chart, and picks every trade at
random. For this page Dice built more than 200,000 strategies, and thousands of them reach the mark the
textbooks call significant.

That is the trouble with backtests. Noise can look like an edge, and the mistakes that flatter a result are the
ones that stay in. Nobody hunts for a bug in a backtest that is making them money.

So this page plays a game that real prices can't play. We build fake markets **where we set the truth**: no edge
at all, or an edge of exactly the size we chose. Then we let Dice loose, run the tools we use in our reviews,
and see who finds the truth. Everything is made up on purpose, and every simulated number comes from one seeded
Python file, [learn/sims.py](https://github.com/DoubleR2000/cat-reviews/blob/main/learn/sims.py). Run it, and you
get the numbers we print. You need no prices. Each section ends with something to try, and
[the guide](https://github.com/DoubleR2000/cat-reviews/blob/main/learn/README.md) gives the command for each one.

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

That's why we don't judge an idea on the years its author used to find it. We judge it on other years, or on other
markets. Even that isn't always a clean test: markets move together, and
[the Santa Claus rally](../../reviews/I-063.md) says why its thirteen are not fully fresh.

**Try it.** `out_of_sample(rules=50)`. Fifty versions to choose from, and the winner looks significant about 7
times in 10, before it has traded a single day it wasn't chosen on.

## 3. In a rising market, everything works

A rule that buys stocks makes money. Of course it does: stocks went up.

We built a market that rises **12.6%** a year, and Dice picked 500 five-day trades at random. Judged against
zero, Dice looks gifted: **2 runs in 3** come out "significant". Judged against simply holding that same market
for any five days of the same years, **1 in 71** does. That is a little under luck's 1 in 44, because Dice's own trades
are part of the baseline they are judged against, and that makes this t slightly strict.

!!! quote "The baseline"
    **edge = average trade − average of every window of the same length, same market, same years**

    The only thing left to differ is the rule's choice of days.

Every review names its baseline before the run. Beating zero proves nothing.

**Try it.** `baseline(drift=0)`: a flat market. Now Dice's "gift" against zero shrinks to 1 run in 29. Some of the 500
trades share days, which keeps it a little above 1 in 44 (section 6).

## 4. Test enough ideas, and one will look brilliant

Back to section 1's 1 in 44. A site like this one tests idea after idea. What happens by the fiftieth?

Dice tested fifty dead ideas at a time, in 4,000 batches. In **2,711 of the 4,000 batches**, about two in three,
the best of the fifty reached t ≥ 2. A site that published every t ≥ 2 would announce a discovery from noise
most of the time. At **t ≥ 3.09**, our bar for the fiftieth test, Dice gets through in **200 batches of
4,000**, exactly the 1 in 20 the bar is built to allow.

![The best t among 50 dead ideas, in 4,000 batches](../../img/learn/best_of_fifty.png)

!!! quote "The rising bar"
    **bar = the t that luck beats only 5% ÷ k of the time, and never below 2**

    *k* counts the tests run so far, this one included (Bonferroni's rule): 2.58 at the tenth, 3.09 at the
    fiftieth.

So our bar rises with every test ([How we test, section 7](../../method.md)). It makes Tradeable harder to earn
each time. That is deliberate.

The arithmetic is the easy part; the count is the hard part. The bar is only as honest as the *k* behind it. Ours
counts every test the site has judged, related or not, which is stricter than counting only related ones, and an idea
judged on several lines counts once for each. What we can't count are the versions an author tried and threw away before publishing (ten lookbacks × five filters × four
exits is already 200). That is the other reason we judge on data the author didn't use (section 2).

**Try it.** `rising_bar(ideas=100)`. With a hundred dead ideas, the best one reaches t ≥ 2 about 9 times in 10. The bar rises
to 3.29, and still lets through only about 1 batch in 19.

## 5. A high bar has a price: it misses small edges

Section 4 protects you from Dice. It also makes real edges harder to see.

This time we planted a **real** edge: 0.50% a trade, 80 trades, each with a spread of 3%. The bar here is the one for
our twelfth test, t ≥ 2.64; later tests face a higher one. Out of 10,000 tries, the real edge cleared it only **about 1 in 7** times (the formula says 1 in 8). A real
edge, missed six times in seven. With 80 trades, a test like this sees an edge of **1.17%** eight times in ten. To see
the 0.50% edge that often, it needs **436** trades.

!!! quote "The smallest edge a test can see"
    **edge seen 8 times in 10 = (bar + 0.84) × spread ÷ √trades**

    0.84 is how far the typical t must sit above the bar for 8 tests in 10 to clear it.

    An approximation: it treats the trades as independent and the baseline as known exactly. Overlapping trades
    (section 6), a small baseline, or fat tails all make the real smallest edge larger than this.

So "Avoid" can mean *no edge worth having*, or *too little data to tell*. [How we test](../../method.md) asks each new
review to state, before the run, the smallest edge it can see. Our own first attempt got one wrong: we estimated that
[I-037](../../reviews/I-037.md)'s test couldn't see the author's edge, then measured it and found that it very likely
would have. What it did measure was 0.00%, give or take about 1% a trade. So an edge as big as the author's is unlikely,
and a smaller one could still hide. Estimate less; measure more.

**Try it.** `power(trades=436)`, and the real edge clears the bar about 8 times in 10.

## 6. Twenty trades that are really one

A 20-day hold entered every day for ten years gives 2,500 trades. That feels like a mountain of evidence.

It isn't. Monday's trade and Tuesday's share 19 of their 20 days. On pure noise, the plain t, against zero, called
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

**Try it.** `overlap(hold=1)`: no overlap. The plain t is honest again, at 1 in 22.

## 7. The backtest fills at the close. You won't.

Many backtests buy at the close, every time, to the cent. Your broker won't.

We planted an edge of **0.70%** a trade in fake daily bars, on 1,000 trades of four days. Measured close to close, the
average trade beats an ordinary four days by **0.62%** (the difference is noise). Then we filled the same trades at the
worst prices each bar allowed: bought at the entry day's high, sold at the exit day's low. Now the average trade
**loses 0.85%**, which is 0.97% worse than an ordinary four days. These bars move **1.66%** from low to high on an average
day, more than twice the edge.

This is a stress test, not a forecast. Nobody gets the worst fill every time, and it says nothing about how likely
such fills are. Real execution sits between three cases: normal (spread, commission, a little slippage), adverse
(late fills, worse prices, your own order moving the market) and this extreme one. An edge that survives the extreme
has room for slippage, though not always for commissions or for an order large enough to move the price. One that doesn't
survive depends on how well you place your orders. [I-041](../../reviews/I-041.md) runs this test on all 55 of its markets,
and none survives.

**Try it.** A quieter market, `worst_fills(sd=0.005, gap=0.001, wick=0.001)`. The bars now move 0.58% a day,
and even at the worst fills the average trade beats an ordinary four days, just: +0.11%. What matters is the edge set against the range.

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

Our newer reviews report how much the best 3, 5 and 10 trades (or months) made, and the result without the best 5. That
is a fragility check, not a test: the best trades are picked after seeing the results, so it is reported, never
judged. On SPY since 2018, [I-041](../../reviews/I-041.md)'s best 3 of 80 made 15% of its summed log return, and it stays
Tradeable without its best 5.

**Try it.** `concentration(lucky=0.10)`. A +10% trade is still 30% of the story. Raise it until it makes half: you should land near the +25%
above.

## The ninth lie isn't statistical

A backtest can also lie because of a bug, and no t value can catch that. So we write each rule twice, in Python and in
RealTest, run both, and match their trades. How closely they were matched differs from review to review, and a few lines
were run in Python only; each review says what it did. A match
checks the trades. It does not by itself check the accounting around them (position sizes, cash, daily equity), and
a portfolio review has to reconcile those too. The RealTest notes will show how *(coming)*.

## What this page can't tell you

Dice's markets are tidy: returns drawn from the bell curve, the same from one year to the next. Real markets have
crashes, regimes and fat tails, so the real numbers are usually worse than these, not better. And all eight tools
judge the past. A rule that passes every one can still stop working when markets change, or when enough people
trade it. That is why we plan to check each Tradeable idea again on new data every year, on its own page.

Two big ways a backtest lies are not on this page, because they come from the data and the design, not the
statistics: using information that wasn't known on the day (look-ahead), and testing only the stocks that survived
(survivorship). They get a page of their own *(coming)*.

*Updated 2026-12-27.*
