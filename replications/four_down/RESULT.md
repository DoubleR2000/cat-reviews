# I-033 Four down closes — result (2026-12-05)

**Verdict: Marginal.** From 2004, buying SPY and QQQ at the 4th down close in a row and selling at the next close made +0.07% a trade after costs, against
+0.05% for any day of those years: edge +0.03%, Welch t +0.26, 243 trades, 95% range −0.18% to +0.23%. The smallest edge the test finds eight times in ten is
0.29%. Without its best trade (SPY, bought 8 April 2025) the edge is −0.02%, below zero.

| 4th down close only | Trades | Trade, net | Any day | Edge | t | Won |
|---|---|---|---|---|---|---|
| The book's years to 2003, SPY + QQQ | 91 | +0.01% | +0.03% | −0.03% | −0.10 | 56 |
| **From 2004, SPY + QQQ (judged)** | **243** | **+0.07%** | **+0.05%** | **+0.03%** | **+0.26** | 137 |
| SPY from 2004 | 125 | +0.18% | +0.04% | +0.14% | +1.01 | 72 |
| QQQ from 2004 | 118 | −0.03% | +0.06% | −0.09% | −0.59 | 65 |

| 4 or more down closes (not judged) | Trades | Trade, net | Any day | Edge | t | Won |
|---|---|---|---|---|---|---|
| The book's years to 2003, SPY + QQQ | 130 | +0.67% | +0.03% | +0.64% | +2.55 | 90 |
| From 2004, SPY + QQQ | 413 | +0.22% | +0.05% | +0.17% | +1.74 | 236 |
| SPY from 2004 | 202 | +0.23% | +0.04% | +0.20% | +1.39 | 121 |
| QQQ from 2004 | 211 | +0.20% | +0.06% | +0.15% | +1.06 | 115 |

- **Rule** (James Altucher, *Trade Like a Hedge Fund*, 2004): buy after four straight down closes, sell at the next close. The book shows +0.66% a trade on
  SPY, 1993–2003, and +0.94% on 42 QQQ trades. The second reading gives +0.61% and, to June 2003, +0.94% on 42; the first gives +0.43% and −0.80% on 28. Before costs.
- **Data:** SPY and QQQ, our daily files (not included), copied 2026-12-05, to 2026-11-20. Split-adjusted, no dividends.
- **Costs:** 0.05% for the round trip on the trade, none on the baseline.
- **Two engines:** `compare.py` finds the same 334 and 543 trades in Python and RealTest: same days, and the largest gap in a return is 0.007% after costs.
- **Beside the verdict:** `checks.py`, `checks.json`.

Reproduce, with the price files the README names: `run.py --live`, then RealTest `-import` and `-test` on `rt/four_down.rts`, then `compare.py`.
