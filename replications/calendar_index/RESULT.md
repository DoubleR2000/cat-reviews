# I-029, I-033, I-037 — three index trades (2026-12-05)

Verdict lines were written in each idea's card BEFORE any return was computed (only signal counts were seen).
Costs 0.05% round trip. Edge = the idea's mean trade after costs minus its baseline's mean; t = Welch.
Python (`run.py`) and RealTest (`rt/calendar_index.rts`) agree on every trade: 111 + 334 + 77 + 77
(`compare.py`, exit 0; the first RealTest version disagreed on 4 trades and the check exited 1, see I-037).

## I-029 End-of-month panic — **Avoid**
Buy QQQ at the close of the month's last trading day if it fell ≥ 1% that day; sell at the next open
(Altucher, *Trade Like a Hedge Fund*: +1.32% a trade, 13 trades, 1999–2003).

| Window | Trades | Trade, net | Every close → open | Edge | t |
|---|---|---|---|---|---|
| QQQ book years 1999-03 → 2003-06 | 16 | +0.66% | +0.09% | +0.57 pp | +1.81 |
| **QQQ after 2003-06 (judged)** | **44** | **−0.02%** | **+0.05%** | **−0.07 pp** | **−0.49** |
| SPY 1993 → (reported) | 51 | −0.07% | +0.03% | −0.10 pp | −0.71 |

The book's years show half its edge; after them it is gone, on both ETFs.

## I-033 Fourth straight down close — **Marginal** (indistinguishable from nothing)
Buy at the close of the 4th straight down close, sell at the next close (Altucher: SPY +0.66%, QQQ +0.94%).

| Window | Trades | Trade, net | Every day | Edge | t |
|---|---|---|---|---|---|
| Book years to 2003, SPY + QQQ | 91 | +0.01% | +0.03% | −0.03 pp | −0.10 |
| **From 2004, SPY + QQQ (judged)** | **243** | **+0.08%** | **+0.05%** | **+0.03 pp** | **+0.26** |
| SPY from 2004 | 125 | +0.18% | +0.04% | +0.14 pp | +1.01 |
| QQQ from 2004 | 118 | −0.03% | +0.06% | −0.09 pp | −0.59 |

Marginal only because the edge is above zero: +0.03 pp with t 0.26 is noise. **Reading checked after the run (not
judged):** the book probably counted 4 OR MORE down closes. SPY 1993–2003 gives +0.61% gross that way (+0.43% on
exactly the 4th), close to the book's +0.66%. Out of sample from 2004, 4-or-more gives 413 trades, edge
+0.17 pp, t +1.74: still Marginal, below the Tradeable bar. SPY carries it; QQQ does not.

## I-037 Autumn seasonal — **Avoid**
Donnelly, *Alpha Trader*: US stocks trade poorly 16 Sep → 9 Oct (shown on 1990–2020). Judged as a short of the
S&P 500 from the last close before 16 Sep to the last close on or before 9 Oct (15 trading days, median),
against every 15-day window of the same years.

| Years | Windows | Short, net | Every 15-day window (short) | Short edge | t |
|---|---|---|---|---|---|
| **1950–1989 + 2021–2026 (judged)** | **46** | **−0.62%** | **−0.62%** | **0.00 pp** | **−0.01** |
| Author's 1990–2020 | 31 | +1.57% | −0.62% | +2.18 pp | +2.21 |
| 10 Oct → 31 Dec long, out of sample (reported) | 46 | +2.44% | +2.06% | +0.38 pp | +0.41 |

Real in the author's window, absent everywhere else: a pattern found in the sample it was shown on.

**RealTest trap found:** the first version picked the entry and exit days with a weekday rule ("the next
weekday is on or after the 16th"). It missed the 1968 Wednesday closures and the September 2001 closure, so a
1968 short was held into 1969 and four trades differed from Python. Reading the next bar's date
(`Day[-1]`, `Month[-1]`: a negative offset is allowed for dates, never for prices) matches Python exactly.

## Data
SPY / QQQ: our daily ETF store, copied 2026-12-05 (ends 2026-11-20; split-adjusted, no dividends, the same
for every baseline). S&P 500: our daily index file (compiled from TradingView, Investing.com and Barchart),
copied 2026-12-05, from 1950. Not included in the repo; see README.md.

Reproduce: `run.py --live`, RealTest `-import` and `-test` on the .rts, then `compare.py`.
