# I-029, I-033, I-037: three index trades

Reviews: [I-029 end-of-month panic](https://doubler2000.github.io/cat-reviews/reviews/I-029/) **Avoid** ·
[I-033 four down closes](https://doubler2000.github.io/cat-reviews/reviews/I-033/) **Marginal** ·
[I-037 autumn seasonal](https://doubler2000.github.io/cat-reviews/reviews/I-037/) **Avoid**.

## Data you need (not included)

- `data/rt/index_2026-12-05/SPY.csv` and `QQQ.csv`: daily, split-adjusted, columns `date,open,high,low,close`
  (extra columns ignored). Ours end 2026-11-20 and are not dividend-adjusted.
- `data/rt/sp500_2026-12-05/SP500.csv`: S&P 500 index daily from 1950 (closes are enough for I-037).

## Steps (from this folder)

1. `python run.py` prints all three; `python run.py --live` also writes `numbers.json`, the Python trades
   (`data/rt/calendar_index_out/`) and RealTest's CSVs.
2. In RealTest: import and test `rt/calendar_index.rts` (one strategy per idea).
3. `python compare.py` checks Python and RealTest list the same trades (exit 0 = agree).
