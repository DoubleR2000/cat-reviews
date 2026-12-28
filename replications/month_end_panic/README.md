# I-029 End-of-month panic (Altucher, *Trade Like a Hedge Fund*)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-029/ — verdict **Avoid**.

Buy the close of a month's last trading day after a fall of 1% or more that day, and sell at the next open. The scripts list two readings of the fall:

- `from_close`: measured from the close of the day before. The verdict was set on this one.
- `from_open`: measured from the same day's open. This one comes nearer to the book's figures.

The month's last day is the last one your file holds before a new month begins. The file's final day never counts: there is no next open to sell at yet. The scripts are for testing past trades, not for live orders.

## Your prices

[INSTALL.md](../../INSTALL.md) sets up Python and RealTest. Either engine works alone, and neither needs our data. Put your prices in
`data/my_prices/`, one CSV per market. Until you do, both engines read the made-up prices there, which only check your install; then
move the MADE_UP file to any other folder. Keep it: some of the site's tests need it back. What this study needs beyond that guide:

- `Date`, `Open` and `Close`, with these names; capitals don't matter. Dates as `2026-01-30`, or see INSTALL.md, section 4.
- RealTest also uses columns named `AdjClose` (and, in our test, `Adj Close`), `RealClose`, `Split` or `Dividend`: delete those you don't mean it to use. A
  `Symbol` column may stay if every row holds the same market. The file's name is what counts.
- **Splits.** `Open` and `Close` must both be adjusted for splits already: our Python script adjusts nothing, so the day of a split would look like a crash. Then delete any `Split` column, so that both engines read the same prices.
- **Dividends.** Python uses the `Open` and `Close` columns and leaves `Adj Close` out. In our test RealTest used it too: some
  signals then differed, and a trade held into a day with a dividend had the dividend in its percentage, which the comparison below doesn't show. Delete the `Adj Close` column and dividends count in neither. Don't just rename it to `Close`: the open would then be on another basis.
- **Missing days.** If the month's last day is missing from your file, the last one it does hold is taken instead, by both engines.
- A fall of exactly 1% counts, even when rounding inside the computer leaves it a hair short.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe`):

```
python your_prices.py
```

On the made-up prices it lists 72 trades: 37 for `from_close` and 35 for `from_open` (36 + 1 and 34 + 1 in the summary under them). Many nights are in both, so 72 is not the number of
different nights. The Return column is before costs. The summary has one line up to June 2003 and one for the years after. For a market older than QQQ, which began in March 1999, the first line
also holds the years before the book's.
Judge the rule on the later ones, once there are 30 trades. "Ordinary" is the average night of the same market and years, close to the next open, at no cost.
Add `--help` for the options. `--cost` is for the round trip; its twin in the RealTest script, `costSide`, is
for each side. Change both.

## Run it in RealTest

Open this script, then Import and Test (INSTALL.md, section 3, also gives a line for PowerShell, to run from the `cat-reviews` folder):

```
rt/your_prices.rts
```

On the made-up prices it lists the same 72 trades and 2 more bought on the last day, marked "end of test", which don't count. It saves them in `your_prices_trades.csv` beside it. Its percentages are after costs;
Python's Return column is before. Our RealTest script lists the trades only: we worked out the ordinary night and the edge in Python.
Its notes say how to use Yahoo's prices instead of files. We haven't tested that.

## Do both engines agree?

After the RealTest run, this checks every trade, again from this folder. RealTest must have read the same files, not Yahoo.

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

It ends `Python and RealTest: AGREE`, or `DISAGREE` with the trades that differ. It checks days and prices, not costs. If a trade is only in Python,
the market's share of the account may have been too small for one share: raise `AccountSize`. If it prints two different
returns for a trade, look for a column named `Split` or `RealClose`.

A signal on the last day of your prices has no next open yet. Python and this check leave it out. RealTest's own list can still show it, with the reason
"end of test".

The rest of this page repeats our own study, which needs the series below. The `data/` paths start from the `cat-reviews` folder; make the folders yourself.

## Data you need (not included)

In `data/rt/index_2026-12-05/`:

- `QQQ.csv` from March 1999 and `SPY.csv` from January 1993, daily, adjusted for splits and not for dividends, with columns named exactly `date,open,high,low,close,RealClose`:
  here capitals do matter (other columns are ignored). `RealClose` is the price as traded, before any split adjustment; `checks.py` needs it to add the dividends back. SPY has never
  split, so it equals `close`. For QQQ it is twice `close` before 20 March 2000. Ours end on 20 November 2026.
- `dividends/QQQ.csv` and `dividends/SPY.csv`, for `checks.py` only: one row per dividend, with columns `type,ex_date,value`; `type` is `div`.

Any vendor works; the numbers will differ slightly from ours.

## Steps (from this folder; `python` is the one in `venv`)

1. `python run.py` prints the result. The next steps need `python run.py --live`, which also writes `numbers.json`, the Python trades
   (`data/rt/month_end_panic_out/`) and RealTest's CSVs.
2. In RealTest: import and test `rt/month_end_panic.rts` (paths are relative to the script).
3. `python compare.py` checks Python and RealTest list the same trades (exit 0 = agree).
4. `python checks.py` prints what the review reports beside the verdict; `--live` also writes `checks.json`.
5. `python chart.py --live` draws the chart. From the `cat-reviews` folder, `python tools/trade_report.py I-029 --live` writes the page of trades,
   from the same price files and step 1's trades.

Files: `your_prices.py` and `rt/your_prices.rts` (your prices), `rules.py` (the two readings), `run.py` (windows and verdict), `checks.py` (what is reported beside it), `compare.py`, `chart.py`, `rt/month_end_panic.rts`, `RESULT.md`.
