# I-039 Outside month (Altucher, *Trade Like a Hedge Fund*)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-039/ — verdict **Avoid**.

## Data you need (not included)

S&P 500 index daily OHLC from 1962 (real highs and lows), as `data/rt/sp500_2026-12-05/SP500.csv`
with columns `date,open,high,low,close` (extra columns are ignored). Any vendor works; the numbers will differ
slightly from ours.

## Steps (from this folder)

1. `python run.py` prints the result; `python run.py --live` also writes `numbers.json`, the Python trades
   (`data/rt/outside_month_out/`) and RealTest's CSV.
2. In RealTest: import and test `rt/outside_month.rts` (paths are relative to the script).
3. `python compare.py` checks Python and RealTest list the same trades (exit 0 = agree).

Files: `rules.py` (the rule), `run.py` (windows and verdict), `compare.py`, `rt/outside_month.rts`, `RESULT.md`.
