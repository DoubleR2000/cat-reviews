# I-073 Double 7's: result

Run 2026-12-15 on the dated copy `data/rt/d7_2026-12-15` (SHA256SUMS.txt beside it), after the verdict lines were
committed and timestamped (`PLAN.md`, `PLAN.md.ots`, commit 8742a26). Numbers: `numbers.json` (Acts 1–3, `run.py`)
and `battery.json` (the rest, `battery.py`). Both runs print the same thing twice.

**Read this first.** The verdicts below stand. Some readings were corrected later, in place and marked *(corrected)*; the reasons are in the
last sections. On 2026-12-24 two faults in the code were fixed and everything was run again. The verdict table and the table of Act 7 show the new figures;
the other notes keep the figures of the run they describe, and the last section says how far they moved. The result files and the page are all from the new run.

## Verdicts (judged on PLAN.md's lines only)

| Line | Trades | Mean a trade, net | Baseline | Edge | t (bar) | Verdict |
|---|---|---|---|---|---|---|
| 1. SPY 2008-01 → 2026-12-01, next open, 0.05% a side | 186 | +0.50% | +0.28% over 6 bars | **+0.22%** | 1.47 (2.85) | **Marginal** |
| 2. S&P 500 index 1950–1992, close, 0.05% a side | 347 | −0.12% | +0.30% over 7 bars | **−0.43%** | −3.25 (2.87) | **Avoid** |
| 3. 8 Europe/UK ETFs pooled, 2008 →, next open, 0.10% | 1,272 | +0.12% | own market's | **−0.08%** | −0.46 clustered (2.88) | **Avoid** |

Line 1 clears our size line (+0.20%) but is about a third of the book's own edge (+0.62% over uptrend days in
1993–2007), and far from the certainty bar. With 186 trades this test detects edges of about 0.50% or more
(`tools/bar.py 23`): Marginal here means "small, if there at all". A block bootstrap of the trades puts the edge
between −0.02% and +0.47%; it treats the baseline as known, so it reads tighter than the judged t. Close fills,
beside it: +0.26%, t 1.76. Line 3: 2 of 8 markets above zero (3 after the fixes of 2026-12-24, one of them by 0.001%), none with t above 0.3.

**Risk first:** in a trade it is the market (beta 0.93), with a short-put payoff (skew −1.37), and it earns less per
unit of risk than holding SPY: Sharpe 0.48 against 0.55 over 3-month bills (0.53 against 0.63 with nothing taken off and idle money in cash), also against SPY held with the same 30% of the money.

## Act 1–2: the claim and the instrument

- **The book reproduces** on its own basis (prices as traded, close fills, no costs, to 2007): SPY 156 / 80.8% /
  +0.85% / 124.25 points (book 153 / 80.4% / +0.85% / 122.36, with the 200-day SMA read on the S&P index); QQQ
  67 / 77.6% / +0.92% (68 / 79.4% / +0.93%); FXI 25 / 76.0% / +1.40% (26 / 76.9% / +1.41%); EWZ 63 / 81.0% / +1.77%
  (63 / 81.0% / +1.82%). Ch. 2's 10-day rule: 1,048.28 points, 73.5% right, 28.8% of days held (book 1,048.70,
  73.5%, 28.81%).
- **No future data:** cutting the history at 2012, 2018 and mid-2023 leaves every earlier trade unchanged.
- **Prices:** the signal on total-return vs price-only closes gives 186 vs 189 SPY trades, 174 entries shared.
- **Two engines:** Python and RealTest list the same 15,301 trades on SPY and the 70 other US funds (same entry and
  exit dates, prices equal to RealTest's printed decimals). One pair differs: SHY, October 2020, two closes 0.00004 apart
  (73.90246, then 73.90250). RealTest bought as if the second were a 7-day low, Python didn't; we don't know why. Trades still open at the end are left out on both
  sides.

## Act 3: fills
SPY 2008 on, after 0.05% a side: close fills +0.54% a trade, next open +0.50%, worst fills (in at the signal
bar's high, out at the exit bar's low) −1.33%. Edge before costs +0.32%: the break-even cost is 0.16% a side on the judged yardstick. The page gives 0.12%, against stretches of equal length.

## Act 4: is it really this signal?
- **Random entries, same exit:** random uptrend days with the 7-day-high exit make +0.26% a trade; the signal
  makes +0.50%. 1.1% of 10,000 random sets do as well. On SPY the entry adds something.
- **It is mostly I-041** (I-041's judged rule, RSI(4) 30/25 → 55, read here as one unit with next-open fills). 72% of Double 7 entries come within 5 bars of an I-041 entry (so do 43% of all uptrend days); daily P&L correlation
  0.80. Regressed on I-041 and SPY, Double 7 has an alpha of −0.93% a year (t −0.73). Half and half: Sharpe 0.63,
  I-041 alone 0.68, Double 7 alone 0.53; idle money in cash, nothing taken off. The page gives these over 3-month bills (`idle_days.py`, `beside_rsi4`): 0.58, 0.64, 0.48, alpha −1.0% (t −0.77).
- **The trend filter barely earns its keep:** below the 200-day SMA, edge +0.23% (70 trades, t 0.40); no filter
  +0.13% (t 0.65); 12-month return above zero +0.11%. On the S&P from 1950 every variant is ≤ 0.
- **Calendar:** 44% of entries and 36% of the profit fall on turn-of-month days, which are 38% of uptrend days:
  not a calendar effect.
- **Overnight:** a trade makes +0.55% overnight and +0.03% in the session (log, before costs); an ordinary 6-bar
  window makes +0.23% and +0.03%. The edge is earned overnight.
- **A few trades:** the best 3/5/10 trades are 16% / 24% / 42% of the summed log return; without the best 5 the edge
  is +0.11%, t 0.77.
- **Risk:** skew −1.37; average win +1.46%, average loss −2.02% (73% winners); worst trades 2011-07 −8.6%,
  2010-04 −6.5%, 2020-02 −5.7%. In-trade beta 0.93, in the market 30% of the time (corrected 24 December 2026; it said 33%, which counted the day bought and the morning sold as two whole days). CAGR 4.8%, vol 9.9%, Sharpe 0.53,
  max DD −16%. Holding SPY scaled to the same time in the market: CAGR 3.5%, vol 5.9%, Sharpe 0.63, max DD −18%.
  The payoff is a short-put shape: many small wins, fewer larger losses. Option prices were not used.

## Act 5: robust, or one lucky setting?
- **N = 2 to 40:** a positive edge in 38 of 39 N with any of the 100–250-day filters, 36 of 39 without one; the
  entry-N × exit-N grid (2–20 each) is positive in 352 of 361 cells. N = 5–10 average +0.25 to +0.28%. A family
  that works weakly everywhere, not a spike.
- **Was 7 picked with hindsight?** *(corrected)* Per trade, longer N hold longer and earn more, so the raw ranking only measures holding
  time. Per bar held, against stretches of equal length and on the judged terms in both periods, N = 7 ranks 10th of 39 in the book's years and 36th after;
  rank correlation +0.44. 37 of the 39 settings are above zero after 2008. The family lasted, 7 in particular did not.
- **Exits** (same entry rule; a later exit leaves room for fewer entries; SPY / US 47 pooled / Europe 8 pooled):
  - The book's 7-day high: +0.22 / +0.11 / −0.08%.
  - Trailing after the high: a 20-day SMA +0.59 / +0.18 / −0.07; the first down close +0.35 / +0.07 / −0.06.
    The 10-day SMA is +0.28 / +0.10 / +0.02, a smaller edge per day held: it doubles time in the market (58%).
  - 20-day high +0.41 / +0.14 / +0.12; RSI(2) > 70 +0.23 / +0.08 / −0.07.
  - Per trade, these look better, but they also hold longer (16 bars for the 20-day SMA against 6). Per bar held,
    SPY / US 47 / Europe 8, in basis points: book +2.9 / +1.4 / −0.9; 20-day SMA trail +2.9 / +1.0 / −0.4; 10-day
    SMA +1.7 / +0.6 / +0.1; first down close +3.6 / +0.7 / −0.6; 20-day high +3.0 / +0.7 / +0.6; RSI(2) > 70
    +5.1 / +1.5 / −1.4. **The moving-average exits add more time in the market, not more edge.** *(corrected)* The 20-day SMA trail and the
    20-day high are ahead of the book in all three per trade, but neither is in all three per bar held.
  - The pre-set test *(corrected)*: the best exit picked on 1993–2007 by edge a trade (10-day high) ranks 6th of the 10 after 2008, the book's own included. By day held, a measure chosen later, the pick is RSI(2) > 70, and it ranks first after 2008.
    **No exit is accepted.** The 20-day high goes to the register as a new idea, not as a repair. Not run: the
    exits across N = 5–10.
  - Protective exits remove the edge on SPY (close below the 200-day: +0.03%; 2 × ATR stop: +0.02%): the book's
    "stops hurt" holds there. *(corrected)* On the US 47, against stretches of equal length, they cut it from +0.06% to +0.04% and to 0.00%.
  - Time exits, tested apart: a fixed hold of 1–20 days never beats the book's exit (fixed 7 days −0.02%); adding
    a 5- or 10-day time stop cuts the edge to +0.06 / +0.09%. The price exit, not the holding time, does the work.
- **Decay:** S&P 500 by decade (close fills): 1930s +1.11, 1940s −0.48, 1950s −0.32, 1960s −0.98, 1970s −0.57,
  1980s −0.15, 1990s +0.50 (t 3.04), 2000s +0.31, 2010s +0.27, 2020s +0.22%. The index's day-to-day
  autocorrelation was positive from the 1950s to the 1980s (+0.05 to +0.25) and turned negative after 2000: falls
  used to continue, now they revert. SPY 1993–2008 +0.49% (t 2.94); 2009 on +0.22% (t 1.44): halved after publication.

## Act 6: does the why hold?
Consistent in part. For the reason:
- **Stress:** by VIX tercile at entry, SPY 1993 on: +0.11 / +0.12 / **+0.72% (t 3.2)**. From 2008: +0.21 / +0.10 /
  +0.56 (32 trades, t 1.0). Across the 47 US ETFs, the edge rises with the fund's own volatility: 63-day quintiles
  −0.07 / +0.15 / +0.15 / +0.33 / +0.63% (Q5 t 2.4); 42-day Q4 +0.48 (t 2.5). *(corrected)* The stress
  prediction leans the right way, on 32 trades since 2008; the volume one fails and the trending-assets one proves little, so the reason is half alive.
- **Volume:** no pattern. US 47 by volume ÷ its 20-day average: +0.08 / +0.08 / +0.04 / +0.11 / +0.18%, no
  quintile above t 1.4; SPY alone too few trades per quintile; Europe (one venue's volume) negative or about zero.
- **Trending assets:** bonds, gold and property +0.03% (3 of 7 funds above zero), as the reason predicts.

Against it, or not explained by it:
- The top-VIX cell after 2008 is 32 trades, t 1.0, and dozens of bucket cuts were run: some will look good by luck.
- *(corrected)* Europe/UK equity ETFs show nothing clear (Line 3), though they share the stress and the forced exits. The test is too weak to say they don't revert.
- 1950–1992 *(corrected)*: the loss on Line 2 is one day after each signal and exit, and is gone with fills one close later (last section). The S&P's day-to-day autocorrelation by decade: 1950s +0.09,
  1960s +0.15, 1970s +0.25, 1980s +0.05, 1990s +0.01, 2000s −0.08, 2010s −0.05, 2020s −0.16 (`battery.py`). This
  reading is after the fact. A rival explanation: in that era an index of many thinly traded stocks printed stale
  component prices, which makes it trend on paper and its closes untradeable; a traded fund did not exist to test.

## Act 7: does it travel? (2008 on, next open, 0.05% a side; t clustered by entry week)
| Group | Trades | Edge | t (week) | t (one value a day) | Funds > 0 |
|---|---|---|---|---|---|
| US broad (SPY MDY DIA QQQ IWM) | 944 | +0.15% | 0.96 | 1.16 | 5 of 5 |
| SPDR sectors (11) | 1,795 | +0.13 | 1.13 | 0.60 | 8 of 11 |
| Industries (22) | 3,383 | +0.22 | 1.57 | 1.43 | 14 of 22 |
| Countries and regions (26) | 4,169 | +0.11 | 0.73 | −0.45 | 16 of 26 |
| Bonds, gold, property (7) | 1,197 | +0.03 | 0.49 | 0.72 | 4 of 7 |
| Europe and UK local (8) | 1,272 | −0.08 | −0.44 | −1.06 | 3 of 8 |
| All US (71) | 11,488 | +0.14 | 1.25 | 0.21 | 47 of 71 |

Counted once a day, the 11,488 US trades are 2,518 days, and the t falls to 0.21: the many trades are mostly the
same market dips.

Each fund's figure is in `battery.json` (`travel.funds`). *(corrected)* Results in pounds were done later: see Seven later questions.

## Act 8: would I trade it?
- Positions open at once across the 71 US funds: median 20, 90th percentile 48, maximum 66. The pooled trades are
  one bet on the market's dips, many times over.
- SPY: 9.8 trades a year, in the market about 30% of the time, median daily dollar volume $21bn: capacity is not the
  limit.
- With I-041: no gain (above, Act 4).

## Not tested, or tested only in part
- The payoff against real option prices. *(corrected)* The weeks of Federal Reserve decisions and results in other
  currencies were tested later: see Seven later questions.
- Volatility and VIX buckets for SPY alone hold 4–32 trades in the top bucket: read the pooled US figure.
- The S&P index before 1962 has no real opens; Line 2 and the decades use close fills.

## What a sceptical quant would ask, answered
| The question | The answer here |
|---|---|
| Anything left after 2008? | On SPY +0.22%, not significant: about a third of the book's edge at close fills without costs (+0.62), under half of it on the judged terms (+0.48); Europe can't be told either way. |
| Was 7 picked from many tries? | Per bar held it was 10th of 39 in the book's years and 36th after (rank correlation +0.44). |
| A short put in disguise? | Yes in shape: 73% winners, losses larger than wins, skew −1.37. |
| Just market exposure after a fall? | Largely: in-trade beta 0.93, Sharpe below SPY held at the same time in the market. |
| Separate from I-041? | No: 72% of entries within 5 trading days of one (43% of all uptrend days are), P&L correlation 0.80, no alpha left over I-041. |
| Calendar or overnight? | Not the calendar; the edge comes overnight. |
| Are the trades independent? | No: counted once a day, the US pool's t falls from 1.26 to 0.22. |
| Can you get the fill? | Next open costs little (+0.50% against +0.54% at the close); worst fills turn it to −1.33%; break-even 0.16% a side, or 0.12% against stretches of equal length. |
| Does the why predict something true? | In part: more edge at high VIX and high volatility; nothing clear in Europe, where the test is weak. |
| Before anyone wrote it down? | 1950–1992: Avoid (−0.43%, t −3.25), but +0.01% (t 0.04) with fills one close later: no edge, not a reversed one. |
| Where nobody looked? | US sectors and industries: small positives, none significant; Europe/UK: Avoid. |
| A handful of days? | Without the best 5 trades: +0.11%, t 0.77. |
| Is the data honest? | Reproduces the book, no future data, two engines agree on 15,301 trades. |
| Decayed since publication? | SPY 1993–2008 +0.49% (t 2.94) → 2009 on +0.22% (t 1.44). |
| Adds to what we hold? | No: I-041 alone has the better Sharpe (0.64 against 0.58 for half each, over 3-month bills). |

## Added 2026-12-19, while writing the page (reported; no verdict changes)

- **The judged yardstick flatters the rule.** The baseline uses the trades' median hold (6 bars on SPY); the average trade
  lasts 7.6, because winners are closed in 5.4 bars on average and losers in 13.4. Against uptrend stretches of each
  trade's own length (`page_numbers.py`, `same_length`): Line 1 +0.15% (t 0.92), Line 2 −0.49% (t −3.50), Line 3 −0.12%
  (t −1.26, not clustered). Same verdict words on all three. I-041's judged SPY edge goes from +0.69% to +0.63% (t 3.05): still
  over its line.
- **This replaces two earlier findings.** N = 2 to 40 per bar held: 37 of 39 settings above zero after 2008, and N ≥ 31 has t above 3 on 30–35 trades each
  (seen after the fact: a new idea at most). Exits: the 20-day high is no longer ahead of the book's exit per bar held
  (+0.009% against +0.020%); RSI(2) > 70 is the best per bar of the ten both in the book's years and after (+0.045%, t 1.74),
  below zero in Europe.
- **A correction to the exits under the judged yardstick:** the 20-day SMA trail was also ahead of the book in all three
  columns per trade (−0.075% against −0.079% in Europe), not only the 20-day high.
- **Overlap with I-041 by chance:** 72% of entries fall within 5 bars of an I-041 entry, and so do 43% of all uptrend days.
- **The trigger prices are known the evening before:** a close at or under the lowest of the last six closes is the 7-day low, and
  a close above the 200-day average is a close above the mean of the previous 199. Of 556 low days since 2008 that began above
  the average, 26 closed below it.
- **After the independent check (2026-12-19):** both periods on the judged terms (next open, 0.05%), N = 7 ranks 10th then 36th of
  39, rank correlation +0.44 (two earlier figures, +0.06 and +0.17, used another yardstick or mixed close fills with open ones). Trimming the best 5 trades and the same share of
  the baseline gives +0.24% (t 1.61). Exactly equal closes could lose their tie to rounding once dividends were added: 15,231 trades in
  full precision against 15,301 in single (fixed on 2026-12-24, last section).

## Added 2026-12-19, after a second review (reported; no verdict changes)

- **Line 2 one close later** (`page_numbers.py`, `closes_later`: trades and yardstick both moved): +0.01% (t 0.04) at one close, −0.05%
  (t −0.38) at two, against −0.43% (t −3.25) as judged. The day after a signal averaged −0.18%, the day after an exit +0.24%, any uptrend day
  +0.05%. 1950 to today: −0.01% becomes +0.21% (t 2.46), or +0.13% (t 1.44) against stretches of equal length. 2008 on: +0.27% becomes +0.24% (t 1.49). The 1960s stay below zero (−0.67%, t −2.87).
- **Line 3 was too weak for a firm no.** From its own spread it sees 0.66% or more, 8 times in 10; line 1 sees 0.56%. PLAN.md gave no figure for line 3.
- **Same-volatility days:** the VIX and volatility groups (Act 6) were already measured against uptrend days of the same group; the page now says so.

## Added 2026-12-23 (reported; no verdict changes)

- **Power against the book's own edge.** On the judged terms the book's years show +0.48% a trade. Line 1 sees an edge that size 64 times in 100, and
  would need about 250 trades for 8 in 10 (`page_numbers.py`, `power_for_the_book`). Marginal doesn't rule the old edge out.
- **Overlap in the yardstick:** the 3,738 six-day stretches share days; counting that takes line 1's t from 1.46 to 1.33 (`yardstick_overlap`).
- **SPY's own 200-day average** gives 140 of the book's trades (80.0%, +0.85%) against 156 with the average read on the index; 13 of the 156 begin in SPY's
  first 200 days.
- **Idle money in 3-month bills,** Sharpe over bills: to 2007 the rule +10.5% a year (0.67), SPY +10.3% (0.43); 2008 on +5.9% (0.48), SPY +10.9% (0.55).
- **The two halves, each against its own years' stretches** (`classes.py`, `same_half`): SPY +0.33% and +0.17%, share funds +0.34% and +0.17%, commodities −0.08% and
  +0.17%, before costs. 2017 on after costs: +0.07% for SPY and for share funds.
- **Neighbours, each signal day counted once:** 51 in 100 of the other share funds are lower than a week before, against 40 on an ordinary uptrend day.
- **RealTest alone reproduces line 1** (`rt/double_sevens.rts`): 186 trades, +0.50%, 3,738 ordinary stretches at +0.28%, edge +0.22%. Both engines share 15,301 trades on the 71
  funds and 27,550 on the 170 (27,519 after the fixes of 2026-12-24).

## Added 2026-12-24 (reported; no verdict changes)

- **Picking from the book's years.** Exits, by edge a trade on the judged yardstick (the test in PLAN.md): the 10-day high, 6th of 10 afterwards. By day held against equal lengths: RSI(2) > 70,
  first afterwards on SPY (+0.20% a trade, t 1.74), level with the book's exit on the 47 US funds (+0.05% against +0.06%), below zero in Europe.
- **Lengths, by day held:** the pick is N = 38, on 22 trades to 2007; since 2008 +2.27% a trade on 30 trades, t 3.29. Among lengths with 30 trades or more to 2007 the pick is N = 8, 37th of 39
  afterwards. A slow version is a new idea to test on other markets, not a repair.
- **The 47 US funds** are 5 broad, 9 sector, 26 country and 7 bond, gold and property funds. The 71 add 22 industry funds, XLRE and XLC.
- **RealTest script, more than one fund:** SPY, QQQ and XLK together, 2008 on: +0.54% a trade in the Results window and +0.54% from its own trade list; ordinary stretch +0.35% on 11,336
  in both programs.
- **RealTest script, `Adj Close`:** SPY's prices moved away from their adjusted values, with the adjusted close beside them: 186 trades, +0.50%, +0.28%, +0.22%. Without that column: 190 trades and other averages.

## Two faults fixed and everything run again, 2026-12-24 (no verdict changes)

- **Equal closes.** The rule buys at or *below* the 7-day low and sells at or *above* the 7-day high. Adding dividends moved two equal closes apart in the 16th digit,
  so which way such a tie fell was chance. `engine.py` now treats closes within one part in a billion as equal. On the 71 US funds the list goes from 15,231 to 15,302 trades,
  the same as RealTest's but for the one pair in SHY.
- **Dividends on a day without a bar** were dropped, and the price fall stayed in. Nine of them fall inside the histories used. Eight now go to the next bar (`data.on_bars`): DX2G 2016-04-04, DBXI 2019-04-11, SMH 2012-10-29,
  EWL 1997-08-25, EWP and EWU 1996-08-26, DIA 2006-07-16 and KWEB 2015-06-27.
  Two of the eight look wrong in the source: our other DIA file has that dividend on 21 July 2006, and the KWEB one, dated on a Saturday, has the same amount as a year before.
  With the DIA one moved to 21 July, or the KWEB one left out, neither fund's trade dates change. DIA 2012-01-01 is a second copy of the dividend of 2012-01-20 and stays out.
- **How far things moved:**

| Line | Trades | Edge | t |
|---|---|---|---|
| 1. SPY | 186, the same | +0.22%, the same | 1.46 to 1.47 |
| 2. S&P 500 index (no dividends in it) | the same | the same | the same |
| 3. Europe and UK | 1,265 to 1,272 | −0.08%, the same | −0.44 to −0.46 |

- One SPY trade since 2008 starts a day earlier (2011-07-12). On the page, no edge or average per trade moved by more than 0.02%.
- **The 99 trades on which the engines differ on the 170 funds** were put down to near-ties and no-volume days; most have another cause. Adding one rule at a time to Python: buying back at
  the open of the sale, when a close is both the 7-day low and the 7-day high, removes 63 (PVI, whose price can stay unchanged for a week); leaving out days without volume removes 31; both together leave 3.
- **The class lists hold no fund that was shut:** all 171 still trade. PVI, close to cash, was on the bond lists of 2009 to 2011; the filter goes by name and missed it.

## Seven later questions (28 December 2026, `asked.py`, reported and not judged)

Equal-length yardstick, after costs, t by month. All were asked after the judged run, so none of them can change a verdict.

- Length of the average: SPY's edge above it is +0.11% to +0.21% from 100 to 300 days; +0.03% with none. The best length since 2008 (20 days) was the worst in the book's years.
- Above and below 200 days: SPY +0.50% and +0.58% a trade, worst trade −8.6% and −22.6%; 70 trades below.
- The mirror loses in all five baskets, on both sides of the average.
- Weeks of Federal Reserve decisions: no difference (t −0.23 on SPY, −0.37 on the share funds). Trades that were open over a decision look terrible, but they last 11.8 days against 6.4, and long trades are the losing ones. Day by day, a decision day made +0.11% and any other +0.08% (t 0.13).
- Currencies: the edge is between +0.08% and +0.29%, no t above 2.
- Before 1993: 24 shares that traded every day lose as the index does, and one day's wait removes most of it. So the loss was mostly in the market, not in old index prices.
- Deciding 5 minutes before the close: +0.59% a trade against +0.54% at the exact close, 171 of 186 entries on the same day.

## The empty days (28 December 2026, `idle_days.py`, reported and not judged)

23 things to hold while the rule is out of SPY, 2008 to 2026-12-01, after costs, Sharpe over bills. SPY held all the time: +10.9% a year, 0.55.

- None made more than SPY. Best: SPY above its 200-day average, +10.3%, 0.72, worst fall 19%; the gap to SPY's Sharpe could be luck (−0.14 to +0.50).
- The average alone, without Double 7's: +8.5%, 0.63. The rule adds +1.8% a year, t 2.0, all from 18 trades that dipped under the average; the best five made 27 of the 33 points.
- RSI(4) held SPY on 796 days, only 4 of them while Double 7's was out.
- Had every day paid like the rule's own days: about 17% a year. A sum, not a backtest.
