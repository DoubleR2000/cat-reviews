# I-041 RSI(4) PowerZones

Review: [I-041 RSI(4) PowerZones](https://doubler2000.github.io/cat-reviews/reviews/I-041/) **Tradeable** ·
verdict lines set first: [PLAN.md](PLAN.md).

## Data you need (not included)

`data/rt/rsi_2026-12-05/<TICKER>_<ISIN>.csv`, daily, columns `date,open,high,low,close,volume`, prices as
traded (not dividend-adjusted). Ours come from our ETF store, copied 2026-12-05, to 2026-12-01:

| Ticker | ISIN | Market | First date used | Why that date |
|---|---|---|---|---|
| SPY | US78462F1030 | S&P 500 | 1993-01-29 | first bar |
| L100 | LU1650492173 | FTSE 100 | 2007-05-15 | first bar |
| MIDD | IE00B00FV128 | FTSE 250 | 2004-04-13 | first bar |
| DBXD | LU0274211480 | DAX | 2007-01-25 | first bar |
| DX2G | LU0322250985 | CAC 40 | 2013-01-01 | 2009–2012 thin (108–216 bars a year) |
| EXW1 | DE0005933956 | Euro Stoxx 50 | 2008-01-02 | first bar |
| TDT | NL0009272749 | AEX | 2009-12-14 | first bar; iShares IAEX (London) is thinner and has a 99× price in 2009 |
| LYXIB | FR0010251744 | IBEX 35 | 2009-01-02 | 2008 holds 17 bars and an 8-month hole |
| DBXI | LU0274212538 | FTSE MIB | 2011-01-01 | 2008–2010 thin (84–205 bars a year) |

The rule: the longest-history non-leveraged ETF held for each market, from where its history has no gap over
10 calendar days and no year under ~225 bars. SMI and OMX 30: no ETF held.

## Steps (from this folder)

1. `python run.py` prints every market and period; `python run.py --live` also writes `numbers.json`, the
   Python trades (`data/rt/rsi_out/`) and RealTest's CSVs plus `symbols.csv` (TickSize 0.0001: without it
   RealTest rounds fills on 3-decimal European prices to the cent).
2. In RealTest: import and test `rt/rsi_powerzones.rts` (each unit is its own strategy).
3. `python compare.py` checks Python and RealTest list the same trades, adds and exits (exit 0 = agree).
4. Charts: `python ../../tools/review_charts.py --live I-041`.
