# I-039 Outside month — result (2026-12-05)

**Verdict: Avoid.** Outside the book's years, the month after an S&P 500 outside month earns nothing:
0.00% a month after costs, against +0.67% for an average month (73 cases, edge −0.67 pp, Welch t −1.19).
In the book's own years it reproduces (+2.45% vs +0.82%, 15 cases), so the claimed edge belongs to 1993–2003.

| Window | Cases | Next month, net | Any month | Edge | Welch t | Win |
|---|---|---|---|---|---|---|
| 1962–1992 | 40 | +0.13% | +0.59% | −0.46 pp | −0.59 | 50% |
| Book 1993–2003 | 15 | +2.45% | +0.82% | +1.64 pp | +1.66 | 73% |
| 2004–today | 33 | −0.17% | +0.77% | −0.93 pp | −1.15 | 48% |
| **Out of sample** | **73** | **0.00%** | **+0.67%** | **−0.67 pp** | **−1.19** | 49% |

- **Rule** (Altucher, *Trade Like a Hedge Fund*, T12): a month whose high is strictly above the prior month's high
  and low strictly below its low; buy at its close, sell at the next month's close; 0.10% round trip.
- **Data:** S&P 500 price index, our daily file (compiled from TradingView, Investing.com and Barchart; not
  included), copied 2026-12-05 to
  `research/data/rt/sp500_2026-12-05/` (sha256 26f25b8e…). Monthly bars from daily, 1962-01 → 2026-12
  (real highs and lows start 1962-01-02). No dividends on either side.
- **Verdict lines** were set before this run (I-039's card), but after the per-window averages had been seen
  while counting cases; they come from the card's earlier "A no" and the book's own gap.
- **Two engines:** Python (`run.py`) and RealTest (`rt/outside_month.rts`) give the same 88 trades, every
  return within 0.00001% (`compare.py`, exit 0; with one trade removed it exits 1).

Reproduce: `run.py --live`, then RealTest `-import` and `-test` on the .rts, then `compare.py`.
