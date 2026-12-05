# I-018 Step 2: verdict lines, set before the run

Set and confirmed by Riccardo on 2026-12-05, before Step 2 has run. Committed here first; the result
will come in a later commit.

**Step 2:** the paper's rules on the 31 SPDR sector ETFs, dividends reinvested, with costs, 2005 → 2024-03
(the paper's section 6), then 2024-04 → today as out of sample.

**Judged on:** out of sample = 2024-04 → today, after costs, against buy-and-hold SPY.

- **Tradeable:** out-of-sample Sharpe above SPY's and ≥ 0.5, still significant after the number of variants tried
  (deflated Sharpe), and positive in each half of 2005 → 2024-03.
- **Marginal:** out-of-sample return > 0 but short of Tradeable, and max drawdown ≤ SPY's.
- **Avoid:** out-of-sample return < 0, or max drawdown > 1.5 × SPY's.
- **Too few trades:** fewer than 30 out-of-sample round trips.
