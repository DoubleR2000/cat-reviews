# I-041 RSI(4) PowerZones

Review: [I-041 RSI(4) PowerZones](https://doubler2000.github.io/cat-reviews/reviews/I-041/) **Tradeable** ·
verdict lines set first: [PLAN.md](PLAN.md).

## Data you need (not included)

For each of the 55 ETFs in [markets.csv](markets.csv) (ticker, ISIN, currency, group):

- `data/rt/rsi_2026-12-05/<TICKER>_<ISIN>.csv`, daily, columns `date,open,high,low,close,volume,RealClose`:
  `close` split-adjusted, `RealClose` as traded.
- `data/rt/rsi_2026-12-05/dividends/<ISIN>.csv`, columns `type,ex_date,pay_date,value,currency,...`, one row
  per dividend (`type` = `div`), amounts as paid. A fund that pays none (GLD) has a header-only file.

Ours come from our ETF store, copied 2026-12-05, to 2026-12-01. The 47 US ETFs are Connors' lists in *The Alpha
Formula* (tables 5.1 and 8.1); the eight European and UK listings are the longest-history ETF we hold for each
index (SMI and OMX 30: none held).

Each series starts where its history is clean (`prices.clean_start`): after the last gap over 10 calendar days
and the last full year under 225 bars. That trims, for example, the CAC 40 ETF to 2013, IBEX 35 to 2009,
FTSE MIB to 2011 and Belgium (EWK) to 2003. Dividends are added back in the run (`prices.total_return`); pence
lines (MIDD) take GBP dividends × 100. The stored files are never changed.

## Steps (from this folder)

1. `python run.py` prints every market and period; `python run.py --live` also writes `numbers.json`, the
   Python trades and daily returns (`data/rt/rsi_out/`), and RealTest's total-return CSVs plus `symbols.csv`
   (a fine TickSize: without it RealTest rounds fills to the cent).
2. In RealTest: import and test `rt/rsi_powerzones.rts` (each unit is its own strategy).
3. `python compare.py` checks Python and RealTest list the same trades, adds and exits (exit 0 = agree; exits
   on a day RSI(4) closed at 55.000 are counted as ties and set aside).
4. `python charts.py --live` draws the review's charts into `docs/img/I-041/` and writes the downloadable trade
   list `docs/files/I-041/trades.csv`.

Tests: `tests/test_rsi_powerzones.py` (rule, statistics, total return, fills, and the no-future-data check).
