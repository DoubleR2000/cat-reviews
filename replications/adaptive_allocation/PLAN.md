# I-065 Adaptive Asset Allocation: verdict lines, set before the run

Written 2026-12-09 from the plan Riccardo approved that day (two pages; page 1 = the book's portfolio). No return
after 2014-12-31 has been computed on any series below: `insample.py` cuts the data at that date before it
calculates anything. Timestamped (`tools\stamp.py stamp`) and committed before the run; results come in a later
commit. Not pushed before the review is approved.

**Source.** Butler, Philbrick & Gordillo, *Adaptive Asset Allocation: Dynamic Global Portfolios to Profit in Good
Times — and Bad* (Wiley, 2016), ch. 30 (the 10-asset universe), 31–35 (the build-up), Fig 35.7 (the portfolio
judged here): 1995–2014, 15.0% a year, volatility 9.4%, Sharpe 1.60, maximum drawdown −8.8%. The rules were first
published in the authors' 2012 white paper with the same settings.

**Why it might work** (book ch. 33–34): momentum — investors follow the crowd when they lack trusted information,
so recent winners keep winning for a few months; and volatility and correlation are far steadier than returns, so
weights built from them hold up. A "no" would mean either the momentum has gone, or the weighting adds nothing
after costs.

**What was already looked at (disclosed).** The book's years we share, 2007-06 → 2014-12 (`insample.py`, 91
months, 0.10% a side, next-close fills): the portfolio 10.7% a year, volatility 10.3%, Sharpe 1.04, maximum
drawdown −13.9%; equal weight 4.1%, 16.7%, 0.32, −43.0%. The largest daily moves in each fund fall in September –
December 2008 (EEM +22.8% on 13 Oct 2008, ICF −21.8% on 1 Dec 2008, GLD +11.3% on 17 Sep 2008): real market moves.

## The rule (Fig 35.7, as written; settings the book leaves open fixed here)
- **Universe:** VTI, VGK, EWJ, EEM, IEF, TLT, ICF, RWX, DBC, GLD (book ch. 30), total return, dividends added back
  in the run (`tools/prices.py`), from our ETF price store's prices and corporate-action records.
- **Signal:** at each month's last close, rank by the total return over the last **126 trading days** (six months).
- **Hold:** the top **5**, weighted for the lowest combined volatility: long only, weights summing to 1, from the
  covariance of the last **60 daily returns** (not stated in the book; 60 days is its volatility lookback and the
  2012 paper's). Fixed here; other lookbacks are reported, never judged.
- **Trade:** at the **next close** after the signal; **0.10% a side** on each unit of weight bought or sold (wider
  than the 0.05% round trip used for single index ETFs, because RWX, DBC and the bond funds turn over each month).
  Weights drift with prices between trades. Cash earns nothing (the portfolio is always fully invested).

## The judged line: 2015-01 → 2026-11 (143 months, after the book's data)
- **Baseline:** the same 10 funds equal-weighted, rebalanced at each month-end with the same fills and costs,
  scaled by **0.6159**: the portfolio's volatility over equal weight's on 2007-06 → 2014-12, measured before the
  run and fixed here. So the comparison is at equal risk, and the scale uses no judged month.
- **Edge per month:** portfolio return − 0.6159 × equal-weight return. **Edge:** the mean, × 12 for % a year.
  **t:** one-sample t of the 143 monthly edges.
- **The bar.** 15 tests before this (6 ideas, I-063's 4 lines, I-064's 2, I-063 sectors' 3) and this line:
  `tools/bar.py 16` → **t ≥ 2.73**, one-sided.

| Verdict | Line |
|---|---|
| **Tradeable** | edge ≥ +2% a year and t ≥ 2.73 |
| **Marginal** | edge > 0, short of that |
| **Avoid** | edge ≤ 0 |

**Power (reported beside the verdict):** `tools/bar.py 16 --sd 2.6077 --edge 0.6386 --cases 143` → "with 143 cases
this test detects edges ≥ 0.78% a month; the claimed 0.64% needs 214 cases". The spread (2.61% a month) and the
edge (0.64% a month, about 7.7% a year) are the 2007–14 values above. So a Tradeable needs an edge of about 7% a
year after 2014, and even the edge the book's own years show would be missed more often than not. A Marginal here
means "the data can't tell", not "no edge".

## Reported, not judged (page 1)
1. The book's ladder (Figs 35.2–35.7) on 2007-06 → 2014-12, the book's basis (signal-day close, no costs), beside
   yearly values read from the book's charts. If our 2007–14 portfolio is far from the book's curve over those
   years, stop and report before anything else.
2. From the white paper on (2012-06 →), each year, and the judged years split in two halves.
3. Costs: trades and turnover a year; 0.05 / 0.10 / 0.25% a side; the cost a side that takes the edge to zero;
   signal-day close vs next close.
4. Equal weight rebalanced every 1, 3, 6 and 12 months; 60% VTI / 40% IEF monthly.
5. The ladder after 2014, one change at a time: equal weight → inverse volatility → minimum variance → top 5 equal
   → top 5 inverse volatility → top 5 minimum variance.
6. Weekly: the same rule at each week's last close; then scaled to an 8% volatility target (no leverage), as in
   ch. 36, whose further "engineering improvements" the book does not describe.
7. Settings: momentum 21–252 days × top 2–7 × covariance 20–250 days × rebalance day; the book's point in the whole
   spread, 2007–14 and 2015 on.
8. Overfitting: where the book's settings rank in the 2007–14 grid and after; random 10-fund universes from a wider
   list; the Sharpe after publication against before.

**Edited after the run (2026-12-10), then timestamped again.** The Universe line named the private system our
ETF prices come from; it now says only that they come from our ETF price store. No verdict line, scale, bar,
period or number changed. The text first stamped before the run, and its proof, are kept privately and can be
shown on request; anyone holding them can check that the only difference is the wording above.
