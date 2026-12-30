---
code: learn/t_value
---
# Quant notes 2 · Meet Mister t: could it be luck?

Suppose you have to choose between two trading strategies, each of which started with $10,000 ten years ago. You can see below how they have done since. One of them really does make money, while the other belongs to Dice, our worst analyst, who buys and sells at random and has never had an idea.

Which one would you trade? It's worth making your choice before you read on.

<div class="learn-sim" data-sim="lines"></div>

The real one is B. A is Dice, even though A ended higher.

We should admit that we chose Dice's line on purpose, by drawing random lines until one of them looked slightly better than the real strategy. You might think this is unfair, but it is a realistic picture of how a lucky strategy reaches you: somebody looked at many of them, and picked the one that went up. A rising line tells you that money was made, but it can't tell you why.

To answer that question you need a judge, and ours is called Mister t. (We write him with a small t, as statisticians do, and keep the capital T for time.) He only ever considers one thing: **is this result bigger than luck usually makes?** Every review on this site has to go past him.

This page explains how he reaches his verdict. In order, you will see:

- **Why you need him,** and what exactly he is being asked.
- **How he works,** first with a bathroom scale and then with nine trades, which you will judge by hand.
- **Why there is a square root in his sum.** Most books skip this. We don't, because the rest depends on it.
- **How to do it for your own account,** with a spreadsheet.
- **What to do with the answer.**

The only maths you need is plus, minus, times, divide and the square root. The boxes marked *Concept* give you the proper names and the algebra, while the ones marked *Technical note* are closed, and are there if you want the detail. You can skip both the first time, because everything you need to follow the argument is in the text itself.

## 1. Why do you need a judge?

The short answer is that worthless strategies often look good.

To see how often, we created 1,000 of them. By *worthless* we mean that a strategy makes nothing on average, beyond what the same cash would have earned in the bank, and we know this is true of all 1,000 because we made them that way. Each one is ten years of made-up months, each drawn at random and separately from the others, and a typical year lands about 10% above or below its average. (Ten years is long enough to look convincing, and 10% is in our judgement an ordinary size for a trading strategy.) Even so, **47** of them averaged 5% a year or more over ten years, as much as the real strategy above makes on average, and the luckiest turned $10,000 into about **$25,300**, before adding any interest. If you had met that one on its own you would probably have been impressed, although over the next ten years its average is as likely to be below zero as above it.

This would matter less if you were shown all 1,000, but nobody sends you the 953 dull ones. You only see the line that went up, and the person who shows it to you may honestly believe in it.

It follows that "how much did it make?" is the wrong place to start. A better question is this one:

> **If this strategy were worthless, how often would I still see a result this good?**

If the answer is "quite often", then you haven't learned very much yet, but if it is "almost never" you have found something that deserves more of your time. The rest of this page is about replacing "quite often" and "almost never" with a number.

??? note "Technical note: how we made the two lines, and the 1,000"
    All of them are ten years of made-up monthly returns. The real strategy makes 5% a year on average, and a typical year lands about 10% above or below that. The worthless ones have the same ups and downs, around an average of zero.

    We chose 5% for the real strategy because it is a round number and an ordinary size. With a longer record or a bigger profit, fewer worthless strategies would get there. All returns are what is left after taking off what cash would have paid.

    The page draws new random lines each time you press the button, so your count will differ a little. Ours comes from a run you can repeat. Theory says 57 in 1,000, or about 1 in 18. We got 47 in our run, and the gap is itself down to luck.

**Try it.** Press A or B above to give your answer, and then press **Draw 1,000 worthless ones** a few times. The red lines are different each time, but there are always some of them.

## 2. An example without any trading in it

Let's leave the markets for a moment. You step on the bathroom scale, and it says that you have lost 1 kg. Should you be pleased?

To find out, you step on it again, and then a few more times. Within one minute the same scale gives you 80.2, 79.1, 81.0, 80.6 and 79.4, so now you know that the kilo isn't news, because this scale moves by a kilo or more when nothing at all has changed. On a hospital scale that never moves by more than a few grams, the same 1 kg would be real.

Notice that you didn't judge the kilo on its own, but compared it with how much the scale normally jumps.

There is also something else you can do, even with a poor scale. If you weighed yourself fifty times this week and fifty times next week, and compared the two averages, the high readings and the low readings would mostly cancel, and a change of 1 kg would then be hard to miss.

So there are three things that matter, and each of them has its equivalent in trading.

**Table 1: The three things Mister t looks at**

| On the scale | In trading |
|---|---|
| How big is the change? | How much does an average trade make? |
| How much does the scale jump? | How far do single trades land from that average? |
| How many times did you weigh? | How many trades are there? |

A big change, a steady scale and many weighings should make you believe the result, whereas a small change, a jumpy scale and two weighings should not. Mister t does nothing more than put these three things into one number.

**Try it.** Next time you are near a bathroom scale, step on it five times in a row and write down the readings. The jump you see there is what we are now going to measure in trades.

## 3. Judging nine trades by hand

Suppose you have made nine trades, with these results in %:

**+3, −1, +3, −1, +1, +3, −1, +3, −1**

With $10,000 in each trade you have made $900, but is that skill, or could Dice have done it? This is a contrived example, in which we made up the numbers and picked them so that every sum comes out easily. Real trades are messier, but the method is exactly the same.

There are three steps, one for each row of table 1.

**Step one: the average.** The nine trades add up to 9, so on average you made **+1% a trade**.

**Step two: how much do the trades jump?** Measure how far each trade landed from that average. The +3s are 2 away, the −1s are also 2 away but on the other side, and the +1 is right on it.

If we simply added these distances, the ones above would cancel the ones below, so to avoid that we square each of them first: 2 × 2 = 4. Eight trades give 4 each and one gives 0, which adds up to 32.

Next we share the 32 out. You would expect to divide by nine, but we divide by one less, which is 8, because we worked out the average from these same nine trades and so they sit slightly closer to it than they should. This gives 32 ÷ 8 = 4, and then we undo the squaring: √4 = 2. So a typical trade lands about **2%** from the average, and we'll call this the **scatter**.

**Step three: how far can luck move the average of nine trades?** It moves an average less than it moves a single trade, because good and bad luck partly cancel. To find out how much less, divide by the square root of the number of trades: √9 = 3, and 2% ÷ 3 = **0.67%**. For now please take the square root on trust, as the next section explains where it comes from.

This 0.67% is **luck's usual swing**. To see what that means, we made up nine worthless trades with this scatter, and did it 100,000 times. In 68,305 of them the average landed within 0.67% of zero, which is about two times in three. The rest of the time luck went further.

You now have everything you need for the verdict. You made 1% a trade, and luck's usual swing is 0.67%:

**1 ÷ 0.67 = 1.5**

This is t, and it means that your result is one and a half times what luck usually makes.

Is that a lot? Not really. Of those 100,000 worthless sets of nine trades, 8,553 reached a t of 1.5 or more, which is about **1 time in 12**. (A spreadsheet has the exact answer: `=T.DIST.RT(1.5,8)` is the share of worthless records that get to 1.5 or beyond, and it gives 0.086. The 8 is again one less than the number of trades. Like our made-up trades, the formula assumes that the trades are separate from each other, and that very big wins and losses are rare. The next lesson shows what happens when they aren't.) So you can't say that it's skill, but you can't say that it isn't either, because nine trades are not enough to decide.

!!! quote "Concept: the t value"
    **t = average ÷ (scatter ÷ √number of trades)**

    You will meet these things elsewhere under their proper names:

    - The *scatter* is the **standard deviation**.
    - *Luck's usual swing* is the **standard error**.
    - The answer is the **t value**, or t statistic.

    It was worked out by William Gosset, who worked for the Guinness brewery and had to draw conclusions from very few samples of barley. He published it in 1908 under the name "Student".

**Try it.** Change the first trade from +3 to **+12**. Your average doubles, from 1% to 2%. What do you think happens to t? Work it out before you open the answer.

??? note "The answer"
    It goes **down**, from 1.50 to 1.43. The average doubled, but the scatter more than doubled, from 2% to 4.18%. One huge trade certainly makes you richer. It doesn't make the result easier to believe, because that trade could be the one lucky one.

## 4. Why the square root?

If you only want to use t, you could skip this section, but we would rather you didn't. The square root turns up everywhere in trading: in risk, in Sharpe ratios, and in how much history you need. Once you have seen where it comes from, you won't have to memorise any of them.

First let's check that it is true. Every trade in the experiment below is worthless, and each dot is the average of some of them, with 5 trades behind each dot in the top row, then 20, 80 and 320. We go up four times at each step because this makes the pattern easy to see. A single trade has a scatter of 3%, which is just a round number, and any other would give the same picture.

<div class="learn-sim" data-sim="sqrtn"></div>

As you would expect, the more trades there are in each average, the closer it stays to zero. What you might not expect is how slowly this happens, because each row has **four times** the trades of the one above, but its dots spread only **half** as far.

### Follow one coin

To see why, we need something far simpler than a market, so that you can check every step in your head.

Toss a coin, where heads you win $1 and tails you lose $1. After one toss you are $1 away from where you started, but will you be $4 away after four tosses? Only 1 time in 8. Four coins can fall in 2 × 2 × 2 × 2 = 16 ways, and only two of those, four heads and four tails, take you that far. Although the tosses mostly cancel, at least in part, they often don't cancel completely. So how far do you typically get?

Suppose you are currently **$3 ahead**, and you toss again. You go to $4 or to $2, equally often, and since the average of 4 and 2 is 3, on average the toss took you nowhere.

Now look at the same toss using **squares**. You were at 3 × 3 = 9, and you go to 4 × 4 = 16 or to 2 × 2 = 4. The average of 16 and 4 is **10**, so on average the square went up by **1**.

Perhaps this only works because we picked 3? Let's try $5 ahead, where the square is 25. You go to $6 or to $4, so the square goes to 36 or to 16, and as the average of those is **26**, it is up by 1 again. From zero you go to +1 or to −1, both of which have a square of 1, so once more it is up by 1.

**Wherever you are standing, one more toss adds exactly 1 to the average square.**

This makes life very simple, because four tosses give an average square of 4, nine tosses give 9, and a hundred give 100. But these are squares, and not dollars. To get back to dollars you have to undo the square, and that gives you the distance you typically end up from where you started:

- After 4 tosses: √4 = **$2** away
- After 9 tosses: √9 = **$3** away
- After 100 tosses: √100 = **$10** away

By "typically" we mean exactly this: square every distance, take the average, and undo the square. It is the same way that we measured the scatter in section 3. It isn't quite the plain average of the distances, which is a little smaller ($1.50 after four tosses), but both grow in the same way: four times the tosses takes you about twice as far.

That is where the square root comes from. **Luck adds up in squares, but we count our money in dollars.** The root takes you from one to the other.

### The same thing as a picture

There is also a picture behind this, which you probably met at school. (If the coin was enough for you, go straight to "What this means for your trades".) If you walk 3 steps east, and then 4 steps north, you have taken 7 steps, but you are only 5 from home. The second walk went *sideways*, at a right angle to the first, so it didn't take you any further east, but it didn't bring you back west either. In this situation the squares add up: 9 + 16 = 25, and √25 = 5.

Luck does the same sum. Nine tosses take you a typical 3 from home, and sixteen tosses take you a typical 4. If you do one after the other you have made 25 tosses, and that takes you not 7 from home but 5, because 9 + 16 = 25, and √25 = 5.

So we can draw luck as a walk. A real coin only goes up and down, but its *typical distance* grows just as if **every toss were a step sideways**, at a right angle to everything that came before. The reason is the one you saw above: half the time a toss pushes you further out along the line from home, and half the time it pushes you back along it, so on average it moves you neither way *along that line*. On a map, a step that takes you neither towards home nor away from it is a step at a right angle. Its own length still counts, however, and that is the 1 that every toss adds to the square.

A real profit is different, because it is a step *forward*. You can add both kinds of step here, one at a time:

<div class="learn-sim" data-sim="spiral"></div>

The green line is profit, which goes straight on, so nine steps take it nine away. The other line is luck, and because each step is at a right angle to the line home it winds around, so that after nine steps it is only three away.

The picture also shows what could go wrong. Suppose that a good day made the next day slightly more likely to be good, so that a new step would, on average, help a little. It would then point partly forward, like the profit, and luck would get further from home than the square root says. This does happen in real trading, and we come back to it in the next lesson.

### What this means for your trades

Let's return to your nine trades. Their luck doesn't add up to nine times the luck of one trade, but to three times. To get the average you share that between nine trades, and since three shared between nine is one third, we divided the scatter by 3.

Your profit behaves differently. If it is real, then nine trades make nine times as much as one, and when you share that between nine trades the average stays where it was.

All of this relies on the trades being separate, so that what happened in one tells you nothing about the next. The next lesson shows what goes wrong when they aren't.

So as your record gets longer, **the profit stays, and the luck shrinks.** Unfortunately it shrinks slowly: to make it half as big, you need four times as many trades.

!!! quote "Concept: the square root in algebra"
    Write *s* for the scatter of one trade and *n* for the number of trades.

    **The coin.** You are at *d*. The next toss takes you to *d + 1* or *d − 1*. Their squares are *d² + 2d + 1* and *d² − 2d + 1*. When you average the two, the *2d* cancels, because the toss is as likely to go one way as the other. You are left with *d² + 1*. The *2d* is the part of luck that cancels, and the 1 is the part that can't.

    **The trades.**

    1. The same works for trades of any size, provided that they don't influence each other. Each one adds *s²*, so the total has a squared scatter of *n × s²*.
    2. So the total has a scatter of *√n × s*. For the coins *s* is $1, and four tosses give √4 × $1 = $2.
    3. The average is the total ÷ *n*, so its scatter is *√n × s ÷ n = s ÷ √n*.

    **The assumptions.** Every trade comes from the same strategy with the same habits, and no trade affects the next. If trades overlap, or good days follow good days, then the first step fails and the swing you work out is too small. The next lesson shows by how much.

??? note "Technical note: the sixteen ways four coins can fall"
    One way gives +$4 and one gives −$4. Four ways give +$2 and four give −$2. Six ways give $0. Square them, as we did with the trades: 16 + 16 + 8 × 4 + 0 = 64. Divide by the 16 ways to get 4, and take the root: **$2**. There is no need to divide by one less this time. We know that the true average of a coin is zero, so we didn't have to measure it.

    There are two ways to measure a "typical distance". If you average the plain distances, you get $1.50 for four tosses and $3.14 for sixteen. If you average the squares and take the root, you get $2 and $4. They tell the same story: four times the tosses takes you about twice as far. We use the second, both here and for the scatter, because squares add up exactly at every toss and plain distances don't.

    For the dots, one worthless trade has a scatter of 3%. In a run of 4,000 averages per row, the scatter of the averages was 1.35%, 0.66%, 0.34% and 0.17%. The formula says 1.34%, 0.67%, 0.34% and 0.17%.

**Try it.** Move the sliders below. First double the average. Then put it back, and multiply the number of trades by four instead, from 80 to 320. Both have the same effect on t.

<div class="learn-sim" data-sim="calc"></div>

## 5. Working out t for your own account

In practice few of us have nine tidy trades, and you are more likely to have a column of daily returns, or a report from your broker with a Sharpe ratio in it. Mister t can use either of them. (If you never open a spreadsheet, ignore the formulas below and just follow the last column.)

The **Sharpe ratio** measures how much you made for the risk you took. It is what you made in an average year, above what cash paid, divided by the scatter of a year. (Use the plain average of the returns, as we do below. Many reports print the compound growth rate instead: the steady yearly rate that would have taken you from the first dollar to the last. It is lower.) If you compare that with table 1, you will see that it contains the first two of Mister t's three things, which are how much you make, and how much it jumps. The only one missing is **how many**.

Table 2 goes all the way from a column of returns to t. The numbers come from [a made-up account](https://github.com/DoubleR2000/cat-reviews/blob/main/learn/t_value/returns.csv) with ten years of daily returns, which you can download if you want to follow along. Column A has the date, B has the day's return, and C has what the same money would have earned that day in cash. We assumed that cash pays 2% a year, which is a round number. (Ten years here means 2,520 trading days, at 252 a year. The made-up dates skip the weekends but not the holidays, so they stop a little early, in August 2025.)

**Table 2: From daily returns to t in eight steps**

| Step | In your spreadsheet | You get |
|---|---|---|
| 1. Take off cash | D2: `=B2-C2`, copied down | what you earned for the risk |
| 2. Average day | F1: `=AVERAGE(D2:D2521)` | 0.0198% |
| 3. Scatter of a day | F2: `=STDEV.S(D2:D2521)` | 0.6299% |
| 4. Average year | F3: `=F1*252` | 5.00% |
| 5. Scatter of a year | F4: `=F2*SQRT(252)` | 10.00% |
| 6. Sharpe | F5: `=F3/F4` | 0.50 |
| 7. Years | F6: `=COUNT(D2:D2521)/252` | 10 |
| 8. **t** | F7: `=F5*SQRT(F6)` | **1.58** |

(The spreadsheet keeps more decimals than we print. If you multiply 0.0198% by 252 by hand, you get 4.99%.)

A few of these steps deserve an explanation.

**Why take off cash?** You could have earned that part without trading at all, so it can't be evidence that your trading works. Not everybody does this, however, and we come back to it in a moment. (Beating cash is also not the same as beating the market, which is a question for the next lesson.)

**What about costs?** Take them off too, before you start, so that column B has what you really kept after commission and everything else you pay to trade. A small profit on many trades can have a high t before costs, and still lose money after them.

**Why keep the days when you held nothing?** They are part of your record, and if you leave them out you are pretending that you were always invested. For such a day, write what cash paid in both B and C, or 0 in both. Either way the day counts as zero, because your trading neither made nor lost anything.

**Why 252 in one row, and √252 in another?** There are about 252 trading days in a year. The profit from each day adds up, so a year has 252 times the profit of a day, whereas the luck of each day partly cancels, like the coins, so a year has only √252 times the scatter of a day, which is about 16 times. As with the trades, this needs each day to be separate from the one before.

**Why bother with a year?** So that you can compare. Measured per day, the Sharpe ratio of this account is 0.03, and hardly anybody has a feeling for whether that is good, but per year it is 0.50, and you can put that next to any other strategy. Mister t himself doesn't mind which you use. If you work straight from the days, with `=F1/(F2/SQRT(COUNT(D2:D2521)))`, the answer is also **1.58**.

**Do more rows give you more proof?** No, and this surprises many people. If you read the same ten years as 120 months instead of 2,520 days, you have far fewer rows. The days give t = 1.58, the months 1.62. The two are nearly the same because it is the same ten years, and so the same evidence. Only more years will help you, or more separate trades.

### The two Sharpe ratios

There is a trap here, which is that two people can look at the same account and quote two different Sharpe ratios, while both of them call it "the Sharpe". The first has taken off what cash paid, and the second hasn't.

Our made-up account made 7% a year in total, of which cash paid 2%. The scatter is 10%.

**Table 3: The same account can have two Sharpe ratios**

| | The sum | Sharpe | t after 10 years |
|---|---|---|---|
| Cash taken off | (7% − 2%) ÷ 10% | **0.50** | 1.58 |
| Cash left in | 7% ÷ 10% | **0.70** | 2.21 |

Nothing about the trading is different between the two rows, yet only one of them gets past 2. The reason is that they ask Mister t different questions. With cash left in, he is asked whether *the account* made more than nothing, which it did, although part of that was the bank paying interest. With cash taken off, he is asked whether *the trading* added anything, and that is what we want to know.

The effect is largest for quiet strategies. Suppose that cash pays 4%, and a fund makes 4.5% with a scatter of only 1%. With cash left in, its Sharpe ratio is 4.5, which looks exceptional, but with cash taken off it is 0.5, which is ordinary, because nearly all of the first number came from the bank.

In the years when interest rates were close to zero, the two were almost the same, so it didn't matter much which one you used, but when cash pays 4% it matters a great deal.

So which one should you use? Our advice is to **take cash off**, as William Sharpe did when he proposed the ratio in 1966. (He called it the *reward-to-variability ratio*. His own name stuck later.)

There is one exception. A futures strategy asks only for a deposit, and one that buys some shares and bets against others for the same amount needs little cash too. You still need the rest of the money behind it, to cover the losses, but it can sit in the bank and earn interest. If the results show only the gains and losses of the trades, then that interest was never in them. Taking it off anyway would make the strategy look worse than it is.

In practice, whenever somebody shows you a Sharpe ratio, ask which of the two it is.

### Where does the time go?

One thing in table 2 may have puzzled you, which is that in section 3 we *divided* by a square root, but in step 8 we *multiply* by one. Which is right?

Both are, because it is the same square root. Let's take 16 years this time, since √16 is exactly 4, and suppose that you make 5% a year with a scatter of 10%.

- **In %:** luck's usual swing in your average year is 10% ÷ √16 = 2.5%. You made 5%, so t = 5 ÷ 2.5 = **2**.
- **As a Sharpe ratio:** divide both of those numbers by the 10% scatter. Your 5% becomes a Sharpe ratio of 0.5. Luck's 2.5% becomes 0.25, which is 1 ÷ √16. So t = 0.5 ÷ 0.25 = **2**.

The time starts at the bottom of the sum, inside luck's swing: with more years, the swing is smaller. We then divide *by* that swing, and dividing by a quarter is the same as multiplying by four. So the √16 ends up on the top:

**t = Sharpe × √years**

Here that is 0.5 × 4 = 2, which is the same answer.

!!! quote "Concept: t and the Sharpe ratio in algebra"
    t = average ÷ (scatter ÷ √T) = (average ÷ scatter) × √T = **Sharpe × √T**

    **T has to be counted in the same unit as the Sharpe ratio.** A yearly Sharpe goes with years: 0.50 × √10 = 1.58. A daily Sharpe goes with days: 0.0315 × √2,520 = 1.58. If you mix the two, and use a yearly Sharpe with 2,520 days, you get 25. If you ever see a t of 25, this is the first thing to check.

??? note "Technical note: is 1 ÷ √T exact?"
    For the question we are asking, it is a very good approximation. The scatter is itself an estimate from the same data, and this adds a little uncertainty. Andrew Lo, a finance professor at MIT, worked out how much. The swing of a measured Sharpe ratio is √((1 + ½ × Sharpe²) ÷ T), where the Sharpe and T are both counted per day, or per whatever period your rows are. If the strategy is worthless then its true Sharpe is zero, and the *½ × Sharpe²* disappears. It hardly matters here in any case: the daily Sharpe of this account is 0.03 and T is 2,520, so t stays at 1.58.

    There is a more important warning in Lo's paper. Multiplying by √12 or √252 is only right when each period is independent of the last. In his sample of hedge funds, smooth returns that followed each other made one yearly Sharpe 65% too high. The next lesson comes back to this.

**Try it.** Look at the report from your own broker. If it gives a yearly Sharpe ratio, multiply it by the square root of the number of years, and you have your t. Check two things in the small print first: that the ratio is yearly, and that cash was taken off. If you have a file of returns, [the guide](https://github.com/DoubleR2000/cat-reviews/blob/main/learn/t_value/README.md) shows how to run `my_t.py`, which does the same sum for your own numbers, and prints it step by step.

## 6. What should you do with the answer?

You now know how to calculate t, but a number is only useful if you know what to do with it. Let's start by seeing how far luck can get without any help, by sending Mister t one worthless strategy after another.

<div class="learn-sim" data-sim="dead"></div>

About **1 in 6** reaches a t of 1. About **1 in 44** reaches 2, and about **1 in 32,000** reaches 4. So the first steps are easy for luck, but it then becomes rare very quickly.

### Where does 1 in 44 come from?

We will use this number again and again, so you shouldn't have to take it on trust. There are two ways to get it, and they give almost the same answer.

**The first way is to count.** We made up 100,000 strategies that we know are worthless, each with ten years of monthly results, and worked out t for every one of them. Luck alone took **2,317** of them to a t of 2 or more, and 100,000 ÷ 2,317 is about 43. The experiment above does the same with 10,000 strategies. They have only 80 trades each, and with fewer trades luck gets further, so your own count will be around 1 in 41.

**The second way is to calculate.** Look at the shape that the experiment draws. Most of the worthless strategies are piled up around zero, and there are very few at the edges, because good and bad luck mostly cancel over many trades. This shape is called the **bell curve**. It appears whenever you add up many separate pieces of luck, as long as no single piece is big enough to decide the total.

Mathematicians worked out long ago how much of the bell curve lies in each part. Remember that a t of 2 means two of luck's usual swings above zero. Then it takes three steps:

1. About 95.45% of worthless strategies end within two swings of zero, on one side or the other. That leaves 100 − 95.45 = **4.55%** further out.
2. Half of those are big losers and half are big winners. Only the winners reach a t of +2, and 4.55 ÷ 2 = **2.275%**. (We count the winning side only, because a strategy claims to make money. Books often count both sides, and then it is twice as common, 1 time in 22.)
3. 100 ÷ 2.275 is about **44**, so it happens 1 time in 44.

You can check it in a spreadsheet: `=1-NORM.S.DIST(2,TRUE)` gives 0.02275. The function tells you how much of the bell curve lies below 2, so 1 minus that is the part above. The other two numbers come from the same curve, with 1 or 4 in place of the 2.

**With few trades, luck gets further than this.** You have only a handful of trades to measure the scatter with, and when they happen to lie close together the scatter comes out too small, and t too big. With the nine trades of section 3, luck reaches a t of 2 about 1 time in 25, not 1 in 44, and a t of 4 about 1 time in 500, not 1 in 32,000. For a short record use the formula from section 3, `=T.DIST.RT(t, trades − 1)`. From about a hundred trades on, the two nearly agree for a t of 2, although for a t of 4 it takes many more.

So 1 in 44 is not a law about markets. It is what luck does when there are many trades, each separate from the others, and none so big that it decides everything. Real trades often break those conditions, and the next lesson measures what happens to the 44 when they do.

### What to do at each t

Table 4 shows how we would use this. You will notice that it doesn't say "buy" anywhere, and that is because t doesn't either.

**Table 4: What each answer is good for**

| He says | Luck gets at least this far | What we'd do next |
|---|---|---|
| **1 or less** | 1 time in 6, or more often | There is no sign of anything yet. Look for more history, or for another idea. |
| **Between 1 and 2** | somewhere in between | Wait, or find more history. Don't adjust the rule until t goes up, because that only gives luck more tries. |
| **About 2** | 1 time in 44 | If it was the only version you tried, take it seriously enough to test it again, with nothing changed, on years or markets it has never seen. |
| **4 or more** | 1 time in 32,000 | It's hard to blame luck. Look for a mistake instead: a price you couldn't have known, a cost left out, or thousands of versions tried before this one. |

The middle column is for one version, tried once, with plenty of trades. If you tried many versions, luck had many chances: with 100 worthless ones, the best of them reaches a t of 2 about 9 times in 10. It reaches even a t of 4 about 1 time in 320, because each of the 100 has 1 chance in 32,000, and 32,000 ÷ 100 is 320. The next lesson shows how much more to ask for.

Why these three numbers? A t of 1 is luck's own usual swing. The 2 is a habit, because in 1925 the statistician Ronald Fisher found it a convenient place to draw a line, and it has stayed there ever since. Don't take it too literally, as nothing special happens between 1.9 and 2.1. And 4 is simply far beyond both.

Do you remember the two lines at the top of this page? We can now send both of them to Mister t.

- **B, the real one,** had a Sharpe ratio of 0.49 over its ten years, so t = 0.49 × √10 = **1.55**. Luck gets that far about 1 time in 17. (`=1-NORM.S.DIST(1.55,TRUE)` gives 0.061, and 1 ÷ 0.061 is about 17.)
- **A, which is Dice,** had 0.59, so t = 0.59 × √10 = **1.87**. Luck gets that far about 1 time in 33.

So Mister t would have preferred Dice. He isn't broken: neither of them reached 2, so he wouldn't have passed either. And his 1 in 33 is for one strategy, tried once, while we drew many lines and showed you one that beat the real strategy. That is what trying many versions does to a t. So **nobody could have told them apart by looking**, and if you chose the wrong one, you did nothing wrong.

### Two ways to misunderstand him

**"He said 2, so there is only 1 chance in 44 that it's luck."** This is a very common mistake. The 1 in 44 is how often a **worthless** strategy gets this far, which is not the same as the chance that **yours** is worthless. If you test 44 worthless ideas, you should expect one of them to reach 2, and it will still be worthless. How likely yours is to be worthless depends on how many of the ideas you test are any good, which t can't know. The next lesson counts an example in which about 3 in 10 of the ideas that pass are worthless, and not 1 in 44.

**"He said 1.2, so it doesn't work."** This is wrong too, because the strategy may be real, but with too little data to show it. How much data would be enough depends on how good the strategy is.

**Table 5: It takes a long time for an ordinary strategy to prove itself**

| Yearly Sharpe | Years needed |
|---|---|
| 0.3 | 44 |
| 0.5 | 16 |
| 1 | 4 |
| 2 | 1 |

The table shows the years a real strategy needs before its typical t is 2. By *typical* we mean the middle one: half of such strategies get more, and half get less. The Sharpe ratio in the first column is the strategy's true one, which nobody ever sees. The one you measure will be somewhat above or below it, because luck is in it too. It is the formula from section 5 turned around: years = (2 ÷ Sharpe)².

So even after all those years, half of them still fail. We ran **4,000** real strategies with a Sharpe ratio of 0.5 for 16 years, and **2,024** of them reached 2, while the others were just as real, but Mister t couldn't see it yet.

Which row of the table applies to you? Probably one near the top, where the Sharpe ratios are low, since Robert Carver, who managed systematic strategies at a large hedge fund, thinks that a realistic Sharpe ratio for one rule in one market is around **0.3**. That is the row with 44 years in it.

This may sound discouraging, but there are two practical lessons in it. Firstly, test a rule on many markets if you can, rather than waiting 44 years for one of them. (Markets that move together count for less than their number, because ten share indices over the same years are nothing like ten separate tests.) Secondly, don't throw an idea away just because five years of it look dull.

??? note "Technical note: Carver counts the years another way"
    He let made-up strategies run until they first passed, and averaged how long that took: 37 years for a Sharpe ratio of 0.3, 20 for 0.5, 6 for 1 and 1.4 for 2. We ask how long it takes until half of them have passed. The two sets of numbers don't match line by line, and they shouldn't. The conclusion is the same: decades for an ordinary rule, and a few years for a very good one.

??? note "Technical note: how close the count comes to the bell curve"
    The 1 in 6, 1 in 44 and 1 in 32,000 above are the bell curve's own numbers. Of the 100,000 worthless strategies, with 120 months each, 15,830 reached 1, 2,317 reached 2 and 6 reached 4. The curve itself gives 15,866 and 2,275, so the first two are close. For a t of 4 it gives only about 3, but 120 months are not yet enough for the curve to be right so far out. The formula for short records, `=T.DIST.RT(4,119)`, gives 1 in 18,000, which is between 5 and 6 out of 100,000, and we counted 6. With few trades, luck gets further than the bell curve says. This is why nine trades reached 1.5 about 1 time in 12, and not 1 in 15.

**Try it.** Press "Throw again" a few times and watch the luckiest strategy. There is always a luckiest one, and it always looks like a discovery.

## Key points

- **t is how much you made, divided by how far luck usually moves it.**
- **There are two ways to get it.** From trades it is the average ÷ (scatter ÷ √trades). From a Sharpe ratio it is Sharpe × √years, with what cash paid taken off first.
- **Luck shrinks slowly.** To make it half as big, you need four times the record.
- **Good strategies often fail the test,** simply because there isn't enough data yet.
- **He answers one question only:** is this bigger than luck usually makes? He doesn't say that a strategy is real, that it beat simply holding the market, that it is worth trading, or that it will continue. Nor does he say how much you could lose, or how much money to put in.

You can now put a number on any result you are shown, including your own. We suggest starting with the one you are proudest of.

There is one last warning, which is that this page was kind to Mister t. Every trade was separate from the others, every strategy was tried only once, and nothing terrible was waiting to happen, but real trading isn't like that. The next lesson, [**When Mister t gets it wrong**](t-traps.md), takes these comforts away one at a time, and shows you a losing strategy that he passes again and again.

## Where this comes from

Every simulated number here comes from [learn/t_value](https://github.com/DoubleR2000/cat-reviews/tree/main/learn/t_value). It needs no prices, and it always starts from the same random numbers, so you get the figures we print. The experiments on this page draw new random numbers each time, so theirs differ a little.

- Student (William Gosset), "The Probable Error of a Mean", *Biometrika* 6(1), 1908, [doi:10.1093/biomet/6.1.1](https://doi.org/10.1093/biomet/6.1.1).
- William F. Sharpe, "Mutual Fund Performance", *Journal of Business* 39(1), 1966, [doi:10.1086/294846](https://doi.org/10.1086/294846). The ratio, with what cash pays taken off.
- Robert Carver, *Systematic Trading*, Harriman House, 2015, chapters 2 and 3. The 0.3, and the years.
- Ronald A. Fisher, *Statistical Methods for Research Workers*, Oliver & Boyd, 1925.
- Andrew W. Lo, "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4), 2002, [doi:10.2469/faj.v58.n4.2453](https://doi.org/10.2469/faj.v58.n4.2453).
- Campbell R. Harvey and Yan Liu, "Backtesting", *Journal of Portfolio Management* 42(1), 2015, [doi:10.3905/jpm.2015.42.1.013](https://doi.org/10.3905/jpm.2015.42.1.013). It gives the link between t and the Sharpe ratio, and warns what many tries do to both.
