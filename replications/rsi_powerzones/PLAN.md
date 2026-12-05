# I-041 RSI(4) PowerZones: verdict lines, set before the run

Set on 2026-12-05 from the plan Riccardo approved that day, before any result was computed. Committed here
first; the results come in a later commit.

**The rule (Connors & Alvarez, *Buy the Fear*, PowerZones):** SPY closes above its 200-day simple moving
average; RSI(4) (Wilder) closes under 30: buy on the close. While the trade is open, if RSI(4) closes under 25,
buy a second, equal unit on the close. Sell everything on the close when RSI(4) closes above 55.
Variant 25/20 reported beside it.

**Judged on:** SPY, 2018-01-01 → the latest bar held (years the book never saw), rule 30/25.

- **Trade return:** the average of its units' returns (equal units), net of 0.05% a side per unit.
- **Baseline:** SPY's close-to-close return over the trades' median holding length (in bars), from every day
  SPY closed above its 200-day SMA in the same years.
- **Edge:** mean trade return minus mean baseline return. **t:** Welch's t of the two samples.

| Verdict | Line |
|---|---|
| **Tradeable** | edge ≥ +0.20 pp and t ≥ 2.39 (`tools/bar.py 6`: the 6th idea the CAT has tested) |
| **Marginal** | edge > 0, short of Tradeable |
| **Avoid** | edge ≤ 0 |
| **Too few trades** | fewer than 30 trades |

**Reported, not judged:** the book's own years (SPY 1993 → 2017, both 30/25 and 25/20, against his 202 trades,
90.59% winners, +1.73% average, 4.95 days; 147, 92.52%, +1.89%, 4.84 days) and 2009 → 2017 (his 62 trades,
96.77%). Then the same rule on the longest-history tradable ETF per European and UK market held (FTSE 100,
FTSE 250, DAX, CAC 40, Euro Stoxx 50, AEX, IBEX, FTSE MIB), each with its own 200-day SMA, 0.10% a side,
split at 2018. For every market and period: the return 1, 2, 3, 5 and 10 days after each signal, with % up,
average win, average loss, mean, standard deviation, Welch's t against all uptrend days and a permutation
p-value from 10,000 random draws of uptrend days.
