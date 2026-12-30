---
code: learn/t_value
---
# Quant notes 3 · When Mister t gets it wrong

Suppose someone shows you their trading record, which covers five years, or sixty months. The average month made 1%, with a scatter of 1%, so a typical month lands within about 1% of the average. About ten of the sixty months lost a little, but there isn't a single really bad one in it.

You have read [the last lesson](t-value.md), so you know what to do. Luck's usual swing is 1% ÷ √60 = 0.13%, and when you divide 1 by 0.13 you get a t of about **7.7**.

With sixty months, luck takes a worthless strategy to a t of 4 about 1 time in 11,000 (`=T.DIST.RT(4,59)`).

Your 7.7 is nearly twice as high as 4, so surely it can't be luck. Would you put $10,000 into it? It's worth deciding before you read on.

But there is something the record doesn't show you, because it hasn't happened yet. Over the long run this strategy **loses money**. On average it loses $8 a month for every $10,000 you put in, and one day it will take $3,500 of them in a single month. We will meet it properly in section 4, where you can run it yourself.

Mister t didn't lie to you. He was asked whether the result is bigger than luck usually makes, and he can only judge the evidence that is put in front of him. In the last lesson we were careful to give him good evidence: there was only one try, the trades were separate, and nothing terrible was waiting to happen. In real life you can't rely on any of that.

This page covers:

- **What he can't tell you,** even when everything has been done properly (section 1).
- **Four ways to fool him:** too many tries, trades that aren't separate, a loss that hasn't happened yet, and one lucky day (sections 2 to 5).
- **Two questions he was never asked:** whether the strategy still works, and whether it is worth having (sections 6 and 7).

At the end, sections 2 to 7 become six questions on one card, which you can print and use before you believe any t. As before, the *Concept* boxes have the maths and the *Technical notes* have the detail, and you can skip both the first time.

## 1. He passed it. Does that mean it's real?

Let's begin with the best possible case, in which your test was done properly, and your idea has passed, with a t of 2 or more. What are the chances that it is real?

In the last lesson we counted how often luck gets that far. We made up 100,000 worthless strategies, and 2,317 of them reached a t of 2, which is about 1 in 43. The bell curve, which describes luck when there are plenty of trades, gives **1 in 44**, and that is the figure we will use. ([The last lesson](t-value.md#where-does-1-in-44-come-from) works it out in three steps.)

So most people answer 43 in 44. It sounds reasonable, but it is wrong, and the easiest way to see why is to count.

We can't use real trading ideas for this, because we would never know which of them were truly good. So we made up 1,000 ideas instead, of which 100 are real and 900 are worthless. We know which is which, but you don't, and you send all of them to Mister t. Then we did the same again with new ideas, 1,000 times over, so that no single lucky round decides the answer.

Why 100? It's our own choice, and we wanted a mix that is neither hopeless nor easy. We gave each idea 80 trades, as many as the review in section 5, and we made the real ones just strong enough that their typical t is 2. As you saw at the end of the last lesson, this means that half of them get to 2 and half don't.

<div class="learn-sim" data-sim="baserate"></div>

On average about **72** pass. **50** of those are real and **22** are worthless. (The other 50 real ones fell short of 2, as we expected.) So among the ideas that he passed, about **3 in 10** are worth nothing at all, which is a long way from 1 in 44.

That is for all 72 taken together, including those that went far past 2. An idea that only *just* gets to 2 does worse: in this mix, more than half of those are worthless. (Luck often gets just past 2 but hardly ever to 3, while a real idea of this strength gets to 3 about 1 time in 6. So the ones just past the line have the most luck among them.)

What went wrong? Nothing did, as Mister t let through roughly 1 in 44 of the worthless ideas, just as he promised: 1 in 44 of 900 is about 20. (We got 22 because each idea has only 80 trades, and with few trades luck gets a little further.) The problem is that there were nine times as many worthless ideas as real ones, and a small share of a large crowd is still a lot of people.

### Two questions that sound the same

It's worth stopping here, because most of the confusion about t comes from mixing up two questions. Table 1 shows where all of the 1,000 ideas ended up.

**Table 1: The same 22 ideas answer two different questions**

| | Passed | Failed | All |
|---|---|---|---|
| **Worthless** | **22** | 878 | **900** |
| **Real** | 50 | 50 | 100 |
| **All** | **72** | 928 | 1,000 |

- **Question one: if an idea is worthless, how often does it pass?** Read *along* the top row. There are 900 worthless ideas, and 22 of them passed: 22 ÷ 900 is about 1 in 41, or 1 in 44 when there are plenty of trades. This is the question that Mister t answers, and the answer is called the **p-value**. For a t of 2 it is 1 in 44, and a higher t has a smaller one. (As in the last lesson, we count only the winning side. Many books count both sides, and then a t of 2 is 1 in 22.)
- **Question two: if an idea passed, how often is it worthless?** Read *down* the first column. There are 72 ideas that passed, and 22 of them are worthless: 22 ÷ 72 is about 3 in 10. This is what you really want to know, and its proper name is the **false discovery rate**.

The 22 is the same in both. What changes is the group you compare it with: all the worthless ideas, or all the ideas that passed.

Here is the same thing away from trading. Nearly all professional basketball players are tall, but very few tall people are professional basketball players. Nobody mixes those two up, because we all know that there are many tall people and few professionals. With trading ideas it is much easier to get wrong, because nobody tells you how many worthless ones there were.

So when Mister t says "1 in 44", he has started from the worthless ideas. You are standing at the other end, holding an idea that has passed. **To get from his question to yours, you also need to know how many of the ideas were worthless to begin with.**

### It depends on what you started with

This means that the answer depends on the mix of ideas you started with. In table 2 we change the mix, but leave everything else as it was.

**Table 2: The fewer real ideas there are, the less a pass is worth**

| Real ideas among the 1,000 | Worthless ones among those that pass |
|---|---|
| 10 | about 5 in 6 |
| 100 | about 3 in 10 |
| 500 | about 1 in 21 |

(We counted these in the same way, with 80 trades for each idea.) It's the same t and the same judge in every row, but the meaning goes from "probably worthless" to "almost certainly real".

So which row are you in? It depends on where your idea came from. If a computer found the rule by trying everything it could think of, you are probably nearer the first row, but if there is a good reason why the rule should work, and why somebody would keep paying you for it, you may be in a better one. Nobody knows the true mix for trading ideas, however, and that includes us.

**So he can't guarantee anything. He tells you how surprising the result is. What you should believe also depends on how likely the idea was before you tested it.**

!!! quote "Concept: from the first question to the second"
    Of the ideas that pass, the worthless share is

    **worthless that pass ÷ (worthless that pass + real that pass)** = 22 ÷ (22 + 50) = 0.31

    Textbooks reach the same answer with a formula called Bayes' rule, which turns the first question into the second one.

??? note "Technical note: how we made the 1,000 ideas"
    The real ones are as strong as the strategy in the last lesson that had a Sharpe ratio of 0.5 for 16 years. A stronger edge would be found more often, and then fewer of the ideas that pass would be worthless.

    Our figures are averages over the 1,000 rounds, so your own count will differ a little.

**Try it.** Tick the box in the experiment, and Mister t asks for a t of 2.64 instead of 2. This is what we asked of the twelfth idea we tested on this site, and section 2 explains how the number is made. Fewer worthless ideas get through, about 5. But only about 27 of the 100 real ones do, because there is always a price for being stricter: you turn away good ideas as well as bad ones.

## 2. How many versions were tried?

Campbell Harvey, a finance professor who was then president of the American Finance Association, once opened a lecture with a strategy he had found. It bought some American shares and bet against others, and it had a t of **3.23**. Luck gets that far only about 1 time in 1,600. (That is the last lesson's formula again: `=1-NORM.S.DIST(3.23,TRUE)` gives 0.00062, and 1 ÷ 0.00062 is about 1,600.)

Then he explained how it chose the shares, which was by the letters in their ticker symbols, the short codes that shares trade under.

There was no mistake in the calculation. Harvey had told an assistant to try the first, second and third letters, several ways of building the portfolio and two sets of years, and to bring back the best result. That made more than 25,000 versions, and with so many to choose from it would have been surprising *not* to find one like it. (Many of them must have been much alike, so luck had fewer real chances than 25,000, but it still had a great many.)

Most of us do the same thing on a smaller scale, usually without noticing. You try a 10-day average, then 20 days, then 50, and you try each of them with a stop (an order that sells if the loss gets too big), and without one. You wonder whether it only works on Mondays. Each version is another chance for luck, and at the end you keep the best.

Table 3 shows what the best version looks like if **every one of them is worthless**.

**Table 3: Try enough worthless versions, and one of them will pass**

| Versions you tried | The best t, typically | How often the best reaches 2 |
|---|---|---|
| 1 | 0 | 1 time in 44 |
| 10 | 1.5 | 1 time in 5 |
| 50 | 2.2 | 2 times in 3 |
| 1,000 | 3.2 | always |

(We chose 10 and 50 because you can easily try that many by hand, and 1,000 to show where an automatic search leads. *Typically* means the middle one: half of the time the best is higher, and half of the time it is lower.)

Where does "1 time in 5" come from? One worthless version stays below 2 in 43 tries out of 44, which is 0.977. For all ten to stay below, that has to happen ten times in a row, so we multiply 0.977 by itself ten times and get 0.79. In the other 0.21, or about 1 time in 5, at least one of them gets through. With fifty versions, all of them stay below only 0.31 of the time, so about 2 times in 3 you will have a "discovery".

The middle column can't be done in your head, so we counted it: we made up each group of worthless versions 4,000 times, and noted the best t in each. In all of this the versions are separate. If yours are close copies of each other, luck has fewer real chances than the table says.

**A t of 2 after one try is a surprise. After fifty tries it is what usually happens, even when nothing you tried is worth anything.**

### What you can do about it

There are four things that help.

**Count honestly.** Every version you looked at counts, including the ones you dropped after ten seconds, and if you can't remember how many there were, the honest answer is "many".

**Raise the bar.** The more you tried, the more you should ask for. After 10 tries we ask for 2.58, after 50 for 3.09.

Here is how we get those numbers. We are willing to be fooled about 1 time in 20, or 5%, over *all* the tries together. (The 5% is a habit, like the 2 itself.) So we share the 5% out between them. With 50 tries each one gets 5% ÷ 50 = 0.1%, and the t that luck reaches only 0.1% of the time is 3.09. With 10 tries each gets 0.5%, and that is a t of 2.58. When you have only made one or two tries this gives less than 2, and then we keep the 2.

Our own site doesn't quite manage the 5%. We judge each idea once, with the bar of its day, so the early ones had lower bars than the later ones. In lesson 1 we tried this on batches of fifty worthless ideas, and at least one got through in about 1 batch in 6.

**Start again with fresh data.** We prefer this one, and we use it ourselves where we can, by taking an idea from a book and judging it on the years after the book's own test. You can do the same by picking your best version, and testing that one, once, on years or markets it has never seen. It is then a single try again, and a t of 2 means what it should. But you can only do this once, because if the fresh years say no, and you go back to choose another version because of what they told you, then they aren't fresh any more.

**Don't choose at all.** This may sound strange, but Robert Carver has a good example. He took one trading rule for gold, in 90 versions, and each year he picked the version that had done best in the previous year, and traded it for the next. This gave a Sharpe ratio of 0.07, whereas picking a version at random each year gave 0.20 on average, and trading all 90 of them together did best, with 0.33. It is only one rule in one market, although he says that he gets similar results elsewhere, and we haven't repeated the test ourselves. But the lesson seems a sensible one to us: if you don't have enough evidence to say which version is best, then you don't have to pretend that you do.

### Should everyone just ask for a t of 3?

You may have heard this advice, but the professors disagree about it, and both sides have a point.

**Harvey** says that 2 is too low, and that even 3 may not be enough, because if good ideas are rare then many worthless ones will pass that bar too. This is the first row of table 2.

**Andrew Chen**, an economist at the US Federal Reserve, looked at about 200 published ways of picking shares. He finds that the published record can't tell us whether the bar should go up at all, because the failures are never printed. Those that were published look mostly real in the years they were tested on: at most about 22 in 100 of them are false. (That is a number about published ways of picking shares. It doesn't tell you how trading ideas in general do, or what is left after costs.)

We think table 2 helps to explain the difference, although this is our reading and not theirs. Chen's ideas had already been through professors, referees and editors, so there were probably many good ones in the mix. Fifty versions of one rule on your own computer have been through nothing of the kind.

!!! quote "Concept: the rising bar"
    **bar = the t that luck reaches only 5% ÷ k of the time**, and never below 2, where *k* is the number of tries.

    This is known as Bonferroni's rule. It is a little too strict when your versions are very similar, because fifty near-copies are not fifty separate chances. There are more refined tools for the same job, such as White's *Reality Check* and Bailey and López de Prado's *Deflated Sharpe Ratio*. Each deserves a lesson of its own, and the references are at the end.

The same problem affects a whole site that tests one idea after another, and ours is no exception. [Lesson 1, section 4](tools.md#4-test-enough-ideas-and-one-will-look-brilliant) shows what happens.

**Try it.** Write down how many versions of your favourite rule you have tried. Then type `=NORM.S.INV(1-0.05/50)` in a spreadsheet, with your own number in place of the 50. This is the earlier formula turned round: you give it the share of the bell curve, and it gives you back the t. If the answer is above 2, that is the t you should be asking for.

## 3. Are these really separate trades?

Let's go back to the nine trades from the last lesson, which made 1% on average, with a t of 1.5. Luck does that 1 time in 12, so we couldn't decide.

Now suppose that you had also traded the same signal in three other funds, which own much the same shares. You got in on the same day, you got out on the same day, and you got the same result, so you now have 36 trades instead of nine. Should Mister t be more convinced?

He will be. Your average is still 1%, and the scatter is still about 2%, but √36 is 6 where √9 was 3, so luck's swing halves. This takes t to about 3 (**3.1** to be precise, because dividing by one less matters less with 36 rows), and luck does that only about 1 time in 600. (In a spreadsheet: `=T.DIST.RT(3.14,35)`.)

But what have you learned that you didn't know before? Nothing at all, because you have written down the same nine trades four times.

Mister t has no way of seeing this. **He counts the rows, and he believes you when you say that each one is a separate piece of evidence.**

In reality four funds are never perfect copies of each other, so they are worth slightly more than one, but they will all fall together on the day the market falls, and what counts is the number of separate bets. The simplest solution is to take all the trades that the same signal opened on the same day, and treat their average as one trade, which takes you back to nine trades, and to a t of 1.5.

You can make the same mistake with time. If you buy every day and hold for 20 days, then Monday's trade and Tuesday's trade share 19 of their 20 days. [Lesson 1, section 6](tools.md#6-twenty-trades-that-are-really-one) measures how bad that gets.

### When one day leans on the day before

There is another version of this problem which is harder to notice. Here each row really is a different day, but good days tend to follow good days.

How could that happen? Think of a fund that owns things which nobody trades every day. When the market moves on Monday, some of the fund's prices only catch up on Tuesday and Wednesday, so that one piece of news is spread over three days.

On a record like that, luck comes in streaks, and a streak looks very much like skill. In the experiment each day keeps 30% of the day before it, and the whole thing is still worthless. (30% is a strong streak. We chose it to make the effect easy to see, and you can pick a weaker one from the menu.)

<div class="learn-sim" data-sim="streaks"></div>

Over six years of days, these worthless records reach a t of 2 about **1 time in 15**, not 1 in 44. If each day keeps only 10%, it's 1 in 30. (We made up 10,000 records of each kind and counted. They have six years because the example we test in the next section has six.)

Why does this happen? Because a day's luck is no longer finished when the day is. 30% of it comes back tomorrow, 30% of that (9%) the day after, and so on, and all of this adds up to 1.43 times the original luck. But the scatter that you measure hardly notices. Each day you see is made of separate pieces of luck: all of that day's own, 0.3 of the day before's, 0.09 of the one before that, and so on. Separate pieces of luck add up in squares, as in the last lesson, and √(1 + 0.3² + 0.09² + …) is only 1.05. So luck's real swing is 1.43 ÷ 1.05 = **1.36** times the one you work out.

This means that a t of 2 is really only 2 ÷ 1.36 = 1.47, and luck gets that far about 1 time in 14. That is close to the 1 in 15 that we counted.

Now tick "read them as months" and throw again, and it falls back to about **1 in 40**. (With no streaks at all the same months give 1 in 43, so nearly all of the damage is gone.) We haven't added any information, but a streak that lasts a few days fits inside a month, so one month barely leans on the one before. You have fewer rows, but each of them is closer to being a separate piece of evidence.

This gives you an easy check. In the last lesson, days and months gave almost the same t, which is what you should see in a healthy record. **If your daily t is much bigger than your monthly one, trust the monthly one more,** and look for the streaks.

Be careful, though, as this doesn't solve everything, because some streaks last for months. Andrew Lo found a fund holding mortgage bonds that had a yearly Sharpe ratio of 4.03, when worked out in the usual way from its months, but once he allowed for its streaks it was **2.44**. It can also go the other way, as another fund went from 3.25 to 3.83, because its good months tended to be followed by weaker ones.

!!! quote "Concept: allowing for streaks"
    In our example each day repeats 30% of the day before: after a day of +1%, the next one starts from +0.3%. Call this share *c*, so here *c* is 0.3. The proper name for it is the **autocorrelation**. The two sums above, 1.43 and 1.05, can be put into one formula. Luck's real swing is bigger than the one you worked out by a factor of about

    **√((1 + c) ÷ (1 − c))**

    If nothing is kept then *c* is 0, this is √(1 ÷ 1) = 1, and nothing changes. With *c* = 0.3 it is √(1.3 ÷ 0.7) = 1.36.

    Do you remember luck's walk from the last lesson? Its steps no longer go sideways. They lean forward a little, so luck gets further from home than the square root says.

**Try it.** Open the spreadsheet from the last lesson and type `=CORREL(D2:D2520,D3:D2521)`. This compares each day with the next. It gives 0 when a day tells you nothing about the next one, and 1 when the two always move together. The made-up account gives 0.03, which is next to nothing: with 2,520 days, luck alone moves that number by about 1 ÷ √2,520 = 0.02. Now do the same with your own returns. If you get around 0.1 or more, and you have several years of days, we would use the monthly t. (With one year of days, luck alone moves it by 1 ÷ √252 = 0.06, so 0.1 could easily be luck.) There is nothing magical about 0.1. It is simply where the effect starts to matter, since worthless records then reach a t of 2 about 1 time in 30, instead of 1 in 44.

## 4. What hasn't happened yet?

We can now return to the record from the top of this page.

It belongs to somebody who sells insurance against a crash. Every month people pay them to be covered, and they keep the money. In an ordinary month this makes 1%, give or take about 1%, so roughly 1 ordinary month in 6 loses a little. But in about 3 months out of 100 there is a crash, and they lose 35%.

Is this a good business? Let's do the sum for 100 months. The 97 ordinary months make 97% in total, while the 3 bad months lose 105%. Altogether they are 8% down, so the average month loses **0.08%**. (This is the plain average. If you leave the money in, the big losses hurt even more, because after losing 35% you need to make 54% to get back.)

These are our own numbers, and we picked them so that the strategy loses, but only just. A real crash could cost more than 35%, particularly with borrowed money. The shape is realistic, however. Selling options (contracts that insure somebody else against a price move) looks like this, and so does collecting small gains from something that rarely breaks.

<div class="learn-sim" data-sim="seller"></div>

We ran 10,000 of these sellers for five years each. In **1,617** of them no crash came. **Every one of those 1,617 passed Mister t**, with a t of about 8. Of the 8,383 who met a crash, not one passed, and the highest t among them was 1.4.

You can check the 1,617 yourself. The chance of a month without a crash is 97 in 100, or 0.97. For sixty in a row you multiply 0.97 by itself 60 times, which is **0.16**, or about 1 in 6. Out of 10,000 sellers that makes about 1,608, and the 9 more that we got are down to luck. The size of the loss isn't in this sum at all, so a loss twice as big would have been just as easy to miss.

So about 1 seller in 6 has a record with no crash in it after five years, and those are the records you are most likely to be shown.

Mister t was right about everything he was shown, but the crash just wasn't there. **No calculation can find a loss that hasn't happened yet**, so you have to find it by thinking.

### Is this too extreme?

You could object that very few strategies lose 35% in a month. That's fair, so let's try something milder.

Lucas Inglese has written a clear introduction to this test, in which he says something that you will find in many books: that lopsided returns and rare extreme days "barely change the test". We tried it for ourselves, on strategies with no edge.

**Where he is right.** First we made up 20,000 records of 80 trades each, as in section 1. If the extreme results come on both sides, with big gains as often as big losses, worthless strategies reach a t of 2 about 1 time in 45. Without the extreme results, it was 1 in 43. Two counts like these can differ by that much through luck alone, so there is no difference worth mentioning.

**Where it breaks down.** Now put the extreme days on one side only, in six years of daily returns, as he has. An ordinary day makes a tiny 0.0159% on average, and moves about 0.3% either way, as a quiet and smooth strategy might. About once in five years there is a day of −20%. (Five years is our choice: rare enough that a record of six years can easily miss it.) We didn't invent the −20%, since American shares lost about that much on 19 October 1987. Five years are 1,260 days. One of them is the bad one, and the other 1,259 make 1,259 × 0.0159% = 20%, so on average the gains and the losses balance, and the strategy is worth nothing. Yet it now reaches a t of 2 about **1 time in 6**.

Once again, not one of those that passed had met its crash. About 3 in 10 of these records never do. A day passes without a crash 1,259 times in 1,260, and if you multiply that by itself for each of the 1,512 days in six years, you get 0.30. In those the tiny daily gain is all that Mister t can see. Is it enough? Luck's swing over 1,512 days is 0.3% ÷ √1,512 = 0.0077%, and 0.0159 ÷ 0.0077 is about 2, so about half of them get past 2. Half of 3 in 10 is roughly 1 in 6.

The quiet days matter here. If an ordinary day moves by 0.6% instead of 0.3%, the tiny gain is harder to see, and only 1 in 19 passes. At 1% a day, which is nearer to a single share, it is 1 in 32, and that isn't far from the usual 1 in 44. **So the trick works best on the smoothest records, and those are the ones that look safest.**

Does this happen with every kind of bad day? Table 4 has some alternatives, and if Mister t worked as promised, every row would say about 1 in 44. (The second row is the first one again with a longer record, to see if more years help. In every row an ordinary day moves about 0.3%, and makes just enough to balance the bad ones, so all of these strategies are worth nothing. We made up 10,000 records for every row, and counted.)

**Table 4: The rarer and bigger the bad day, the easier it is to fool him**

| The bad day | How often | Years of record | A worthless one passes |
|---|---|---|---|
| −20% | once in 5 years | 6 | 1 time in 6 |
| −20% | once in 5 years | 20 | 1 time in 14 |
| −10% | once a year | 6 | 1 time in 17 |
| −5% | four times a year | 6 | 1 time in 26 |

It is easiest to read this from the bottom. A bad day that comes often has already happened to you, so it is in your record, and Mister t can see it. The dangerous kind is big, and so rare that your record may well have missed it.

The second row has another warning in it. Of the 712 that passed there, 539 *had* met a crash. But in 20 years you would expect about four, and typically they had met just one. So it isn't enough that the bad day is in the record. It has to be there as often as it should be.

### What this means in practice

**Ask what the strategy would lose on its worst day, and whether that day is in the record as often as it is likely to come.** Did it live through 1987, 2008 or March 2020? If it didn't, try to find out what it would have done.

There is also a warning sign that doesn't need any calculation, and we owe it to Carver. Be suspicious of a record that is too smooth. A strategy that wins almost all the time, a little at a time, is often selling insurance under another name, and the large loss is still to come.

**Try it.** Give yourself the bad day. The ten-year account in the last lesson's spreadsheet has a t of 1.58. Add one more row at the bottom with −20% in column D, and stretch the formulas to include it. t falls to **0.80**. A single day in ten years cuts it in half. Then do the same with your own account, using a loss that you could imagine.

## 5. Does it depend on one day?

This one happened to us.

In [one of our own reviews](../../reviews/I-041.md) we tested a rule for SPY, the big US share fund, which buys after a sharp fall, and sells when the price has recovered. It measures both with the RSI, a number from 0 to 100 that is low after falls and high after rises.

The rule comes from a book published in 2018, so we judged it on the years since then, from 2018 to 1 December 2026. There were 80 trades. On average they made 0.69% more than buying SPY on an ordinary day when it was above its average price of the last 200 days, and holding it for four days, which is the usual length of these trades. (The rule only buys on such days, so we think this is the fair comparison. The rule's trades have paid costs of 0.10% each, and the ordinary ones have paid nothing, which makes it a little harder for the rule.) The trades never overlap, and the result of one says next to nothing about the next, so they count as 80 separate bets. This gave a t of **3.52**. We had written down before the test that we would ask for at least 2.39, because it was the sixth idea we had tested. (This is the rule from section 2: 5% ÷ 6 is 0.83%, and luck reaches 2.39 that often.) We had also named SPY before the run, so we didn't pick it afterwards as the best of several funds. So it passed the line that we had set.

But our review calls it a narrow pass, and there are five reasons to be careful with it:

- **The price.** The review buys and sells at the same closing price that gives the signal, and you can't be sure of getting that price. At the next morning's open, t was 2.88, which still passes.
- **The size of the trades.** When the price falls further, the rule buys a second time, so some trades have twice the money in them, and those did worse. The 3.52 counts every trade once, whatever its size. You can also count every dollar once, so that a trade with twice the money counts twice. Then the rule makes 0.45% more than an ordinary trade, and t is **1.99**, which is below the line.
- **A choice we made late.** Our plan didn't say whether to include dividends. Without them t was 2.93. We then put them in, because you are paid them when you own the fund, but we had already seen the first result. Both pass.
- **The five ideas before it.** The line for each idea depends on how many came before it, so the early ones had lower lines. If all six had been worthless, at least one of them would have passed about 1 time in 11, and not 1 time in 20 as we would like.
- **What it was compared with.** It beat holding SPY on ordinary days, not simply owning SPY all the time. That is question 6 on the card, and we come to it in section 7.

Then we looked at how close some of the trades had been. In March 2020 the rule got out of SPY on the 4th, with a loss of 1.55%. It sells when the RSI is above 55, which is the book's own number, and that day the RSI was 56.25, so there was very little to spare. If SPY had closed **0.32%** lower that afternoon, the rule would have held on through the crash until the 25th, and lost **21.9%**.

What would that have done to the result? We changed that one closing price, and ran everything again. The average fell from 0.69% to 0.44%, and t fell from 3.52 to **1.27**.

This is one price, on one afternoon, in almost nine years of data, and yet it is enough to go from "hard to blame luck" to "could easily be luck".

Why is the effect so large? There are two reasons. Firstly, the trade is 20.35% worse, and shared between 80 trades this takes about 0.25% off the average. Secondly, such a large loss makes the scatter much bigger, so luck's usual swing goes from about 0.20% to about 0.35%. A single big loss hurts t twice.

We kept our verdict, which was that the rule had passed, narrowly, since the price was what it was, and changing the rules after you have seen the result would be cheating too. But we printed both numbers, because **if one day can turn the answer around, you should know which day it is.**

**Try it.** Take your own trades, and remove the best one. What happens to t? Then put it back, find a trade that got out just before things turned bad, and give it the loss it nearly had. If t tells a very different story, you have learned something useful. Treat this as a health check and not as a new test, because you picked those trades after you had seen them.

## 6. Is it still alive?

Some strategies work for years, and then stop, perhaps because too many people found out about them, or perhaps because the market changed. Mister t looks at the whole record at once, so would he notice?

To find out, we built a strategy that dies halfway. The first 200 trades make 1% on average, with a scatter of 3%, while the next 200 make nothing, and we ran it 4,000 times. (For many short-term rules 200 trades is a few years, and 1% is an edge so strong that nobody would miss it.)

On all 400 trades the typical t is **3.3**, and about **9 in 10** pass, but on the last 200 alone, the typical t is **0**. So he didn't notice.

Why not? The first 200 trades alone have a t of 1% ÷ (3% ÷ √200) = 4.7. When you add 200 empty ones the average is cut in half, to 0.5%. But there are now 400 trades, so luck's swing gets smaller too, and 0.5% ÷ (3% ÷ √400) = 3.3. The strong first half carries the dead second one.

He isn't wrong, since there *was* something real in that record. The trouble is that he answers for all of it, while you will be trading the part that comes next. **A big t from old trades only tells you about the past.**

The obvious remedy is to cut the record in half, and show him the second half on its own. But there is a complication, which is that half the trades will give a smaller t even if the strategy is perfectly healthy. So how small is normal?

To answer that we need a healthy strategy to compare with, and it has to look the same over the whole record. Ours makes 0.5% on average over all of the 400 trades, with the same scatter of 3%, instead of 1% on average for the first 200 and nothing after that. Table 5 compares the second half of each.

**Table 5: The second half usually gives a dead strategy away**

| | Second-half t, typically | Second-half t below 1 |
|---|---|---|
| Died halfway | 0 | about 17 times in 20 |
| Still alive | 2.4 | about 1 time in 11 |

In practice, you shouldn't demand that half a record passes on its own, because more than a third of the healthy strategies fell below 2. But if the second half of a record like this one gives a t below 1, you should start to worry. It isn't proof, as about 1 healthy strategy in 11 does the same.

We were kind to you here, in two ways. We cut the record exactly where the strategy died, and in real life you won't know the date. And this was a strong strategy with many trades. Take the ordinary one from the last lesson, with a Sharpe ratio of 0.5. If you look at five years of it, half of a ten-year record, t is below 1 about 45 times in 100 even though nothing is wrong with it, because its typical t is only 0.5 × √5 = 1.1. **With a weak or short record, the halves can't tell you whether it is dead.**

And if you have tried five different ways of cutting the record, remember section 2.

!!! quote "Concept: why the first half carries the second"
    With two equal halves, and about the same scatter in each, **t of the whole ≈ (t of the first + t of the second) ÷ √2**.

    Here that is (4.7 + 0) ÷ 1.41 = 3.3. The dead half took off only about a third.

??? note "Technical note: what would change the result"
    With a weaker edge, or one that died earlier, the t of the whole record would be lower, and it might fail without any cutting. But with a weaker edge the second half also tells you less, because a healthy half would often have a low t too.

**Try it.** Split your own record in the middle, and work out t for each half. If you are being shown somebody else's record, ask for the last three years separately, but don't condemn it for a low t on so short a stretch.

## 7. It's real, but is it worth having?

Suppose that a strategy survives all of this. There is still one more question, which Mister t was never asked, because there are two ways in which a real strategy can turn out not to be worth having on its own.

### It doesn't cover its costs

Imagine a rule that trades 10,000 times, where each trade makes 0.05% on average, with a scatter of 1%. Luck's swing is 1% ÷ √10,000 = 0.01%, so t = **5**, and it's hard to blame luck for that.

Now let's include costs. In our reviews of funds like SPY we count 0.05% to buy and 0.05% to sell, so 0.10% for the whole trade. This is what we allow for the broker's commission. We assume that you deal in the opening or closing auction, where the exchange matches everyone's orders at a single price, so there is no gap between the buying and the selling price to pay on top. (A very large order can still move that price against you.) If you pay more than this, use your own number.

The average trade now makes 0.05% − 0.10% = **−0.05%**, and t is **−5**. We are just as certain as before, but now we are certain that it loses, because with $10,000 in each trade you would make $5 and pay $10.

With enough trades even the smallest effect will get a big t. **A big t means "it's hard to blame luck". It doesn't mean "big".** So always take off the costs first, and only then work out t.

### You would have done better without it

Here is a different strategy, which made 6% a year more than cash, with a scatter of 12%, for 16 years. Luck's swing is 12% ÷ 4 = 3%, so t = 2, and it passes. But suppose that simply holding the share market in those same years would have made you 7% more than cash.

Mister t told you that the strategy beat *zero*, but in a rising market nearly everything that holds shares does. If you want to know whether it beat *the market*, you have to ask him that instead, by taking off the market's return each day, where the last lesson took off what cash paid. Then work out t in exactly the same way. In this example the average difference is −1% a year, so t is negative too, and you know the answer before you start.

You could argue that your strategy is only invested for a third of the time, so it is safer than holding the market, and that may well be true. In that case compare it with the market held for the same number of days, or with a smaller amount of money in the market. Both are reasonable, but choose one before you see the result. [Lesson 1, section 3](tools.md#3-in-a-rising-market-everything-works) shows how much difference it makes.

Our own SPY rule from section 5 is an example. Since 2018 it made 4.36% a year after costs, while simply owning SPY made 13.80%. So it did much worse than owning SPY outright.

But the rule had, on average, just 15% of its money in the market. If you had kept that same 15% in SPY all the time, and the rest in cash, you would have made 2.14%. (In both cases we count the cash as earning nothing. 15% of 13.80% is only 2.07%. The small holding does slightly better than that, because big swings slow down the growth of a full holding, and a small one hardly swings.) So for the *money* it used, the rule did better than SPY.

For the *risk* it took, it did worse. Its Sharpe ratio was 0.60, and SPY's was 0.77. (Here too cash counts as nothing, so nothing was taken off.) A year of the rule had a scatter of 7.5%, against 2.8% for the 15% in SPY, so part of its extra return is simply extra risk.

All three are true, and which of them matters to you depends on what you would do with the other 85%.

**Try it.** Take the average profit from one of your trades, and subtract what you pay to get in and out. If you don't know what you pay, that is the first thing to find out.

## The card

Here are the six questions, one from each of sections 2 to 7. If you can't answer one of them, then you don't really have a t yet, but just a number.

<div class="t-card">
<p class="t-card-head">Before I believe a t</p>
<ol>
<li><strong>How many versions were tried before this one?</strong> If many: a higher bar, or one test on fresh data.</li>
<li><strong>How many separate bets is it really?</strong> Same day, same market: one bet. Compare the daily t with the monthly one.</li>
<li><strong>What is the worst that could happen, and is it in the record?</strong> If it isn't, add it and look again.</li>
<li><strong>Does it depend on one trade or one price?</strong> Take out the best one. Give the closest call the loss it nearly had.</li>
<li><strong>Is it still alive?</strong> Show him the second half on its own.</li>
<li><strong>Is it worth having?</strong> After costs, and against simply holding the market.</li>
</ol>
<p class="t-card-foot">Even six good answers don't make it certain. They make it worth testing further.</p>
</div>

<div class="learn-sim" data-sim="card"></div>

**Try it.** Put the six questions to the record at the top of this page. Its first five years have no crash in them, but question 3 is enough to stop you.

## What we don't know

There are three things on this page that we can't settle for you, and we don't think that anybody else can either.

- **How many trading ideas are real.** The answer in section 1 depends on it, and nobody has the number.
- **How rare your own bad day is.** We used once in five years to show the effect. Yours could be once in thirty, and your record wouldn't tell you.
- **Whether an edge has died, or is just having a bad spell.** Looking at the halves gives you a hint, but never proof.

## Key points

- **A pass is not a guarantee.** What it is worth depends on how likely the idea was before you tested it.
- **Mister t can only judge the evidence he is given.** He doesn't know how many versions you tried, whether your trades are separate, or what hasn't happened yet. You do, or you can find out.
- **"Not luck" is not the same as "worth having".** Take off your costs, and compare with simply holding the market.
- **Ask the six questions every time,** and ask them first of your own results.

We would rather have a t of 2 with six good answers than a t of 7 with none, like the one at the top of this page.

## Where this comes from

Every simulated number here comes from [learn/t_value](https://github.com/DoubleR2000/cat-reviews/tree/main/learn/t_value). It needs no prices, and it always starts from the same random numbers, so you get the figures we print. The experiments on this page draw new random numbers each time, so theirs differ a little. Sections 5 and 7 quote a real test, and its code is with [the review](../../reviews/I-041.md). The 1 batch in 6 of section 2 comes from the code of [lesson 1](tools.md).

- Campbell R. Harvey, "Presidential Address: The Scientific Outlook in Financial Economics", *Journal of Finance* 72(4), 2017, [doi:10.1111/jofi.12530](https://doi.org/10.1111/jofi.12530). The ticker symbols, and why a t of 3 may not be enough.
- Andrew Y. Chen, "Do t-Statistic Hurdles Need to Be Raised?", *Management Science* 71(7), 2025, [doi:10.1287/mnsc.2023.03083](https://doi.org/10.1287/mnsc.2023.03083); we read the April 2024 version. The other side.
- Andrew W. Lo, "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4), 2002, [doi:10.2469/faj.v58.n4.2453](https://doi.org/10.2469/faj.v58.n4.2453). The two hedge funds.
- Robert Carver, *Systematic Trading*, Harriman House, 2015, chapters 2 and 3. The 90 versions on gold, and the sign of a hidden big loss.
- Lucas Inglese, "Luck vs edge", *Validating a strategy*, sheet 1, Qobalt Research, read in December 2026.
- Halbert White, "A Reality Check for Data Snooping", *Econometrica* 68(5), 2000, [doi:10.1111/1468-0262.00152](https://doi.org/10.1111/1468-0262.00152), and David H. Bailey and Marcos López de Prado, "The Deflated Sharpe Ratio", *Journal of Portfolio Management* 40(5), 2014, [doi:10.3905/jpm.2014.40.5.094](https://doi.org/10.3905/jpm.2014.40.5.094). Named as further tools; we haven't used them here.
