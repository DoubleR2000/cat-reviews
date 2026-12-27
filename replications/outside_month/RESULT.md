# I-039 Outside month — result (2026-12-05)

**Verdict: Avoid.** Outside the book's years, the month after an S&P 500 outside month made 0.00% in price after costs,
against +0.67% for any month (73 cases, edge −0.67%, Welch t −1.19, 95% range −1.78% to +0.43%). The smallest edge the
test finds eight times in ten is 1.61% a month. In the book's own years: +2.45% vs +0.82%, 15 cases, t +1.66.

| Window | Cases | Next month, net | Any month | Edge | Welch t | Win |
|---|---|---|---|---|---|---|
| 1962–1992 | 40 | +0.13% | +0.59% | −0.46% | −0.59 | 50% |
| Book 1993–2003 | 15 | +2.45% | +0.82% | +1.64% | +1.66 | 73% |
| 2004–today | 33 | −0.17% | +0.77% | −0.94% | −1.16 | 48% |
| **Out of sample** | **73** | **0.00%** | **+0.67%** | **−0.67%** | **−1.19** | 49% |

- **Rule** (Altucher, *Trade Like a Hedge Fund*, T12): a month whose high is strictly above the prior month's high
  and low strictly below its low; buy at its close, sell at the next month's close; 0.10% round trip.
- **Data:** S&P 500 price index, our daily file (compiled from TradingView, to 1979, and Barchart; not
  included), copied 2026-12-05 to
  `research/data/rt/sp500_2026-12-05/` (sha256 26f25b8e…). Monthly bars from daily, January 1962 to November 2026
  (daily highs and lows much wider than the index's moves until 1982). No dividends on either side.
- **Verdict lines** were set before this run (I-039's card), but after the per-window averages had been seen
  while counting cases; they come from the card's earlier "A no" and the book's own gap.
- **Two engines:** Python (`run.py`) and RealTest (`rt/outside_month.rts`) give the same 88 trades, each
  held one month; the largest difference in return is 0.00001% before costs and 0.009% after them (`compare.py`).
- **Beside the verdict** (`checks.py`, `checks.json`): 1982 on, SPY at the close and at the next open, the worst months.

Reproduce: `run.py --live`, then RealTest `-import` and `-test` on the .rts, then `compare.py`.
