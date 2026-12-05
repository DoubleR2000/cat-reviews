# Reproducing "A Century of Profitable Industry Trends" in RealTest and Python: what matched, five traps, and what happened after publication

Zarattini & Antonacci's paper ([SSRN 4857230](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4857230), first posted 2024-06-17; I used the 2025-10-02 version) trades the 48 Fama-French industry portfolios with a trend rule. Over 1926–2024 it reports 18.2% a year at 12.6% volatility, a Sharpe of 1.39, a 33% max drawdown and a beta of 0.5. The market made 9.7%.

I wanted to know three things:
1. Do the rules, as written, give those numbers on the same data?
2. Does RealTest, implementing the rules independently, agree with my own Python?
3. What has the strategy done since the paper came out?

Short answers:
1. **Yes**, within tolerance, except the drawdown.
2. **Yes**, to 0.02 percentage points a year once one sizing convention is matched. Getting there uncovered five silent RealTest traps, listed below with questions for Marsten.
3. **Badly.** 2.0% a year since the paper's data ended, against 17.7% for the market. It's not unprecedented, though, and it continues a weakness that started around 2010.

Everything needed to reproduce this exactly is in the attached zip (see "How to replicate").

---

## 1. Data

- **Kenneth French Data Library**, two daily files:
  - `48_Industry_Portfolios_daily_CSV.zip` (value-weighted returns);
  - `F-F_Research_Data_Factors_daily_CSV.zip` (market and T-bill).
- My copies: dated 2026-10-27, built from CRSP 202609, running from 1926-07-01 to 2026-09-30 (26,338 days). The sha256 checksums are in the README.
- French gives returns, not prices. Each industry becomes a total-return index starting at 1,000 with open = high = low = close, so a stop behaves exactly like the paper's "close below the stop". A day with no firms in an industry gets no bar.
- **Vintage matters.** French's files are revised. On my vintage the market makes 10.08% a year over the paper's period, against the paper's 9.7%, and no rule of mine touches that series. A later download will differ slightly from my numbers.

## 2. The rules (paper eq. 3–12)

- **Entry:** long when the close ≥ yesterday's upper band. Upper band = min(20-day highest close, EMA20 + 1.4 × 2 × mean |daily change| over 20 days). The 1.4 × mean |change| stands in for ATR, as the paper does, because there is no high or low.
- **Exit:** a trailing stop. Lower band = max(40-day lowest close, EMA40 − 1.4 × 2 × mean |change| over 40). The stop is the highest lower band since entry: it ratchets up and never down. Exit on a close below yesterday's stop.
- **Size:** each held industry gets (1.5% / 48) ÷ its 14-day volatility (sample standard deviation). The total is capped at 200%. Rebalanced daily at the close.
- **Cash:** earns the T-bill; borrowing above 100% pays the T-bill. No costs, as in the paper.

## 3. Reproduction in Python (paper's period, 1926-07 → 2024-03)

Tolerances were fixed before the run.

| | Ours | Paper | |
|---|---|---|---|
| IRR | 18.5% | 18.2% | pass |
| Volatility | 12.3% | 12.6% | pass |
| Sharpe | 1.38 | 1.39 | pass |
| Max drawdown | 29.8% | 33% | **miss** (ours is better) |
| Beta | 0.46 | 0.5 | pass |

Also close: alpha 10.5% (paper 10.9%); monthly and yearly hit rates 56% and 82% (paper 56% and 82%). The worst day (1955-09-26) and the best day (1940-11-07) fall on the **same dates** as in the paper. 70% of entries come from the Donchian side and 87% of exits from the Keltner side; the authors' later article says about 69% and 85%.

The drawdown is fragile. Choices the paper doesn't state move it between 23.7% and 33.1%:
- EMA alpha 1/n instead of 2/(n+1);
- population instead of sample volatility;
- N = industries with data that day instead of 48.

Return and Sharpe barely move under the same choices.

One thing I can't explain: my 200% cap binds on 13.2% of days, while the authors' later article mentions about 0.5%. That article describes a different setup (2% target, 20% per-industry cap), so the two may not be comparable.

![Growth of $1](img/1_growth.png)

## 4. The same rules in RealTest

The script is attached (`rt/century.rts`). Its structure:

- **`Data:`** computes `upper`, `lower` and `vol14` per industry.
- **`Benchmark: signals`** holds the trade state: entry `C >= upper[1]` at `ThisClose`, and `ExitStop: Highest(lower, BarsHeld)`.
- **`Strategy: timing`** uses `DynamicSizing: True` with `QtyType: Percent`. The quantity is `100 * (TargetVol / 48) / vol14` while `signals` holds the industry, and 0 otherwise.
- **Interest:** `RiskFreeRateSym: TBILL`, with a tiny non-zero `CashIntPct` and `MarginIntPct` (see trap 5).

**No cap in RealTest.** I couldn't apply a same-bar cap across 48 symbols (question 1 below). So the comparison is like for like: **both engines run without the cap.**

### The reconciliation, layer by layer

| Layer | Result |
|---|---|
| 14-day volatility | equal to 1.4e-4 on 1,176,670 industry-days |
| Bands | equal everywhere except 1,699 of ~1.18 million industry-days: the first 100 bars of a series (EMA seeding) and days after a missing day (my Python restarts the EMA after a gap; RealTest carries on) |
| Entries | 14,798 of Python's 14,807 on the same industry and day |
| Stop exits | 14,746 of Python's 14,750 on the same industry and day |

| No cap, 1926-07 → 2024-03 | Python | Python sized like RealTest | RealTest |
|---|---|---|---|
| IRR | 19.05% | 18.74% | 18.72% |
| Volatility | 12.69% | 12.69% | 12.70% |
| Sharpe | 1.380 | 1.360 | 1.359 |
| Max drawdown | 29.8% | 29.9% | 30.2% |
| Beta | 0.463 | 0.463 | 0.464 |

The one real difference is a convention. **RealTest sizes a `Percent` quantity at `ThisClose` on the previous close's equity.** Python sizes on today's, which is how the paper reads. I measured this: the gap in exposure tracks the day's return with a slope of 0.98 and a correlation of 0.96. Making Python size the same way removes 0.31 of the 0.33 pp gap; the handful of differing trades account for the rest.

![Python / RealTest equity](img/2_ratio.png)

![Drawdowns](img/3_drawdown.png)

RealTest's own chart of one trade since the paper: Computers, May → November 2025, +26%. The blue line is the entry band, the grey dashed line the stop band, and the red line the ratcheted stop, all drawn by RealTest from `rt/century_charts.rts`. The bars are dashes because open = high = low = close.

![RealTest trade chart](img/rt/Comps_20250502_791591.PNG)

## 5. Five RealTest traps (each one changed the result without an error)

My first RealTest run made 16.8% a year with a 40% drawdown. Each of these was found by matching trades one by one against Python:

1. **`StartDate: Earliest` started a 1926 CSV file in 1990**, in both `Import:` and `Settings:`. Writing `1926-07-01` fixed it.
2. **`Extern(@signals, Shares > 0)` sees a benchmark's `ThisClose` entry only on the next bar**, while exits are seen on the same bar. Every position started a day late. Fix: the sizing strategy also tests the entry condition itself (`entryToday or Extern(...)`).
3. **`ExitStop: Highest(lower, BarsHeld + 1)` is off by one.** For a next-bar stop, `BarsHeld` already counts the bar the exit would fill on, so `+1` reaches the bar *before* entry. When an industry entered on the first day its lower band existed, that earlier bar was n/a, and `Highest()` stayed n/a for the life of the trade. Machinery entered in August 1926 and never left until 2024, blocking about 2,500 later re-entries. `Highest(lower, BarsHeld)` is exactly the paper's stop.
4. **The default `DateDisplay` (`M/d/yy`) makes a century of output ambiguous.** `yyyy-MM-dd` works: the month must be a capital `M`; a lower-case `mm` prints literally.
5. **Interest.**
   - `RiskFreeRateSym` alone pays nothing; `CashIntPct` must be non-zero.
   - RealTest then credits day t with the **previous bar's** annual rate × calendar days / 365.25.
   - A **0% rate is skipped**: in 1943 it kept charging the last non-zero rate.
   - French's rate is per trading day (six trading days a week before 1952). So the export writes each row as the next day's rate per calendar day, with 0 floored to 1e-6. After that, interest matches French's to the digit.

One more: `SaveStatsAs` prints values above ~1e15 with 6 significant digits, so I output `S.Equity / S.StartEquity` with `{#10}`.

## 6. After publication

The paper's data ends 2024-03-28. My file runs to 2026-09-30. Both engines agree on this period too.

| | From 2024-04-01: IRR | Sharpe | MDD | Total | From 2024-06-17 (posted): IRR | Total |
|---|---|---|---|---|---|---|
| Python, 200% cap | 2.0% | 0.24 | 11.8% | +5.0% | 5.5% | +12.9% |
| RealTest, no cap | 2.0% | 0.24 | 11.9% | +5.1% | 5.5% | +13.0% |
| Market | 17.7% | 1.09 | 19.6% | +50.2% | 18.0% | +46.1% |

By calendar year: 2024 (whole year, January–March still inside the paper's sample) strategy +6.8% vs market +24.9%; 2025 +6.4% vs +18.6%; 2026 to September +3.3% vs +11.6%. The cap made no difference after 2024: mean gross exposure was 0.86, against 1.14 before.

![After the paper](img/4_after.png)

**Is this unusual?** Over the 628 trading days since the paper's data ended:
- **On absolute return:** 12% of all earlier 628-day windows were worse.
- **Against the market:** only 0.7% of earlier windows trailed by more. Those windows ended in 1934–35, 1940, 2000 and 2021–22.

![Every 2.5-year window, strategy minus market](img/5_windows.png)

**The weakness didn't start in 2024.** By decade (200% cap):

| | Strategy IRR | Market IRR | Strategy Sharpe | Market Sharpe |
|---|---|---|---|---|
| 1950s | 28.8% | 18.2% | 2.23 | 1.66 |
| 1960s | 25.9% | 8.3% | 2.33 | 0.86 |
| 1970s | 20.2% | 6.1% | 1.47 | 0.51 |
| 1980s | 28.6% | 16.8% | 1.73 | 1.09 |
| 1990s | 18.1% | 17.9% | 1.42 | 1.30 |
| 2000s | 8.8% | −0.4% | 0.74 | 0.09 |
| 2010s | 9.7% | 13.6% | 0.73 | 0.92 |
| 2020s (to 2026-09) | 6.9% | 15.1% | 0.61 | 0.79 |

**My reading:**
- The strategy still does its job in a bear market (2000s, and the 1930s).
- In the strong, narrow bull markets since 2010 it has trailed the market on both return and Sharpe. The post-publication result fits that 15-year pattern rather than being a sudden break.
- The headline 18% a year comes mostly from 1926–1990.
- 2½ years is too short to call decay. But anyone sizing this today should expect the last 15 years, not the century average.

## 7. Questions for Marsten

1. **A same-bar cap across symbols with `DynamicSizing`.** The paper scales every position down when Σ raw weights > 200%. `#Sum` works only in `Data:`/`TestData:`, and "held by the signal strategy" is position state, so a cap would lag a bar. Is there a supported way to apply a cross-sectional cap on the same bar?
2. **`Extern(@bench, Shares > 0)` and same-close entries.** A benchmark's `ThisClose` entry is visible to a strategy only on the next bar, while its exits are visible on the same bar. Is that by design? Is there a cleaner pattern than repeating the entry condition?
3. **Sizing equity.** `QtyType: Percent` at `ThisClose` sizes on the previous close's equity. Could there be an option to size on the current close's equity, as most daily-rebalanced papers do?
4. **Interest.**
   - Is the convention "previous bar's rate × calendar days / 365.25" correct and intended?
   - A 0 in the `RiskFreeRateSym` series is skipped and the last non-zero rate is charged (1943 data, where T-bills paid ~0%). Bug?
   - Could `RiskFreeRateSym` pay interest without a non-zero `CashIntPct`?
5. **`StartDate: Earliest`** with CSV data starting 1926 started the test in 1990. Is there a default floor?
6. **Small ones:**
   - `SaveStatsAs` uses 6 significant digits above ~1e15.
   - The docs describe `DateDisplay` as "y/m/d letters", but month needs `M`.
   - `Highest()` over a window containing n/a returns n/a. A warning when an `ExitStop` is n/a for a whole trade would have saved me a day.

## 8. How to replicate (attached `century_replication.zip`)

1. Unzip anywhere. Download the two French zips from the Data Library and put them in `data/french/2026-10-27/`. The README gives URLs and checksums; a later vintage will differ slightly.
2. Python 3.11 with numpy, matplotlib and pytest. Run `python -m pytest tests -q`: 22 tests on synthetic data only.
3. Run `python replications/century_industry_trends/run.py`. It prints Table 1, ours vs the paper.
4. Run `python replications/century_industry_trends/rt_export.py --live`. It writes the 48 industry CSVs + `TBILL.csv` for RealTest.
5. Run `RealTest.exe -import -test replications/century_industry_trends/rt/century.rts`, then `-test rt/century_latest.rts`. The paths are `?scriptpath?`-relative, so nothing needs editing.
6. Run `python replications/century_industry_trends/compare.py`. It prints indicators, trades and statistics, Python vs RealTest.
7. Run `python replications/century_industry_trends/forum_charts.py --live`. It prints every number in this post and draws the charts.

Comments and corrections welcome, especially from anyone who has run the authors' own code.
