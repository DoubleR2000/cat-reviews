# I-064 Gold and silver at the turn of the year: verdict lines, set before the run

Written 2026-12-08 from the plan Riccardo approved that day ("test on platinum palladium and miners"); the verdict
lines below are the ones in that approved plan, word for word in substance. No window return on any judged series
below has been computed. Timestamped (`tools\stamp.py stamp`) and committed before the run; the results come in a
later commit. Not pushed before the review is approved.

**What was already looked at (disclosed):** the I-063 reports (`replications/santa_rally/mechanisms.py`) measured
gold and silver over this window after the I-063 verdict: GLD +1.58 pp a year over a normal stretch (t 3.07), SLV
+2.54 (t 3.03); gold futures (GC) 2004–25 +1.80 (t 3.66) but 1975–2003 +0.15 (t 0.16); silver (SI) 2004–25 +2.65
(t 2.99). That is how this idea was found, so gold and silver are **reported, never judged**. Platinum (PL),
palladium (PA), GDX and GDXJ appear in no I-063 script or output (grep, 0 hits).

**Measured before writing this (read-only, volumes only, no returns):** under the contract rule below, PL has a
window in every year 1968–2025 and PA 1977–2025; Barchart records volume on those windows from 2001 only (earlier
bars have real high-low ranges but volume 0). GDX starts 2006-05-22, GDXJ 2009-11-11.

**Why it might work:** new-year buying of gold funds since GLD's launch in November 2004 (a guess; the gold-futures
effect appears only after 2004). It predicts the effect most in gold, less in silver and the miners (which hold
gold exposure), and little in platinum and palladium (industrial metals with small fund holdings). A "yes" on PL/PA
would point to a wider precious-metals or year-end commodity flow; a "no" there leaves the gold lead unproven,
not refuted. The miners are equities: their result also carries any equity turn-of-year effect, so SPY over the
same years is reported beside them.

**The rule (Yale Hirsch's window, as in I-063):** buy at the close of the 6th-last trading day of the year, sell at
the close of the 2nd trading day of January. Trading days are each market's own.

## Data rules (set before the run)
- **Futures contract rule:** hold the nearest **main-cycle** contract whose delivery month begins at least 25
  calendar days after the window's exit. Main cycle: PL January, April, July, October; PA March, June, September,
  December (the serial months Barchart also lists are thin and are never used, for the window or the baseline).
  In practice: PL April, PA March. Return = the contract's close-to-close change ÷ the entry close (an excess
  return, no stitching). A window not wholly inside one contract's bars is skipped and counted. This differs from
  I-063, which used any listed month.
- **ETFs:** total return (`prices.total_return`, dividends from the Chronos ETF corporate actions file). GDX goes
  ex-dividend around 20–23 December, often inside the window: total return includes it.
- **Copy:** `data/rt/gold_turn_2026-12-08/` with sha256 per file in `PROVENANCE.txt`.

## The measure (both lines; I-063's unchanged)
- **Trade return:** the window's close-to-close return, minus **0.05% round trip** (assumed, not measured: a tick
  plus commission).
- **Baseline:** that series' mean 7-trading-day return per calendar day, over the line's judged years and under the
  same contract rule, × the window's calendar span.
- **Edge per series-year:** trade return minus baseline. **Per year:** the mean over the line's series trading that
  year. **t:** one-sample t of the yearly edges.
- **The bar.** 6 ideas tested before I-063, its 4 judged lines, and these 2 lines: `tools/bar.py 12` →
  **t ≥ 2.64**, one-sided (long), as the lead says.

## Line 1, judged: metals — PL + PA, windows 2004 → 2025 (22 years)
## Line 2, judged: gold miners — GDX + GDXJ total return, windows 2006 → 2025 (20 years)

| Verdict (each line) | Line |
|---|---|
| **Tradeable** | mean yearly edge ≥ +0.50 pp and t ≥ 2.64 |
| **Marginal** | edge > 0, short of that |
| **Avoid** | edge ≤ 0 |
| **Too few trades** | fewer than 20 years |

## Reported, not judged
1. Each market alone; PL 1968–2003 and PA 1977–2003 (volume not recorded before 2001); by decade.
2. danw's Dec 24 → Jan 5 window beside Hirsch's.
3. Miners: the worst fill (entry bar's high, exit bar's low) and the break-even cost; SPY over the same years.
4. Gold, silver (GLD, SLV, GC, SI) restated for comparison, labelled as seen.
5. Python vs RealTest on every miners trade (`compare.py`). The futures line is Python only, as in I-063.

## Not tested here
The live record from December 2026 on GLD, SLV, GC and SI (the rest of the I-064 design): one observation a year.
GLD shares outstanding around year-end: history not held (daily capture since 2026-12-03).
