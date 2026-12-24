# I-064 Gold and silver at the turn of the year: result

Verdict lines in `PLAN.md`, timestamped (`PLAN.md.ots`) before the run. Data: the dated copy
`data/rt/gold_turn_2026-12-08/` (sha256 per file in its `PROVENANCE.txt`). Numbers from `run.py` (2026-12-08);
every window in `data/rt/gold_turn_out/windows.csv`, every number in `numbers.json`.

## Verdicts (bar: mean yearly edge ≥ +0.50 pp and t ≥ 2.64)

The bar counts 12 tests (`tools/bar.py 12`). Counting I-063's three two-sided lines twice, as its own bar did,
gives 15 tests and t ≥ 2.71 (`tools/bar.py 15`): both verdicts are the same under either count.

| Line | Years | Mean yearly edge | t | Edge > 0 | Verdict |
|---|---|---|---|---|---|
| 1. Metals: platinum + palladium futures | 2004–2025 (22) | +2.49 pp | 2.37 | 64% | **Marginal** |
| 2. Gold miners: GDX + GDXJ, total return | 2006–2025 (20) | +4.30 pp | 3.01 | 75% | **Tradeable** |

Edge = window return after 0.05% round trip (assumed), less the series' normal 7-day return over the same
calendar span. Futures: the main-cycle contract (in practice PL April, PA March); 0 windows skipped.

## What it means — read this before the verdict

**The miners' Tradeable is mostly gold's year-end move, which was already seen.** Their daily beta to gold is 1.73
(GDX) and 2.06 (GDXJ). Take that much of GLD's edge each year out of the miners' edge and little is left:

| | Edge | Gold's part (beta × GLD edge) | Left over | t of left over |
|---|---|---|---|---|
| GDX (daily beta 1.73) | +3.42 pp | +2.88 | +0.54 | 0.70 |
| GDXJ (daily beta 2.06) | +5.32 pp | +3.06 | +2.27 | 1.62 |

So the test passed its pre-set line, but it confirms that the gold lead carries into gold shares at their usual
leverage. It is **not independent evidence** that the gold lead is real: if gold's 2004–25 year-end move was luck,
the miners share the same luck. The independent evidence here is platinum and palladium, and there the line fell
short (t 2.37 against 2.64).

- **Platinum alone is strong** (+2.96 pp, t 3.61, up 82% of years) and only partly gold: beta to gold's window edges
  0.77, leaving +1.71 pp (t 2.36). Palladium alone is weak (+2.01, t 1.33) and turned negative in the 2020s.
- **Not a single-year accident:** dropping any one year leaves the miners' t between 2.70 and 3.51; the median
  yearly edge is +3.8 pp.
- **Fading:** GDX +4.65 pp in the 2010s, +1.11 in the 2020s (6 years); GDXJ +7.99 then +1.12; PA −2.96 in the 2020s.
- **Before 2004 nothing clear**, as with gold: PL 1968–2003 +0.67 (t 0.77), PA 1977–2003 +1.60 (t 1.32). All
  four metals were above an ordinary week before 2004 too, but none clearly; only since GLD's launch is gold's edge clear.
- **Dividends are real, not a data fault:** GDX and GDXJ distribute around 20–23 December. On each ex-date GDXJ fell
  against GDX by about the payout (e.g. 2011: −4.4% vs +0.7%, payout 6.2%). Price only, GDX averages +3.75% against
  +3.91% total return.

## Reported, not judged

| | Years | Edge | t | Up |
|---|---|---|---|---|
| PL, Dec 24 → Jan 5 | 2004–25 | +2.03 | 2.59 | 73% |
| PA, Dec 24 → Jan 5 | 2004–25 | +0.43 | 0.37 | 55% |
| GDX, Dec 24 → Jan 5 | 2006–25 | +1.94 | 1.59 | 60% |
| GDXJ, Dec 24 → Jan 5 | 2009–25 | +3.70 | 2.00 | 71% |
| SPY, Hirsch (seen) | 2006–25 | +0.18 | 0.36 | 70% |
| GLD (seen) | 2006–25 | +1.67 | 3.78 | 90% |
| SLV (seen) | 2006–25 | +2.54 | 3.03 | 85% |
| GC futures (seen, any-month rule) | 2004–25 | +1.61 | 3.28 | 82% |
| SI futures (seen, any-month rule) | 2004–25 | +2.37 | 2.68 | 82% |

- GC and SI differ from the +1.80 and +2.65 in [santa_rally](../santa_rally/RESULT.md) because the ordinary week here is measured
  from 2004, there from the first year held.
- The miners' edge is not the equity Santa rally: SPY over the same years shows +0.18% (t 0.36).
- **Fills:** at the worst fill (entry bar's high, exit bar's low) the miners still average +1.68% (GDX) and +2.75%
  (GDXJ) a window. Break-even cost is 4.35% round trip pooled, against 0.05% assumed.

## Engines
RealTest (`rt/gold_turn.rts`) and Python list the same 37 miner trades with the same dates. Their returns agree to
within cent rounding: RealTest fills at prices rounded to the cent, which moves a $13 trade's return by up to
0.08%. `compare.py` exits 0; with I-063's fixed 1e-4 tolerance it reports 21 differences, all rounding.
Line 1 (futures) was run in Python, as in I-063; there is no RealTest script for it.

## Still open
- The live record from December 2026 on GLD, SLV, GC and SI: the only test of the gold lead itself that nothing
  here can supply.
- GLD shares outstanding around year-end (the guessed cause): no history held.

