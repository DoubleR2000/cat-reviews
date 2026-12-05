# Reproduction: "A Century of Profitable Industry Trends" (Zarattini & Antonacci)

**Verdict: PARTLY REPRODUCED — the edge is real on the same data; one statistic and one structural figure don't match.**
Run 2026-12-05. Paper: SSRN 4857230, version 2025-10-02 (KOS `archive/concretum-group/_papers/`).
Data: Kenneth French daily files built from CRSP 202609 (`data/french/2026-10-27/`, sha256 in `provenance.json`),
1926-07-01 → 2024-03-28, 25,710 days, 48 value-weighted industries. No costs, as in the paper.
Command: `C:\Python311\python.exe -X utf8 replications\century_industry_trends\run.py`

## Table 1, ours vs the paper (tolerances fixed in the plan before the run)

| Stat | Ours | Paper | Tolerance | |
|---|---|---|---|---|
| IRR | 18.5% | 18.2% | ±0.7 pp | match |
| Volatility | 12.3% | 12.6% | ±0.7 pp | match |
| Sharpe (mean / vol) | 1.38 | 1.39 | ±0.07 | match |
| Max drawdown | 29.8% | 33% | ±3 pp | **MISS** (−3.2 pp; ours is better) |
| Beta | 0.46 | 0.5 | ±0.05 | match |
| Market IRR (data check) | 10.08% | 9.7% | ±0.2 pp | **MISS** (+0.38 pp) |
| Market volatility | 17.12% | 17.1% | ±0.2 pp | match |

**Also close (not graded):** alpha 10.5% (paper 10.9%); hit ratio monthly 56% (56%), yearly 82% (82%), daily 57% (59%);
skew daily −0.8 (−0.9), monthly 0.7 (0.7), yearly 1.0 (1.1). The worst day is **1955-09-26** and the best **1940-11-07**,
the same dates as the paper (values −11.8% vs −12.0%, and +4.4% vs +5.4%).

**Structure (from the 2026 article):** entries 70% via Donchian (article ~69%); exits 87% via Keltner (~85%). Both match.

## What does not match, and the likely reasons

1. **Market IRR +0.38 pp: the data moved.** Our file is built from CRSP 202609; the paper's from ~2024. The market
   series uses no rule of ours, so this gap is the data alone. It is the same order as our IRR gap. Note also that the
   paper's own figures disagree with each other: "$1 → $16,000" over 97.75 years is 10.4%/yr, not 9.7%; "$1 → $25 million"
   is 19.0%/yr, not 18.2%. Their IRR is computed some other way, or the growth figures are rounded loosely.
2. **Max drawdown 29.8% vs 33%: fragile to choices the paper doesn't state.** The open choices move it by up to 9 pp:
   EMA alpha 1/n gives 23.7%, population vol 30.8%, N = active industries 33.1%. Return, volatility and Sharpe move far
   less (≤ 0.9 pp, ≤ 0.04). **A drawdown from this paper can't be pinned closer than about ±5 pp.**
3. **The leverage cap binds on 13.2% of days, against the article's ~0.5%. Not explained.** Mean gross exposure is 110%.
   The article describes Concretum's notebook (2% target, 20% per-industry cap), not the paper (1.5%, no per-industry
   cap), so the two may not be comparable. This is the open item: **Option B (run their notebook) is the tie-breaker.**

## Sensitivity to the open choices (run once, not tuned)

| Reading | IRR | Vol | Sharpe | MDD | Beta |
|---|---|---|---|---|---|
| Paper reading: EMA span, sample vol, N = 48 | 18.5% | 12.3% | 1.38 | 29.8% | 0.46 |
| EMA alpha = 1/n | 18.3% | 12.5% | 1.35 | 23.7% | 0.46 |
| Population vol | 18.9% | 12.7% | 1.37 | 30.8% | 0.47 |
| N = industries with data that day | 19.1% | 12.7% | 1.38 | 33.1% | 0.47 |

## What this means for the testing loop

- The rules as written give the paper's return, risk and Sharpe on the same data: **the effect is not an artefact of
  their code.** We can move to step 2 (the 31 SPDR ETFs, with costs) knowing our implementation matches theirs.
- Report drawdowns from this family of rules as a range, never a point.
- Still open: why the cap binds; whether Sortino (ours 1.95 vs 1.66) and beta t (ours 19.6, Newey-West, vs 135)
  differ only by definition. The paper's definitions aren't given.

## Checks behind the code

`pytest tests`: 16 pass, on synthetic prices only (the loader refuses inside the tests). Each of 6 sabotages turns a
named test red: entry on today's band, a stop not ratcheted, an exit that never fires, no 200% cap, a weight earning
the same day's return, a loader reading data in tests.
