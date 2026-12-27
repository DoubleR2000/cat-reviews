# I-033 Four down closes (Altucher, *Trade Like a Hedge Fund*)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-033/ — verdict **Marginal**.

Buy a close after four straight down closes and sell at the next close. The scripts list two readings of that rule:

- `fourth_only`: the 4th down close and no later one of the same run. The verdict was set on this one.
- `four_or_more`: the 4th and every further down close. This one gives the book's QQQ figure, and comes close to its SPY one.

A close equal to the one before is not a down close, so it ends a run.

## Your prices

[INSTALL.md](../../INSTALL.md) sets up Python and RealTest. Either engine works alone, and neither needs our data. Put your prices in
`data/my_prices/`, one CSV per market. Until you do, both engines read the made-up prices there, which only check your install; then
move the MADE_UP file to any other folder. What this study needs beyond that guide:

- `Date` and `Close`, with these names; capitals don't matter. Dates as `2026-01-30`, or see INSTALL.md, section 4.
- RealTest also uses columns named `AdjClose` (and, in our test, `Adj Close`), `RealClose`, `Split` or `Dividend`: delete those you don't mean it to use. Delete a
  `Symbol` column too: the file's name says which market it is.
- **Splits.** `Close` must be adjusted for splits, and there should be no `Split` column: our Python script never adjusts for one, so the day of a split would look like a crash.
- **Dividends.** Python uses the `Close` column and leaves `Adj Close` out. RealTest uses both, so on a day with a dividend it can see
  a different run of down closes: some trades then differ. For dividends to count in both, put `Adj Close` in the `Close` column and delete the `Adj Close` column.
- A missing day does not end a run: Python compares each close with the last one in the file, and so did RealTest in our test with a hole in one of two files (the script has no `Padding:` line; don't add one).
- `fourth_only` needs to see a run begin, so a file that opens in the middle of one gives no such trade there.
- End all the files on the same day. If one stops earlier, exactly on the day a trade ends, RealTest marks that trade "end of data"
  and the comparison shows it as only in Python.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe`):

```
python your_prices.py
```

On the made-up prices it prints 540 trades: 187 for `fourth_only` and 353 for `four_or_more` (add up the Trades column of the summary under them). The first group is part of the second, so don't add
them up. The Return column is before costs. The summary has one line for the book's years, to 2003, and one for the years from
2004. Judge the rule on the later ones, once there are 30 trades. "Ordinary" is the average day of the same market and years, close to close, at no cost.
Add `--help` for the options. `--cost` is for the round trip; its twin in the RealTest script, `costSide`, is
for each side. Change both.

## Run it in RealTest

Open this script, then Import and Test (INSTALL.md, section 3, also gives a line for PowerShell, to run from the `cat-reviews` folder):

```
rt/your_prices.rts
```

On the made-up prices it lists the same 540 trades and 2 more bought on the last day, marked "end of test", which don't count. It saves them in `your_prices_trades.csv` beside it. Its percentages are after costs;
Python's Return column is before. Our RealTest script lists the trades only: we worked out the ordinary day and the edge in Python.
Its notes say how to use Yahoo's prices instead of files. We haven't tested that.

## Do both engines agree?

After the RealTest run, this checks every trade, again from this folder. RealTest must have read the same files, not Yahoo.

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

It ends `Python and RealTest: AGREE`, or `DISAGREE` with the trades that differ. It checks days and prices, not costs. If a trade is only in Python,
the market's share of the account may have been too small for one share: raise `AccountSize`. If it prints two different
returns for a trade, look for a column named `Split` or `RealClose`.

A signal on the last day of your prices has no next close yet. Python and this check leave it out. RealTest's own list still shows it, with the reason
"end of test" or "end of data".

The rest of this page repeats our own study, which needs the series below. The `data/` paths start from the `cat-reviews` folder; make the folders yourself.

## Data you need (not included)

In `data/rt/index_2026-12-05/`:

- `SPY.csv` from January 1993 and `QQQ.csv` from March 1999, daily, adjusted for splits and not for dividends, with columns named exactly `date,open,high,low,close,volume,RealClose`:
  here capitals do matter (other columns are ignored). `RealClose` is the price as traded, before any split adjustment; `checks.py` needs it to add the dividends back. SPY has never
  split, so it equals `close`. For QQQ it is twice `close` before 20 March 2000. Ours end on 20 November 2026.
- `dividends/SPY.csv` and `dividends/QQQ.csv`, for `checks.py` only: one row per dividend, with columns `type,ex_date,value`; `type` is `div`.

Any vendor works; the numbers will differ slightly from ours.

## Steps (from this folder; `python` is the one in `venv`)

1. `python run.py` prints the result. The next steps need `python run.py --live`, which also writes `numbers.json`, the Python trades
   (`data/rt/four_down_out/`) and RealTest's CSVs.
2. In RealTest: import and test `rt/four_down.rts` (paths are relative to the script).
3. `python compare.py` checks Python and RealTest list the same trades (exit 0 = agree).
4. `python checks.py` prints what the review reports beside the verdict; `--live` also writes `checks.json`.
5. `python chart.py --live` draws the chart. From the `cat-reviews` folder, `python tools/trade_report.py I-033 --live` writes the page of trades,
   from the same price files and step 1's trades.

Files: `your_prices.py` and `rt/your_prices.rts` (your prices), `rules.py` (the two readings), `run.py` (windows and verdict), `checks.py` (what is reported beside it), `compare.py`, `chart.py`, `rt/four_down.rts`, `RESULT.md`.
