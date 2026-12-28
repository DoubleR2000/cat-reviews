# I-029 End-of-month panic — result (2026-12-05)

**Verdict: Avoid.** After June 2003, buying QQQ at the close of a month's last day that fell 1% or more from the day before's close, and selling at the next open, made −0.02% a trade
after costs, against +0.05% for any night of those years: edge −0.07%, Welch t −0.49, 44 trades, 95% range −0.35% to +0.21%. The smallest edge the test finds eight
times in ten is 0.39%.

| Fall from the day before's close | Trades | Trade, net | Any night | Edge | t | Won |
|---|---|---|---|---|---|---|
| QQQ, the book's years (March 1999 to June 2003) | 16 | +0.66% | +0.09% | +0.57% | +1.81 | 11 |
| **QQQ, after June 2003 (judged)** | **44** | **−0.02%** | **+0.05%** | **−0.07%** | **−0.49** | **25** |
| SPY, before QQQ existed (1993 to March 1999) | 9 | −0.18% | +0.06% | −0.24% | −0.84 | 4 |
| SPY, the book's years | 9 | +0.36% | +0.02% | +0.33% | +2.31 | 6 |
| SPY, after June 2003 | 33 | −0.15% | +0.03% | −0.18% | −0.91 | 19 |

| Fall from the day's open (not judged) | Trades | Trade, net | Any night | Edge | t | Won |
|---|---|---|---|---|---|---|
| QQQ, the book's years (March 1999 to June 2003) | 14 | +1.38% | +0.09% | +1.29% | +3.10 | 12 |
| QQQ, after June 2003 | 35 | +0.16% | +0.05% | +0.12% | +1.10 | 21 |
| SPY, before QQQ existed (1993 to March 1999) | 9 | −0.29% | +0.06% | −0.35% | −1.37 | 3 |
| SPY, the book's years | 11 | +0.37% | +0.02% | +0.35% | +2.66 | 8 |
| SPY, after June 2003 | 32 | −0.12% | +0.03% | −0.14% | −0.75 | 17 |

- **Rule** (James Altucher, *Trade Like a Hedge Fund*, 2004): by our notes, the book shows +1.32% a trade on 13 trades of QQQ, 1999 to mid-2003. The fall from the open gives +1.43% on 14, before costs;
  the fall from the close before gives +0.71% on 16.
- **Data:** QQQ and SPY, our daily files (not included), copied 2026-12-05, to 2026-11-20. Split-adjusted, no dividends.
- **Costs:** 0.05% for the round trip on the trade, none on the baseline.
- **Two engines:** `compare.py` finds the same 111 and 101 trades in Python and RealTest: same days, and the largest gap in a return is 0.005% after costs.
- **Beside the verdict:** `checks.py`, `checks.json`.

Reproduce, with the price files the README names: `run.py --live`, then RealTest `-import` and `-test` on `rt/month_end_panic.rts`, then `compare.py`.
