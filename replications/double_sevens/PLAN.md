# I-073 Double 7's: verdict lines, set before the run

Set on 2026-12-15 from the plan Riccardo approved that day, before any result was computed. Seen before writing:
the book's own years (reproduction, below), and signal COUNTS only for the judged periods. Committed and
timestamped here first; the results come in later commits.

**The rule (Connors & Alvarez, *Short Term Trading Strategies That Work*, 2009, ch. 10):** the market closes above
its 200-day simple moving average and closes at a 7-day closing low (today's close at or below each of the last 7
closes, today included) → buy. Sell at the first later close that is a 7-day closing high (today included).
One position at a time; a trade still open on the last bar is left out.

**Fills.** The book buys and sells on the signal's close. The judged lines (except Line 2) trade at the **next
open** in and out (Riccardo, 2026-12-15): the signal is only known at the close. Close fills are reported beside them.

**Prices.** Total-return prices (dividends added in the run, `rsi_powerzones/prices.total_return`), from each
series' clean start (`prices.clean_start`), for the signal and the returns alike: on a price series an ex-dividend
drop can make a false 7-day low (bond ETFs pay monthly). The book read price only; that reading is reported.
Line 2 is the S&P 500 price index: no dividends.

## Judged lines

For every line:
- **Trade return** = exit fill / entry fill − 1, net of the cost a side.
- **Baseline** = the same fill-to-fill return over the trades' median holding length in bars, from every
  day of the same market and years whose close was above its 200-day SMA (filled as the trades are: next open →
  open h bars later; close → close for Line 2).
- **Edge** = mean trade return − mean baseline return. **t** = Welch's t of the two samples.

| Line | Market, years | Fill, cost a side | Tradeable needs |
|---|---|---|---|
| 1 | SPY, 2008-01-01 → latest bar held (after publication; the book's data ends 2007) | next open, 0.05% | edge ≥ +0.20 pp and t ≥ 2.85 (`tools/bar.py 23`) |
| 2 | S&P 500 index, 1950-01-01 → 1992-12-31 (before publication and before SPY) | close, 0.05% (the index's opens before 1993 are not real prices: open = close or the prior close on most days) | edge ≥ +0.20 pp and t ≥ 2.87 (`tools/bar.py 24`) |
| 3 | The 8 Europe/UK local ETFs of I-041 (L100, MIDD, DBXD, DX2G, EXW1, TDT, LYXIB, DBXI) pooled, 2008-01-01 → latest, each with its own 200-day SMA and its own baseline | next open, 0.10% | edge ≥ +0.20 pp and t ≥ 2.88 (`tools/bar.py 25`), t clustered by entry week (the markets move together) |

On every line: **Marginal** = edge > 0, short of Tradeable · **Avoid** = edge ≤ 0 · **Too few trades** = fewer than 30.

**Power (step 18).** The spread and edge are measured on the book's own years: SPY 1993–2007 with the book's fill,
156 trades, sd 1.86% a trade, median hold 6 bars, edge +0.62 pp over uptrend days.
- Line 1: `bar.py 23 --sd 0.0186 --edge 0.0062 --cases 189` → detects edges ≥ 0.50%; the claimed 0.62% needs 123 cases.
- Line 2: `bar.py 24 ... --cases 347` → detects ≥ 0.37%; needs 124.
- Line 3: 1,252 trades nominal (signal counts: L100 186, MIDD 167, DBXD 180, DX2G 143, EXW1 148, TDT 165, LYXIB 130,
  DBXI 133). Clustering by week lowers the effective count; the page reports both.

## The sequence: from "is the claim real?" to "would I trade it?"

Everything below is reported, not judged: many markets, parameters and splits, so some results will look good by
luck. The order follows the scientific method (`docs/science.md`): reproduce the observation, test the prediction,
then **try to disprove it** before asking whether it is robust, why it works, where it travels and whether it
is tradeable. Each act asks one question. If the answer is no, the acts after it are still run, but they are read
as "what explains the result", not as "how to improve it". Additions asked for by Riccardo on 2026-12-15 are
marked (R).

### Act 1: Is the claim real? (observation, replication of the source)
1. **The book, reproduced** on its own basis: prices as traded (QQQ split-adjusted), close fills, no costs, to
   2007-12-31; SPY with the 200-day SMA read on the S&P 500 index (his 153 trades fit that reading: 156 against
   SPY's own 140). Targets: SPY 153 / 80.4% / +0.85% / 122.36 points; QQQ 68 / 79.4% / +0.93% / 31.30; FXI 26 /
   76.9% / +1.41% / 33.20; EWZ 63 / 81.0% / +1.82% / 52.75; ch. 2's 10-day version (no filter, exit above the
   10-day SMA): 1,048.70 points, 73.5%.
   **Stop rule:** a table off by more than 5 trades or 0.10 pp → stop and report before any judged number.

### Act 2: Can the instrument be trusted? (before believing any number)
2. **No future data:** the truncation test (trades before a cut date unchanged when later bars are removed).
3. **Prices:** the signal on total-return prices against the book's price-only signal. On a price series an
   ex-dividend drop can fake a 7-day low (bond ETFs pay monthly); the count of such false signals is reported.
4. **Two engines:** Python and RealTest list the same trades on Line 1 and the US ETFs; every difference counted.

### Act 3: Does the prediction hold? (the experiment)
5. **The three judged lines** above: after publication (SPY 2008 →), before it (S&P 500 1950–1992), and Europe/UK.
6. **Fills and costs, worst case last:** the book's close fill → next open (R, judged) → worst fills (buy at the
   signal bar's high, sell at the exit bar's low) → the break-even slippage (the cost a side that takes the edge
   to zero).

### Act 4: Is it really this signal? (try to disprove it: rival explanations, one at a time)
7. **Signal or exit?** Random uptrend entries with the same 7-day-high exit. If they do as well, the exit is
   doing the work, not the 7-day low.
8. **Is it just I-041 again?**
   - the share of Double 7 entries within 5 bars of an I-041 entry;
   - the correlation of daily P&L;
   - Double 7's daily returns regressed on I-041's and SPY's (what alpha is left over).
9. **Is it the trend filter?** (R) The same long rule below the 200-day SMA (against downtrend days), with no
   filter at all (ch. 2), and with the 12-month return above zero instead of the 200-day SMA.
10. **Is it the calendar?** The share of entries and of profit in the last 5 and first 3 trading days of a month
    (I-074) and in FOMC weeks, against those days' share of all uptrend days.
11. **Is it the overnight return?** Each trade split into its overnight (close → open) and session (open →
    close) parts; the book's own ch. 7 says the index's gains come overnight (I-072).
12. **Is it a few lucky trades?** The share of profit from the best 3, 5 and 10 trades; the edge without the best 5.
13. **Is it risk, not skill?**
    - beta while in a trade;
    - skew, and the worst trades of 2008, 2020 and 2022;
    - edge per unit of in-trade volatility;
    - the payoff against selling a one-week put;
    - portfolio statistics against buy and hold, and against buy and hold scaled to time invested (`perf.stats`).

### Act 5: Is it robust, or one lucky setting? (the parameters)
14. **N = 2 to 40** (R): Double N (N-day low in, N-day high out) for every N, with trend filters none / 100 / 150 /
    200 / 250 days, as a heat map of edge and t. On SPY, an entry-N × exit-N grid. The share of cells with a
    positive edge is the result; the best cell is only the cell luck picked. The book claims 5 to 10 "all hold up".
    **Was 7 picked with hindsight?** In the book's own years (SPY 1993–2007), where does N = 7 rank among N = 2 to 40,
    and does it sit on a plateau (its neighbours 5–10 about as good) or on a spike? Then the rank correlation of all
    N between the book's years and 2008 → latest: near zero means the ranking was luck, as I-065's settings were
    (0.04). A plateau that holds its place after 2008 means 7 was not overfitted, whatever the book's reasons.
15. **Exits** (R): the same entries every time; only the exit changes, one family at a time, each against the
    book's exit. Each reports edge, t, win rate, average win and loss, worst trade, days held and time invested.
    Anything better found here is a new idea for the register (step 14), never a repair of the judged rule.
    - **15a. Price exits, once the 7-day high is hit** (sell into strength, later or differently): hold to the
      first down close after the high; hold to a close below the 5-, 10- or 20-day SMA (R: trailing the bounce);
      a 10- or 20-day high instead; RSI(2) above 70.
    - **15b. Protective exits** the book leaves out (its ch. 6 says stops hurt; tested, not assumed), each added to
      the book's exit on its own: a close below the 200-day SMA while in the trade; a disaster stop at 2 × the
      20-day average true range below entry.
    - **Is a better exit overfitted?** Every exit above is fixed now, before the run, so none is chosen after
      seeing results. Each is judged the way a fresh idea would be: pick the best exit on the book's years only,
      then see where it ranks after 2008; report how many exits were tried beside any gain (9 in 15a and 15b; the time exits of 15c are counted apart); and accept
      an improvement only if it holds across N = 5 to 10 and in the Europe/UK funds, not on SPY alone.
    - **15c. Time exits, a separate test** (R): time is not a price signal, so it is never mixed with the two
      families above.
      - A fixed hold of 1 to 20 days with no price exit: the curve of edge against days held shows how long the
        bounce lasts, and whether the 7-day high beats simply waiting the same median number of days.
      - The book's exit plus a time stop at 5, 10 and 20 days: how much the trades that drag on cost.
16. **Decay:** edge by decade (S&P index from 1950), a rolling 5-year edge on SPY, before and after 2009.

### Act 6: Does the why hold? (the reason makes its own predictions)
The why: whoever buys a short dip in an uptrend supplies liquidity to sellers who are not selling on value, and is
paid when the price comes back (Campbell, Grossman & Wang 1993). If that is the reason, three things follow.
17. **It pays more under stress** (Nagel 2012, to check): edge by VIX tercile at entry (VIX from 1990); and (R)
    realized volatility over 21, 42 and 63 days at entry, in quintiles with breakpoints from each market's own
    history up to that date (expanding, at least 252 days). Each quintile is compared with baseline days of the
    same quintile, since forward returns are wider when volatility is high.
18. **It pays more when selling is heavy** (R): the signal day's volume ÷ its 20- and 50-day average (known at
    the close, traded at the next open), quintiles built the same way. US ETFs; European volumes are one venue's
    only and are reported apart.
19. **It fails where prices trend:** bonds, gold and property (from `markets.csv`) should show less reversal than
    equities. If they reverse just as much, the liquidity reason is not the whole story.

### Act 7: Does it travel? (replication on markets the author never showed)
20. **US asset classes:** the 47 US ETFs of `markets.csv` by their groups (US broad, countries and regions,
    bonds / gold / property), 2008 → latest, next open, 0.05%.
21. **Sectors and industries** (R), each alone and pooled by group (pooled t clustered by entry week), data copied
    from Chronos Store at run time:
    - classic sectors: XLB XLE XLF XLI XLK XLP XLU XLV XLY (from 1998-12), XLRE (2015), XLC (2018);
    - industries: SOXX (2001), SMH (2011-12: today's VanEck fund, the older SMH is a different fund), IBB (2001),
      XBI, KRE, KBE, XHB, ITB, XRT, XME, XOP, GDX, ITA, IHI, KIE (2005–06), OIH (2011-12), IYR (2000), VGT (2004),
      IGV (2001), TAN, ICLN (2008), JETS (2015).
    The question: is reversal stronger in narrow, volatile industries than in broad sectors? (Act 6, read again
    across funds.)
22. **Europe and the UK, each alone** (Line 3 judges them pooled); the US and European results also in GBP for a
    British investor.

### Act 8: Would I trade it? (from a backtest to a book)
23. **Positions at once:** how many funds are in a trade on the same day; the pooled result counted per day, not
    per trade, so crowded days count once.
24. **With what we already trade:** I-041 alone against I-041 + Double 7 (Sharpe, drawdown, time invested).
25. **Capacity and turnover:** trades a year, days invested, the open auction's size against a position.

Not tested here: shorting 7-day highs below the 200-day SMA (the mirror). It goes to the register as a new idea.
Not tested here: single stocks. US single-stock prices including delisted names are not held; the stock version
is I-075 (parked).

## What a sceptical quant would ask, and where it is answered

| The question | Where |
|---|---|
| Reversal over a week in index ETFs is old and crowded. Why would anything be left after 2008? | Act 3 (line 1), Act 5 (16) |
| How many variants did you, and the author, try before this one? He shows 5 to 10 "all work": did he pick 7 because it was best? | Act 5 (14); the bar rises with every idea we test |
| An 80% win rate with a tight exit is often a short put in disguise: many small wins, rare large losses. | Act 4 (13) |
| Is the "edge" just higher market exposure after a fall, when volatility and expected returns are both higher? | Act 4 (13), Act 6 (17, against same-volatility days) |
| Is it a separate idea, or the same trade as I-041 and every other RSI dip-buy? | Act 4 (8), Act 8 (24) |
| Could the return come from the calendar or the overnight session rather than the signal? | Act 4 (10, 11) |
| Are the trades independent? Pooled ETFs fall together, so 1,000 trades may be a few dozen market events. | Line 3 and Acts 7–8: t clustered by week, per-day counting, block bootstrap |
| Can you actually get the fill? The close is known only at the close. | Act 3 (6) |
| Does the reason make a prediction that came true, or is it a story told after the fact? | Act 6 |
| Did it work before anyone wrote it down, and does it work where nobody looked? | Line 2 (1950–1992), Act 7 |
| How much of the profit is a handful of days (2008, 2009, 2020)? | Act 4 (12) |
| Is the data honest: dividends, splits, fake opens, false signals? | Act 2 |
| Has it decayed since publication, as published anomalies usually do (McLean & Pontiff 2016, to check)? | Act 5 (16) |
| Does it add anything to what we already hold, after costs? | Act 8 |
