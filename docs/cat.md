# The CAT

**CAT** stands for **Chronos Alpha Tester**. It's the machine behind every review on this site, and it has one
job: take a trading idea someone has published, and say plainly whether it's worth your money.

![The CAT: from a book on the shelf to a verdict](img/cat-machine.svg)

## Why a cat

Cats are curious, and they don't believe anything they're told. They inspect every new thing, and they'll walk
away from most of it. That's the attitude: every idea gets a fair look, and most don't survive it. We strive to
follow [the scientific method](science.md): an idea is believed only as far as it survives a test that could have
proved it wrong.

## Two halves, two rules

**The idea library is private. The CAT is public.**

The top half is where ideas come from. I read widely: books, papers and practitioners' write-ups, decades of
them. From each, I pull out the rule that can actually be tested, write it down as a formula, and file it. Most
of what's published never gets this far: it's an opinion, an anecdote, or a rule nobody can pin down. Ideas are
deduplicated (the same trick appears under many names) and graded, and only a finished card goes forward.

How that library is built, what's in it, and how I pick what to test next stay with me. That's the kitchen.

The bottom half is where every idea is judged, and everything there is public:

- **The pass marks**, written down before the test runs. You can't move the goalposts after seeing the result.
- **The code**, in two independent engines: my own Python and [RealTest](https://mhptrading.com/). They must
  agree trade by trade. When they don't, one of them is wrong, and finding out which has always turned up
  something worth writing down.
- **The verdict**, given by those pass marks, not by how I feel about the idea.
- **The record.** Every result goes in the ledger, good or bad, and feeds back into the library: an idea that
  failed once doesn't come back under a new name.

## Four outcomes

| Verdict | What it means for you |
|---|---|
| <span class="verdict tradeable">Tradeable</span> | It beat the honest alternative, on data its author never used, after costs, by enough to trust. Whether it is worth trading is on the review's page. |
| <span class="verdict marginal">Marginal</span> | A little better than doing nothing special, but small or not significant. It won't hurt you; it probably won't pay for your time either. |
| <span class="verdict avoid">Avoid</span> | No better than the alternative, or worse. Trading it will cost you. |
| <span class="verdict few">No verdict</span> | Too few trades to say anything. Not a verdict, and not forced into one. |

That last box matters more than it looks. A test with twelve trades can look decisive either way. Calling it
Marginal or Avoid would be a guess dressed up as a result.

## What it isn't

A Tradeable verdict isn't a recommendation to trade. It says the idea held up on the data and the years tested, under
the rules on this page. Markets change, and a verdict is a snapshot. [How we test](method.md) has the details.
