---
description: >-
  Believe a trading idea only as far as it survives a test that could have proved it wrong. The method behind every
  review on this site.
---

# The scientific method

Every review on this site is an attempt to apply one rule:

> **Believe a trading idea only as far as it survives a test that could have proved it wrong.**

Not because it sounds logical, not because a famous author wrote it, and not because the backtest in the book
looks good. This page sets out the method behind that rule, and shows where each step happens on this site, so
you can check that we do what we say.

## Five words that get mixed up

| Word | What it means |
|---|---|
| **Opinion** | I think it works. |
| **Hypothesis** | I propose it works, for a stated reason, in a form precise enough to test. |
| **Evidence** | Measurements that bear on the claim, good or bad. |
| **A test** | An experiment set up so that the claim **could fail**. |
| **Knowledge** | A claim that has survived repeated, independent tests. Still provisional. |

A review's job is to get an idea from the first two lines to the fourth.

## The cycle

<div class="cycle">
  <div class="step">Question</div><div class="arrow">↓</div>
  <div class="step">Hypothesis</div><div class="arrow">↓</div>
  <div class="step">Prediction</div><div class="arrow">↓</div>
  <div class="step">Experiment</div><div class="arrow">↓</div>
  <div class="step">Evidence</div><div class="arrow">↓</div>
  <div class="step end">Conclusion</div><div class="arrow">↻</div>
  <div class="again">Refine the question and repeat.</div>
</div>

It's a loop, not a line. A result often sends you back a step: the hypothesis was too vague, or the experiment
didn't measure what you meant to measure.

## The seven stages, and where they happen here

| Stage | The question it asks | On this site |
|---|---|---|
| 1. Observation | What is happening? | A published idea: a book, a paper, a practitioner's write-up. |
| 2. Background | What do we already know? | The idea library: the same trick under another name is caught, and an idea that failed once doesn't come back. |
| 3. Hypothesis | What exactly is claimed, and why would it work? | The rule written as a formula, in the author's market and on the author's kind of data, with **the why**: one or more reasons it might work. |
| 4. Prediction | What should we see if it's true? | The **verdict lines**, written down before the run ([how we test](method.md#1-the-verdict-lines-come-before-the-run)). |
| 5. Experiment | How can it be tested fairly? | On data the author never used, after costs, against an ordinary day of the same market. |
| 6. Analysis | What does the evidence actually say? | The edge over the baseline and its t-statistic, against a bar that rises with every test we run. |
| 7. Replication | Does it survive someone else's check? | Two independent engines must agree trade by trade, and the code is public. |

## Every idea needs a why

A rule with no reason behind it may be nothing more than an accident of the data: search enough price history
and some pattern will always look good. So every review states **why the idea might work**, one reason or several, in plain
words: who is on the other side of the trade, and why they would keep paying for it.

The why does a second job. Each reason makes predictions of its own, and those can be tested too. If an edge
comes from paying liquidity providers, it should be larger when markets are under stress, when fewer of them are
willing to step in; if it isn't, that reason is wrong, even if the backtest looks right. Nagel (2012) found the
prediction holds for short-term reversal in US stocks: its expected return rises with the VIX.

## A worked example: four down closes

[I-033](reviews/I-033.md) shows each stage on a real case.

- **The claim.** *Trade Like a Hedge Fund* (Altucher, 2004): buy the index at the close after four straight
  down closes, sell at the next close. The book showed +0.66% a trade on SPY, 1993–2003.
- **The why.** The usual reason short-term falls reverse: some sellers sell for reasons that have nothing to do
  with value, the price is pushed too far, and whoever buys from them is paid for providing that liquidity.
  Campbell, Grossman and Wang (1993) set out this explanation for daily index returns; Lehmann (1990) found the
  same kind of reversal in single stocks week to week.
- **The prediction, set before the run.** From 2004, on SPY and QQQ pooled, after costs, the trade must beat an
  ordinary day by at least +0.20% with t ≥ 2 to be Tradeable. Above zero is Marginal; zero or below is Avoid.
- **The experiment.** We read the rule as the fourth down close and no later one: 243 trades from 2004 on, after the book's test years, 0.05% round trip, against every
  day's close to close.
- **The evidence.** An edge of +0.03%, t = 0.26. Above zero, indistinguishable from noise: **Marginal**. Without its
  best trade it is below zero.
- **Back round the loop.** On that reading we couldn't rebuild the book's own figures. In its years SPY gave +0.43% a trade before
  costs, not +0.66%, and QQQ lost. Buying the fourth *and every further* down close came close on SPY, +0.61%, and matched the book on QQQ: +0.94% on 42 trades. That
  changed our reading of the rule, not the verdict: read that way, the edge from 2004 is +0.17%, t = 1.74. Still short
  of the bar.

What we did **not** do: change the rule after seeing the result, keep the better-looking variant, or drop QQQ
because it pulled the number down. The second reading is reported beside the verdict, never in place of it.

## Five habits that make it science

1. **Falsifiability** (Karl Popper). A claim has to be able to fail. "It works when conditions are right" can't
   fail unless "right" is defined in advance. That's why the verdict lines come first.
2. **Objectivity.** Wanting an idea to work is the easiest way to make a backtest lie. A rule tuned until it looks
   good tests nothing but the tuning.
3. **Reproducibility.** Anyone with the same data and the same code should get the same trades
   ([code yes, data no](about.md#code-yes-data-no)).
4. **One change at a time.** Change five things at once and you can't tell which one mattered
   ([the author's work, checked as published](method.md#3-the-authors-work-checked-as-published)).
5. **Humility.** A conclusion is provisional: new evidence can overturn it ([what a verdict isn't](cat.md#what-it-isnt)).

## How we reason

- **Induction:** from cases to a rule. "It worked in the 1990s, the 2000s and the 2010s, so it may persist."
  It's how ideas are found, and it proves nothing on its own.
- **Deduction:** from a rule to a prediction. "If it persists, it should beat an ordinary day after 2004."
  It's how ideas are tested.
- **Abduction:** the best explanation of what we see. "If it persists, maybe because investors react slowly to
  news." A good explanation suggests the next test.

## Science, and its imitations

| Scientific | Not scientific |
|---|---|
| Tests the claim | Defends the belief |
| Looks for evidence against | Looks only for evidence for |
| Measures the uncertainty | Ignores it |
| Can be checked by anyone | Relies on authority |
| Changes the conclusion when the evidence changes | Moves the goalposts |
| Shows the method | Hides it |
| Keeps correlation and causation apart | Treats a correlation as a cause |

A significant result isn't proof of a cause. Two series can move together because a third drives both.

## A checklist for your own ideas

Tick the steps as you go. Nothing is saved; it's for you.

<div class="checklist" id="cat-checklist">
  <div class="checklist-head"><span>Research progress</span><span class="checklist-count">0/7</span></div>
  <div class="checklist-bar"><div class="checklist-fill"></div></div>
  <label><input type="checkbox"> State the idea, and why it might work: one reason or more.</label>
  <label><input type="checkbox"> Write the exact rules before testing.</label>
  <label><input type="checkbox"> Write down what result would make you drop it.</label>
  <label><input type="checkbox"> Fix the data, the market and the years.</label>
  <label><input type="checkbox"> Rule out look-ahead, survivorship and selection bias.</label>
  <label><input type="checkbox"> Judge significance, robustness and size after costs.</label>
  <label><input type="checkbox"> Check it on years you didn't use, and write it all down.</label>
  <button type="button" class="checklist-reset">Reset checklist</button>
</div>

<script>
(function () {
  var box = document.getElementById("cat-checklist");
  if (!box) return;
  var ticks = box.querySelectorAll("input[type=checkbox]");
  var count = box.querySelector(".checklist-count");
  var fill = box.querySelector(".checklist-fill");
  function update() {
    var done = 0;
    ticks.forEach(function (t) { if (t.checked) done++; });
    count.textContent = done + "/" + ticks.length;
    fill.style.width = (100 * done / ticks.length) + "%";
  }
  ticks.forEach(function (t) { t.addEventListener("change", update); });
  box.querySelector(".checklist-reset").addEventListener("click", function () {
    ticks.forEach(function (t) { t.checked = false; });
    update();
  });
})();
</script>

One more rule, the most useful of all: **try to disprove an idea before you try to make money from it.** If a
backtest shows a Sharpe of 1.5, the next question isn't how to get it to 2. It's what else could explain the 1.5:
a quirk of the data, a parameter picked with hindsight, a period that won't come back.

## Further reading

- **Karl Popper**, *The Logic of Scientific Discovery* (1959; German original 1934): falsifiability.
- **Thomas Kuhn**, *The Structure of Scientific Revolutions* (1962): how fields settle on, and abandon, their beliefs.
- **Bayesian inference**: how much a new piece of evidence should change what you believe.

Papers cited above: J. Y. Campbell, S. J. Grossman and J. Wang, "Trading Volume and Serial Correlation in Stock
Returns", *Quarterly Journal of Economics* 108(4), 1993 · B. N. Lehmann, "Fads, Martingales, and Market
Efficiency", *Quarterly Journal of Economics* 105(1), 1990 · S. Nagel, "Evaporating Liquidity", *Review of
Financial Studies* 25(7), 2012 · J. Altucher, *Trade Like a Hedge Fund* (Wiley, 2004), Technique 17.

The aim isn't to prove ourselves right. It's to throw out, one by one, the ideas that are wrong.
