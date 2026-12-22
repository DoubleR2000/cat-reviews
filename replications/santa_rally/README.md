# I-063 Santa Claus rally

Review: [I-063 Santa Claus rally](https://doubler2000.github.io/cat-reviews/reviews/I-063/) **Tradeable**, as an
effect · verdict lines set first: [PLAN.md](PLAN.md).

## Data you need (not included)

Our vendors' terms don't allow us to share prices. To re-run this you need your own copy, in
`data/rt/santa_2026-12-08/`. Another vendor's prices can give slightly different numbers. All files are daily, one row
per trading day, oldest first.

| Folder | Files | Columns used | Needed for |
|---|---|---|---|
| `judged/` | `MSCI_<code>.csv`, 13 MSCI country price indices in local currency; codes and names in `run.py` (`MSCI`) | `date,close` | the judged stock line |
| `futures/<ROOT>/` | one file per contract, `<ROOT><month code><2-digit year>.csv` (e.g. `ZNH00.csv`), for the 26 roots in `run.py` (`FUTURES`) and `DX` | `date,close` | bonds, commodities, currencies, the dollar index |
| `seen/` | `<NAME>.csv`, the 29 indices in `reports.py` (`SEEN`) | `date,close`; `SP500.csv` also `open,high,low` | decades, tax groups, month ends, the comparison with the seen markets |
| `etf/` | `<TICKER>_<ISIN>.csv` for SPY, QQQ, IWM, DIA, TLT, IEF, LQD, HYG, GLD, SLV, USO, DBC, UUP, FXE, VIXY, VXX; `etfs.csv` (`ticker,isin`) | `date,open,high,low,close,RealClose`: `close` split-adjusted, `RealClose` as traded | the fund table, the volatility short |
| `etf/dividends/` | `<ISIN>.csv`, one row per dividend (`type` = `div`), amounts as paid | `type,ex_date,value,currency` | the same |
| `vol/` | `VIX.csv`, `STOXX_V2TX.csv` | `date,close` | volatility over the window |
| `sources/` | `almanac_santa.csv`, the S&P 500 column of the Almanac's table, p. 118 (typed from the book) | `year,rally_pct` | the check against the book |

Rows where an index's close equals the day before are removed (the market was shut). A series starts again after a gap
of more than 14 calendar days or a year with under 225 trading days. The files themselves are never changed.

## Steps (from this folder)

1. `python reproduce.py` checks the Almanac's and danw's own numbers.
2. `python run.py` prints the four judged lines; `python run.py --live` also writes `numbers.json`, every window and
   RealTest's price files (`data/rt/santa_out/`).
3. In RealTest: import and test `rt/santa.rts`. Then `python compare.py` checks both list the same 340 trades
   (exit 0 = agree).
4. What the page reports without judging (`mechanisms.py` and `breaks.py` read the windows that `run.py --live` wrote):
   - `python reports.py decades | taxes | attacks | month_turns | inference`
   - `python evidence.py`: what each line could detect, the comparison with the seen markets, where the profit comes
     from, the cuts by year, the dropped years. `python evidence.py power` needs no price data.
   - `python standard.py`: fills, buy and hold, trade statistics, the no-future-data check.
   - `python mechanisms.py`: funds, dollar, bonds, volatility, December so far.
   - `python breaks.py`: every losing trade and year.
5. `python charts.py --live` draws the charts and writes the trade lists. It also needs the windows of
   [santa_sectors](../santa_sectors/README.md) and [gold_turn](../gold_turn/README.md).

Tests, on made-up data only: `tests/test_santa_rally_rules.py`, `tests/test_santa_rally_inference.py`,
`tests/test_santa_rally_evidence.py`.
