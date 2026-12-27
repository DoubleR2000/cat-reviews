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

Dice built **10,000 strategies with no edge at all**, each of 80 trades: trades and market drawn from the very same returns.
**223 of them reached t ≥ 2**, about 1 in 45, just where theory says (1 in 44). The luckiest reached **t = 3.73**,
far past the mark. (We count one side only, t ≥ 2, because a rule claims to make
money, not to lose it, and says which way it trades before the run. Pick the better direction afterwards, and you have run two tests. Counting either side, t ≥ 2 or t ≤ −2, doubles it to 1 in 22. Sections 1 to 5 count one
side; section 6 says when it counts both.)

![The t values of 10,000 strategies with no edge](../../img/learn/dead_strategies.png)

!!! quote "What t measures"
    **t = (average trade − average of the baseline) ÷ √( s²ₜ / nₜ + s²ᵦ / nᵦ )**

    The gap you found, divided by how much such a gap moves around by chance. *s²* is each side's variance, *n*
    its count (Welch's version, which lets the two sides spread differently).

    In sections 2, 4, 5, 6 and 8 there is no baseline to estimate: we compare with zero, and t is just the average trade ÷
    (its spread ÷ √trades). In a real market, compare with the baseline (section 3).

So t ≥ 2 lets about one dead idea in 44 through. For one test, chosen before looking at the results, that's a fair risk. Test 44 ideas, though, and you should
*expect* a winner made of pure noise. Keep that in mind: section 4 comes back to it.

**Try it.** Give Dice ten times the data: `t_value(trades=800, days=2500)`. It's still about 1 in 43. More data makes real
edges easier to see. It doesn't make luck any rarer.

## 2. The rule you picked is the rule that got lucky

You try five versions of a rule (a different lookback, a filter) and keep the best one. Everyone does this.

Dice did the same with five worthless rules, 4,000 times. On the years used to choose, the winner reached t ≥ 2
in **about 1 in 8** runs, about five times the honest rate. That is because choosing *is* testing, and you just ran five
tests. Then the winner traded years it had never seen. It reached t ≥ 2 in **1 in 41** runs, which is luck again,
and its typical t was **−0.01**. In this game the edge didn't fade. It was never there.

That's why we don't judge an idea on the years its author used to find it. We judge it on other years or, now and then, on
other markets. Even that isn't always a clean test. Markets move together:
[the Santa Claus rally](../../reviews/I-063.md) says why its thirteen country indices are not fully fresh. And new years stay new only
once. Look at them, change the rule, look again, and you are choosing on them too.

**Try it.** `out_of_sample(rules=50)`. Fifty versions to choose from, and the winner looks significant about 7
times in 10, before it has traded a single day it wasn't chosen on.

## 3. In a rising market, everything works

A rule that buys stocks makes money. Of course it does: stocks went up.

We built a strong market, rising 0.05% a day (**12.6%** a year before compounding), and Dice picked 500 five-day trades at random. Judged against
zero, Dice looks gifted: about **2 runs in 3** come out "significant". Judged against simply holding that same market
for any five days of the same years, only **28 runs in 2,000** do, about 1 in 71. Luck alone would give 1 in 44, so in this game
the test is a little strict: Dice's own trades are part of the baseline they are compared with, which makes it harder to pass. Some of
the 500 trades share days, but that doesn't loosen this test, because Dice picks its days at random and the baseline shares them too. A rule
whose signals bunch together is another matter (section 6).

!!! quote "The baseline"
    **edge = average trade − average of every window of the same length, same market, same years**

    The only thing left to differ is the rule's choice of days.

[How we test](../../method.md) asks each review to name its baseline before the run. Beating zero proves nothing.

**Try it.** `baseline(drift=0.0002)`: a slower market, about 5% a year. Against zero, Dice still looks gifted in 1 run in 6. Then
`baseline(drift=0)`: a flat market, with nothing to gain. Against zero, 68 runs in 2,000 still pass, about 1 run in 29 and not
1 in 44, because some of the 500 trades share days (section 6). Last, `baseline(runs=20000)`: ten times the runs, and the test against the
baseline settles at 1 in 61.

## 4. Test enough ideas, and one will look brilliant

Back to section 1's 1 in 44. A site like this one tests idea after idea. What happens by the fiftieth?

Dice tested fifty dead ideas at a time, each of 250 trades, in 4,000 batches. In **2,711 of the 4,000 batches**, about two in three,
the best of the fifty reached t ≥ 2. A site that tested fifty unrelated dead ideas and published every t ≥ 2 would announce a
discovery made of noise two times in three. Hold all fifty to **t ≥ 3.09**, our bar for the fiftieth test, and Dice gets through
in **200 batches of 4,000**, about 1 in 20.

![The best t among 50 dead ideas, in 4,000 batches](../../img/learn/best_of_fifty.png)

!!! quote "The rising bar"
    **bar = the t that luck beats only 5% ÷ k of the time, and never below 2**

    *k* counts the tests run so far, this one included (Bonferroni's rule): 2.58 at the tenth, 3.09 at the
    fiftieth.

    The bar is read from the bell curve, which fits when there are a few hundred trades. With 20 or 30, luck beats it
    more often than it should: about one and a half to two times as often at the twelfth bar, two to three times at the fiftieth.

So our bar rises with every test ([How we test, section 7](../../method.md)). It makes Tradeable harder to earn
each time. That is deliberate.

But know what it does not do. We judge each idea once, at the bar of its day, and the early ones faced lower bars. Give fifty dead ideas
each its own bar, in turn, and at least one gets through in **715 batches of 4,000**, about 1 in 6. (Our own first few were held to a flat t ≥ 2, so our odds are a little worse than that.) A rising bar slows luck
down a lot, from two in three to one in six. It doesn't hold it at 1 in 20 for the whole site, and the chance keeps creeping up as we
test more.

The arithmetic is the easy part; the count is the hard part. The bar is only as honest as the *k* behind it. Ours
counts every test the site has judged, related or not, which is stricter than counting only related ones, and an idea
judged on several lines counts once for each. What we can't count are the versions an author tried and threw away before publishing (ten lookbacks × five filters × four
exits is already 200). That is the other reason we judge on data the author didn't use (section 2).

**Try it.** `rising_bar(ideas=100)`. With a hundred dead ideas, the best one reaches t ≥ 2 about 9 times in 10. The bar rises
to 3.29, and lets through only about 1 batch in 19 when all hundred face it. Then `rising_bar(trades=20)`: with 20 trades per idea, the
fiftieth bar lets through 1 batch in 7.

## 5. A high bar has a price: it misses small edges

Section 4 protects you from Dice. It also makes real edges harder to see.

This time we planted a **real** edge: 0.50% a trade, 80 trades, with results that spread by 3% around it (their standard deviation). The bar here is the one for
our twelfth test, t ≥ 2.64; later tests face a higher one. Out of 10,000 tries, the real edge cleared it only **about 1 in 7** times (the formula says 1 in 8). That real
edge was missed six times in seven. With 80 trades, a test like this sees an edge of **1.17%** eight times in ten. To see
the 0.50% edge that often, it needs **436** trades, and that means trades that don't overlap.

!!! quote "The smallest edge a test can see"
    **edge seen 8 times in 10 = (bar + 0.84) × spread ÷ √trades**

    0.84 is how far the typical t must sit above the bar for 8 tests in 10 to clear it.

    An approximation: it treats the trades as independent and the baseline as known exactly. Overlapping trades
    (section 6) or a small baseline make the real smallest edge larger than this. Real returns also have fat and lopsided tails, and we haven't
    measured what those do to it.

So "Avoid" can mean *no edge worth having*, or *too little data to tell*. [How we test](../../method.md) asks each new
review to state, before the run, the smallest edge it can see. Take [I-037](../../reviews/I-037.md). Its test, judged at t ≥ 2, could see an edge
of 1.47% a trade eight times in ten, and the author's years showed 2.18%. It measured 0.00%, give or take about 1%. So an
edge as big as the author's is unlikely, and a smaller one could still hide.

**Try it.** `power(trades=436)`, and the real edge clears the bar about 8 times in 10.

## 6. Twenty trades that are really one

A 20-day hold entered every day for ten years gives 2,500 trades. That feels like a mountain of evidence.

It isn't. Monday's trade and Tuesday's trade share 19 of their 20 days, and ten years hold only about 125 separate 20-day stretches.
On pure noise, the plain t, against zero, called about **2 runs in 3** significant, where the honest rate is 1 in 22. (Here we count either side, t ≥ 2 or t ≤ −2:
overlap inflates both, and 1 in 22 is the two-sided rate.) The Newey–West correction, which counts how much
neighbouring trades move together, brings it to **about 1 in 10**. That's far better, and still more than twice the honest
rate. More years don't mend it: on a hundred years it is still about 1 in 10. Looking further along the line does help. Count
neighbours up to 79 days away in place of 19, and it falls to **1 in 16** on ten years.

!!! quote "Newey–West: the idea, not the full estimator"
    **variance of the average trade ≈ [ variance + 2 × Σ (1 − j ÷ (L + 1)) × covariance with the trade j days
    away ] ÷ n,  j = 1 … L**

    It adds back how much each trade moves with its neighbours, out to *L* days, the near ones weighted most, and
    divides by the *n* trades as the plain version does. *L* = hold − 1 reaches every trade that shares a day, but
    the weights count the far ones too lightly, so the correction falls short. Fix *L* before the run, and check the result at
    longer ones.

When trades overlap, correct for it, keep one trade at a time, or compare with random draws that bunch together the way the trades
do. The last part matters: [I-041](../../reviews/I-041.md) compares its 5- and 10-day windows with 10,000 sets of random days, but those days are
scattered and its signals come in clusters, so those chances are too kind, and this page hasn't measured by how much. Its verdict doesn't rest on them.

**Try it.** `overlap(hold=1)`: no overlap. The plain t is honest again, at 1 in 22. Then `overlap(days=25200)`, a hundred years: 19 days
still gives about 1 in 10, and 79 days gives 1 in 21. It takes about 20 seconds.

## 7. The backtest fills at the close. You won't.

Many backtests buy at the very close that gives the signal, every time, to the cent. But you only know the signal once that price
has printed, and by then you may get another one.

We made fake daily bars, took 1,000 trades of four days, and added an edge of **0.70%** to each trade's result. No commission or
spread is charged. Measured close to close, the average trade beats an ordinary four days by **0.62%** (it isn't 0.70% because
1,000 trades are still a sample). Then we filled the same trades at the
worst prices each bar allowed: bought at the entry day's high, sold at the exit day's low. Now the average trade
**loses 0.85%**, which is 0.97% worse than an ordinary four days at the close (+0.12%). These bars
move **1.66%** from low to high on an average day, more than twice the edge of the whole four-day trade.

This is a stress test, not a forecast. Nobody gets the worst fill every time, and it says nothing about how likely
such fills are. Real fills run from normal (spread, commission, a little slippage) through adverse (late fills, worse prices, your
own order moving the market) to extreme ones like these. Even these are not a limit: an order filled a day late can do worse. An
edge that survives them has some room for slippage. It doesn't show that it survives commissions, or an order large enough to move the price. One that doesn't
survive depends on how well you place your orders. [I-041](../../reviews/I-041.md) runs this test on all 55 of its markets,
and every one of them loses money.

**Try it.** A quieter market, `worst_fills(sd=0.005, gap=0.001, wick=0.001)`. The bars now move 0.58% a day,
and even at the worst fills the average trade beats an ordinary four days, just: +0.11%, before any costs. What matters is the edge set against the range.

## 8. One trade did all the work

An average doesn't tell you who earned it.

We built 79 ordinary trades and **one lucky +25% trade**. That one trade made **50%** of the summed log
return (the box says why we count it that way). Take it out, and the average trade halves, from **0.61%** to **0.30%**, and t drops
from 1.59 to 1.30. Neither reaches 2, so this "strategy" had proved nothing to begin with. And half of its summed log return was one trade.

!!! quote "Where the profit comes from"
    **share of the best k trades = sum of their log returns ÷ sum of all log returns**

    Log returns, so a +25% trade and the −20% that would undo it carry the same weight. Strictly this is a share
    of the summed log return, not of money made. When that sum is near zero the share swings wildly, and when it
    is zero or negative there is no profit to share: our code refuses to compute it then.

Our newer reviews report how much the best 3, 5 and 10 trades (or months) made, and the result without the best 5. That
is a fragility check, not a test: the best trades are picked after seeing the results, so it is reported, never
judged. On SPY since 2018, [I-041](../../reviews/I-041.md)'s best 3 of 80 made 15% of its summed log return,
and without its best 5 the edge is still +0.54% a trade.

**Try it.** `concentration(lucky=0.10)`. A +10% trade is still 30% of the story. Raise it until it makes half: you should land near the +25%
above.

## The ninth lie isn't statistical

A backtest can also lie because of a bug, and no t value can catch that. So most of our rules are written twice, in Python and in
RealTest, and we match the trades of the two. How closely they were matched differs from review to review, and some lines were
run in Python only; each review says what it did.

A match checks the trades. It can't catch what both share: a rule we misread, a wrong price file, or tomorrow's data used in both. It does not by itself check the accounting around them (position sizes, cash, daily equity), and
a portfolio review has to reconcile those too. The RealTest notes will show how *(coming)*.

## What this page can't tell you

Dice's markets are tidy: returns drawn from the bell curve, the same from one year to the next. Real markets have
crashes, regimes and fat tails, and we haven't measured how much those change the numbers here. Don't read ours as the worst case.

These are also tests of trades, not of a portfolio. They leave out commissions, taxes, position sizes, trades held at the same time
and the interest on idle cash. An edge can be real and still earn less than simply holding the market.

And all eight tools judge the past. A rule that passes every one can still stop working when markets change, or when enough people
trade it. That is why we plan to check each Tradeable idea again on new data every year, on its own page.

Two big ways a backtest lies are not on this page, because they come from the data and the design, not the
statistics: using information that wasn't known on the day (look-ahead), and testing only the stocks that survived
(survivorship). They get a page of their own *(coming)*.

*Updated 2026-12-27.*
