# I-037 Autumn seasonal — result (2026-12-05)

**Verdict: Avoid.** Outside the author's years, a short of the S&P 500 from the last close before 16 September to the last close on or before
9 October made −0.62% a trade after costs, against −0.61% for a short of any 17-day stretch of those years: edge 0.00% (−0.004%), Welch t −0.01, 46 trades,
95% range −1.02% to +1.01%. The smallest edge the test finds eight times in ten is 1.47%.

| Years | Trades | Trade, net | Any stretch as long | Edge | t | Won |
|---|---|---|---|---|---|---|
| **1950–1989 and 2021–2026 (judged)** | **46** | **−0.62%** | **−0.61%** | **0.00%** | **−0.01** | 19 |
| The author's 1990–2020 | 31 | +1.56% | −0.62% | +2.18% | +2.21 | 18 |
| 10 October to 31 December, long, 1950–1989 and 2021–2025 (not judged) | 45 | +2.65% | +2.04% | +0.61% | +0.65 | 34 |

- **Rule** (Brent Donnelly, *Alpha Trader*, 2021, chapter 12): US stocks trade poorly from 16 September to 9 October, shown on 1990–2020.
- **Data:** S&P 500 price index, our daily file (not included), copied 2026-12-05, closes from 1950-01-03 to 2026-12-04. No dividends.
- **Costs:** 0.05% for the round trip on the trade, none on the baseline. With the same cost on both the edge is +0.05%.
- **Two engines:** `compare.py` finds the same 77 autumn trades and 76 finished year-end trades in Python and RealTest: same days, returns
  within 0.01% before costs and 0.02% after them.
- **Beside the verdict:** `checks.py`, `checks.json`.

Reproduce, with the S&P 500 file the README names: `run.py --live`, then RealTest `-import` and `-test` on `rt/autumn_seasonal.rts`, then `compare.py`.
