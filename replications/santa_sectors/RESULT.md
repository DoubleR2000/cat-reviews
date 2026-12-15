# I-063 sectors: result

Run 2026-12-08 on the copy `data/rt/santa_sectors_2026-12-08/`, after `PLAN.md` was timestamped and committed
(3e6eb94). Reproduce: `C:\Python311\python.exe run.py` (prints everything below; `--live` writes `numbers.json`,
the windows and the RealTest series).

## Judged (bar t ≥ 2.71)

| Line | Years | Spread a year | t | Positive in | Verdict |
|---|---|---|---|---|---|
| 1. US, the year's losers − winners (bottom 3 − top 3 of nine SPDRs) | 1999–2025 (27) | +0.52 pp | +1.07 | 52% | Marginal |
| 2. Europe, the year's losers − winners (bottom 5 − top 5 supersectors) | 1992–2025 (34) | −0.37 pp | −1.32 | 41% | Avoid |
| 3. Cyclical − defensive, US and Europe pooled | 1999–2025 (27) | +0.55 pp | +1.77 | 74% | Marginal |

## Reported, not judged
- Line 3 halves: US +0.63 (t 1.59), Europe +0.46 (t 1.32). By decade: 2000s +0.94, 2010s +0.33, 2020s −0.15.
- Line 2 from 1999: −0.33 (t −1.01); negative in every decade.
- Line 1 with XLRE and XLC: +0.69 (t 1.34).
- Split at the turn (losers − winners, raw): US December +0.16 (t 0.88), January +0.29 (t 0.79); Europe December
  −0.28 (t −1.64), January −0.04 (t −0.22).
- Each sector alone (bar for one sector: t ≥ 3.05): every European supersector positive, +0.66 to +2.41; four clear
  3.05 (basic resources, construction & materials, financial services, energy). US: XLE +1.09 (t 1.33) at best,
  XLP −0.56 at worst. Equal weight: US +0.42 (t 0.91); Europe +1.26 (t 3.12); STOXX Europe 600 net +1.15 (t 2.92).
- Europe equal weight by period: 1992–98 +2.76 (t 2.95, STOXX's back-calculation), 1999–2025 +0.87 (t 2.05),
  2010–25 +0.41 (t 0.85). On a common calendar (days held by ≥ 10 supersectors): line 2 −0.34 (t −1.19), equal
  weight +1.27 (t 3.13).
- European funds against their index on the fund's own dates: every raw return gap within ±0.37 pp a year, none
  significant (largest |t| 1.66). On the index's own days EXSA/IMEU seemed +0.4 ahead: a calendar artefact (our
  German and London fund prices have no 24/31 December rows). Found by the independent check.

## Engines
`compare.py`: Python and RealTest list the same 243 SPDR windows (9 × 27), dates and returns within cent rounding.
Sabotage: one RealTest fill moved by 0.5% → DISAGREE on that trade; file restored → AGREE.

## Test
`tests/test_santa_sectors.py` (4 tests). Ranking at the exit instead of the entry → `test_rank_uses_entry_prices_only`
red; restored → green.
