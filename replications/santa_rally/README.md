# I-063 Santa Claus rally

Review: [I-063 Santa Claus rally](https://doubler2000.github.io/cat-reviews/reviews/I-063/) **Tradeable** by its line, as an effect in the
indices; the funds a reader can buy do not pass · verdict lines set first: [PLAN.md](PLAN.md).

## Your prices

Put them in `data/my_prices/`, one CSV per market, with at least `Date` and `Close`. Until you do, both engines read the
made-up prices there, which only check your install. When you add yours, move the MADE_UP file out: RealTest would trade it too. [INSTALL.md](../../INSTALL.md) sets up Python and
RealTest. Either engine works alone, and neither needs our data.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe` from this folder):

```
python your_prices.py
```

Add `--help` for the options: the cost, the first year, the order of the dates. To date the coming window, give your market's
holidays: `--holidays 2026-12-25,2027-01-01`. It counts Monday to Friday as trading days, less those.

## Run it in RealTest

Open this script, then Import and Test (its notes say how to use Yahoo's prices instead of files):

```
rt/your_prices.rts
```

## Do both engines agree?

After the RealTest run, `python your_prices.py --compare rt/your_prices_trades.csv` checks every trade and
ends `Python and RealTest: AGREE`. RealTest's own percentages are after costs, Python's Return column is before.
Close `rt/your_prices_trades.csv` before you run RealTest again: while another program held it open, the old list stayed (our test).

Your results will differ from ours where your markets, years or prices differ. If your vendor prints a price on days the market was
shut, remove those rows first: they shift the count of trading days. These two scripts don't do that, and don't restart a
series after a gap; our own study does both.

The rest of this page repeats our own study, which needs every series below.

## Data you need for our study (not included)

Our vendors' terms don't allow us to share prices. To re-run this you need your own copy, in
`data/rt/santa_2026-12-08/`. Another vendor's prices can give slightly different numbers. All files are daily, one row
per trading day, oldest first.

| Folder | Files | Columns used | Needed for |
|---|---|---|---|
| `judged/` | `MSCI_<code>.csv`, 13 MSCI country price indices in local currency; codes and names in `run.py` (`MSCI`) | `date,close`; also `high,low` for the worst prices and `source` (any label for where a row comes from) for `evidence.py sources` | the judged stock line |
| `futures/<ROOT>/` | one file per contract, `<ROOT><month code><2-digit year>.csv` (e.g. `ZNH00.csv`), for the 26 roots in `run.py` (`FUTURES`) and `DX` | `date,close` | bonds, commodities, currencies, the dollar index |
| `seen/` | `<NAME>.csv`, the 29 indices in `reports.py` (`SEEN`) | `date,close`; `SP500.csv` also `open,high,low` | decades, tax groups, month ends, the comparison with the seen markets |
| `etf/` | `<TICKER>_<ISIN>.csv` for SPY, QQQ, IWM, DIA, TLT, IEF, LQD, HYG, GLD, SLV, USO, DBC, UUP, FXE, VIXY, VXX, and the country funds EWM, EZA, THD, TUR, EIDO, EPHE, EDEN, ENOR, UAE; `etfs.csv` (`ticker,isin`) | `date,open,high,low,close,RealClose`: `close` split-adjusted, `RealClose` as traded | the fund tables, the volatility short |
| `etf/dividends/` | `<ISIN>.csv`, one row per dividend (`type` = `div`), amounts as paid and in the same unit as the fund's price (pence if the price is in pence); a fund that pays none still needs a file with the header line | `type,ex_date,value,currency` | the same |
| `vol/` | `VIX.csv`, `STOXX_V2TX.csv` | `date,close` | volatility over the window |
| `sources/` | `almanac_santa.csv`, the S&P 500 column of the Almanac's table, p. 118 (typed from the book) | `year,rally_pct` | the check against the book |

Rows where an index's close equals the day before are removed (the market was shut). A series starts again after a gap
of more than 14 calendar days or a year with under 225 trading days. The files themselves are never changed.

## Steps (from this folder)

1. `python reproduce.py` checks the Almanac's and danw's own numbers.
2. `python run.py` prints the four judged lines; `python run.py --live` also writes `numbers.json`, every window and
   RealTest's price files (`data/rt/santa_out/`).
3. In RealTest: import and test `rt/santa.rts`. Then `python compare.py` checks both list the same 340 trades
   (exit 0 = agree). Both list past trades only.
4. What the page reports without judging (`mechanisms.py` and `breaks.py` read the windows that `run.py --live` wrote):
   - `python reports.py` prints the decades, the attacks and the tax tables; `python reports.py month_turns` and
     `python reports.py inference` print the other two
   - `python evidence.py`: what each line could detect, the comparison with the seen markets, where the profit comes
     from, the cuts by year, another ordinary week, the dropped years, the two price sources, the nine country funds. `python evidence.py power` needs no price data.
   - `python standard.py`: fills, worst prices, buy and hold, trade statistics, the no-future-data check.
   - `python mechanisms.py`: funds, dollar, bonds, volatility, December so far.
   - `python breaks.py`: the six worst trades, the years below an ordinary week, each country's record.
5. `PLAN.md` is kept word for word as it was timestamped before the run, so it still says "Draft". It also says the window
   is gone in the US since 2000; by decade, it is since 2010. And it says every liquid index future tracks a market already
   seen; Thailand's SET50 future is an exception.
6. `python charts.py --live` draws the charts and writes the trade lists. It also needs the windows of
   [santa_sectors](../santa_sectors/README.md) and [gold_turn](../gold_turn/README.md).

Tests, on made-up data only: `tests/test_santa_rally_rules.py`, `tests/test_santa_rally_inference.py`,
`tests/test_santa_rally_evidence.py`.
