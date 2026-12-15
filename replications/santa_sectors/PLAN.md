# I-063 Santa Claus rally, sectors: verdict lines, set before the run

Written 2026-12-08 from the plan Riccardo approved that day ("testing EU and UK equity etfs to complement the work
done in the indices / what about sectors (XLI, XLK, etc) and the EU ones"). No window return on any series below
has been computed. Timestamped (`tools\stamp.py stamp`) and committed before the run; the results come in a later
commit. Not pushed before the review is approved.

**What was already looked at (disclosed):** I-063 measured this window on 29 well-known indices (reported, never
judged), among them the S&P 500, FTSE 100 and 250, DAX, CAC, Euro Stoxx 50, SMI, IBEX, FTSE MIB, AEX, OMXS30, ATX
and BEL20. Since 2010 the US edge is negative and the European ones faded. No sector and none of the European funds
below appears in any I-063 or I-064 script or output (grep, 0 hits).

**Why sectors, and why spreads.** All the sectors together are the index again, which has been seen. What is new is
the difference between sectors, and each mechanism predicts one with a sign:
1. **Tax-loss selling ends:** investors sell the year's losers before 31 December and the selling stops (or they buy
   back) after. Predicts: **the year's losing sectors beat its winning sectors** over the window.
2. **Holiday risk appetite:** thin, optimistic trading and new-year inflows. Predicts: **cyclical sectors beat
   defensive ones** over the window.
3. **Window dressing** (reported only, no clean sign over a window that straddles the turn): managers buy the
   year's winners before 31 December and drop them after, so winners lead in the December part and losers in the
   January part.

**The rule (Yale Hirsch's window, as in I-063):** buy at the close of the 6th-last trading day of the year, sell at
the close of the 2nd trading day of January. Trading days are each series' own.

## Data rules (set before the run)
- **US sectors:** the nine original Select Sector SPDRs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY), total return
  (`prices.total_return`, with dividends). XLRE (2015) and XLC (2018) join only the reported tables, so the judged
  set stays the same nine every year.
- **European sectors:** the 19 STOXX Europe 600 supersector net-return indices: food & beverage (SX3R), chemicals
  (SX4R), utilities (SX6R), banks (SX7R), real estate (SX86R, from 2001), technology (SX8R), autos & parts (SXAR),
  health care (SXDR), energy (SXER), financial services (SXFR), insurance (SXIR), telecoms (SXKR), media (SXMR),
  industrial goods & services (SXNR), construction & materials (SXOR), basic resources (SXPR), personal & household
  goods (SXQR), retail (SXRR), travel & leisure (SXTR). STOXX launched them in 1998; earlier values are STOXX's
  own back-calculation.
- **Copy:** `data/rt/santa_sectors_2026-12-08/` with sha256 per file in `PROVENANCE.txt`.

## The measure (all lines; I-063's unchanged)
- **Trade return:** the window's close-to-close return, minus **0.05% round trip** (assumed).
- **Baseline:** that series' mean 7-trading-day return per calendar day, over the line's judged years, × the window's
  calendar span. **Edge per series-year:** trade return minus baseline.
- **Year-to-date rank:** each series' return from the last close of the previous year to the window's entry close.
  Only prices up to the entry are used.
- **Spread per year:** mean edge of group A minus mean edge of group B. **t:** one-sample t of the yearly spreads.
- **The bar.** 12 tests before this (6 ideas, I-063's 4 lines, I-064's 2) and these 3: `tools/bar.py 15` →
  **t ≥ 2.71**, one-sided (the sign each mechanism predicts).

## Line 1, judged: US, the year's losers − winners, 1999 → 2025 (27 years)
The nine SPDRs ranked on year-to-date return: the bottom 3 − the top 3.

## Line 2, judged: Europe, the year's losers − winners, 1992 → 2025 (34 years)
The STOXX supersectors ranked on year-to-date return: the bottom 5 − the top 5 (of 18 before 2001, 19 after).

## Line 3, judged: cyclical − defensive, US and Europe pooled, 1999 → 2025 (27 years)
- **US:** XLK, XLY, XLB, XLI, XLF − XLP, XLU, XLV.
- **Europe:** technology, autos & parts, basic resources, industrial goods & services, banks − food & beverage,
  utilities, health care, telecoms.
- **Per year:** the mean of the US spread and the European spread.

| Verdict (each line) | Line |
|---|---|
| **Tradeable** | mean yearly spread ≥ +0.50 pp and t ≥ 2.71 |
| **Marginal** | spread > 0, short of that |
| **Avoid** | spread ≤ 0 (the mechanism's sign is wrong here) |
| **Too few trades** | fewer than 20 years |

## Reported, not judged
1. Each sector alone: edge, t and share of years up, US and Europe in their own tables; by decade. The bar for 28
   sectors tested one by one is shown beside them (`tools/bar.py`), so a single sector is not read as a finding.
2. The window split at the turn: entry → last close of December, and first close of January → exit, for the
   year's winners and losers (window dressing).
3. Europe's lines 2 and 3 from 1999 only (after the back-calculation).
4. Lines 1 and 3 with XLRE and XLC added once they exist.
5. **European funds against their own index, same years:** EWU and ISF against the FTSE 100; EWG against the DAX;
   FEZ and EXW1 against the Euro Stoxx 50; VGK, EZU, EXSA and IMEU against the STOXX Europe 600 (net return). The
   funds are total return; FTSE 100, DAX and Euro Stoxx 50 are the price indices already seen. US-listed funds
   close at the US close and trade in dollars.
6. Python vs RealTest on every trade of the nine SPDRs (`compare.py`). The STOXX indices are not tradeable: Python
   only.

## Not tested here
The European sector ETFs themselves (the volumes we hold are from secondary German venues, not their main market).
Single stocks.
