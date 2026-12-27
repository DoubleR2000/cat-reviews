# I-039 Outside month (Altucher, *Trade Like a Hedge Fund*)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-039/ — verdict **Avoid**.

## Your prices

[INSTALL.md](../../INSTALL.md) sets up Python and RealTest. Either engine works alone, and neither needs our data. Put your prices in
`data/my_prices/`, one CSV per market. Until you do, both engines read the made-up prices there, which only check your install; then
move the MADE_UP file to any other folder. What this study needs beyond that guide:

- `Date`, `High`, `Low` and `Close`, with these names; capitals don't matter. Without a `High` or a `Low` column Python stops and says so,
  and our RealTest script lists no trades for that file. All the prices in a row must be adjusted the same way.
- An empty `High` or `Low` cell stops Python. RealTest fills it with that day's close and says so only in its import log.
- Start each file where its real highs and lows start. Old index files often repeat the close as the high and the low: both engines would trade
  those years as if they were real, and agree with each other.
- RealTest also uses columns named `Adj Close`, `AdjClose`, `RealClose`, `Split` or `Dividend`: delete those you don't mean it to use. Delete a
  `Symbol` column too: the file's name says which market it is.
- If a file starts after the 4th of a month, that first month is not used: its high and low are incomplete.
- If months are missing in the middle of a file, both engines treat the months on either side as neighbours, so a trade can be held across
  the hole. Python prints the longest one and how many others there are; if you only use RealTest, look for them yourself. Fill each hole,
  or split the file there.
- End all the files on the same day. If one stops earlier, on the last trading day of a month, a trade that ends that day is marked "end of data"
  by RealTest, and the comparison shows it as only in Python.
- **Dividends.** Python uses the `Close` column and leaves `Adj Close` out; RealTest uses both, so its trades then differ. For dividends to
  count in both, multiply `Open`, `High` and `Low` by `Adj Close / Close`, put `Adj Close` in the `Close` column, then delete the `Adj Close` column.
  The rule then reads adjusted highs and lows: each dividend lowers the highs and lows before it, so a few months can become outside, or stop being so.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe`):

```
python your_prices.py
```

On the made-up prices it prints 27 trades. Add `--help` for the options. `--cost` is for the round trip; its twin in the RealTest script,
`costSide`, is for each side. Change both.

## Run it in RealTest

Open this script, then Import and Test (INSTALL.md, section 3, also gives a line for PowerShell, to run from the `cat-reviews` folder):

```
rt/your_prices.rts
```

On the made-up prices it lists the same 27 trades, and saves them in `your_prices_trades.csv` beside it. Its percentages are after costs;
Python's Return column is before. Its notes say how to use Yahoo's prices instead of files. We haven't tested that.

## Do both engines agree?

After the RealTest run, this checks every trade, again from this folder. RealTest must have read the same files, not Yahoo.

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

It ends `Python and RealTest: AGREE`, or `DISAGREE` with the trades that differ. A trade only in RealTest: look for a column named `Adj Close`,
`Split` or the like. Only in Python: the market's share of the account may have been too small for one share, so raise `AccountSize`; if that
isn't it, look for days or years missing from the file.

If Python says the close is outside the day's high and low, the columns are adjusted differently: use one basis for all of them.

Your results will differ from ours where your markets, years or prices differ. The month in progress is left out until
its last trading day. Python counts every weekday but Good Friday and Memorial Day as a trading day, as in New York. For a market with other
holidays, a file that ends in the last days of a month can have that month counted too early or too late, and the engines can differ on it.
Once the next month's prices are in, they agree again.

The rest of this page repeats our own study, which needs every series below. The `data/` paths start from the `cat-reviews` folder;
make the folders yourself. Dates as `2026-01-30`.

## Data you need (not included)

- S&P 500 index daily OHLC from 1962, as `data/rt/sp500_2026-12-05/SP500.csv` with columns `date,open,high,low,close`, capitals or not (extra
  columns are ignored). In our file the daily highs and lows are much wider than the index's moves until 1982.
- For `checks.py` only: SPY daily OHLC from its start in January 1993, not adjusted for dividends, as
  `data/rt/index_2026-12-05/SPY.csv`, same columns.

Any vendor works; the numbers will differ slightly from ours.

## Steps (from this folder; `python` is the one in `venv`)

1. `python run.py` prints the result. Step 2 needs `python run.py --live`, which also writes `numbers.json`, the Python trades
   (`data/rt/outside_month_out/`) and RealTest's CSV.
2. In RealTest: import and test `rt/outside_month.rts` (paths are relative to the script).
3. `python compare.py` checks Python and RealTest list the same trades (exit 0 = agree).
4. `python checks.py` prints what the review reports beside the verdict; `--live` also writes `checks.json`.
5. For the pictures, from the `cat-reviews` folder: `python tools/review_charts.py I-039` (the growth chart) and
   `python tools/trade_report.py I-039` (the page of trades and its charts). Add `--live` to write them.

Files: `rules.py` (the rule), `run.py` (windows and verdict), `checks.py` (SPY, 1982 on, worst months), `compare.py`, `rt/outside_month.rts`, `RESULT.md`.
