# I-037 Autumn seasonal (Donnelly, *Alpha Trader*)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-037/ — verdict **Avoid**.

Each year: short at the last close before 16 September, out at the last close on or before 9 October.

## Your prices

[INSTALL.md](../../INSTALL.md) sets up Python and RealTest. Either engine works alone, and neither needs our data. Put your prices in
`data/my_prices/`, one CSV per market. Until you do, both engines read the made-up prices there, which only check your install; then
move the MADE_UP file to any other folder. What this study needs beyond that guide:

- `Date` and `Close`, with these names; capitals don't matter. Dates as `2026-01-30`, or see INSTALL.md, section 4.
- RealTest also uses columns named `Adj Close`, `AdjClose`, `RealClose`, `Split` or `Dividend`: delete those you don't mean it to use. Delete a
  `Symbol` column too: the file's name says which market it is.
- **Dividends.** Someone short pays them. Python uses the `Close` column and leaves `Adj Close` out. RealTest uses both: the days and prices of
  its trades stay the same, but its percentages take the dividends off, and the comparison below doesn't show that. For dividends to count in
  both, put `Adj Close` in the `Close` column and delete the `Adj Close` column.
- A year counts only if there is a price from 9 to 15 September and another from 3 to 9 October. Otherwise both engines leave that year
  out. A hole in the middle of the window doesn't matter: only the two ends are used.
- One US trade needed hindsight. In 2001 the exchange shut without warning after 10 September, and both engines enter at that close.
- End all the files on the same day. If one stops earlier, exactly on the day a trade ends, RealTest marks that trade "end of data"
  and the comparison shows it as only in Python.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe`):

```
python your_prices.py
```

On the made-up prices it prints 23 trades. The returns are the short's: when the market falls, they are positive. The summary under them has one
line for the author's years, 1990–2020, and one for the others. Judge the rule on the others, once there are 30 trades: the author found his dates in 1990–2020, so it looks
good there. A fund that starts in the 1990s leaves only a handful of others, too few to settle it. "Ordinary" is the average short of the same length in the same years, at no cost.
Add `--help` for the options. `--cost` is for the round trip; its twin in the RealTest script, `costSide`, is
for each side. Change both.

## Run it in RealTest

Open this script, then Import and Test (INSTALL.md, section 3, also gives a line for PowerShell, to run from the `cat-reviews` folder):

```
rt/your_prices.rts
```

On the made-up prices it lists the same 23 trades, and saves them in `your_prices_trades.csv` beside it. Its percentages are after costs;
Python's Return column is before. It lists the trades only: the ordinary short and the edge come from Python.
Its notes say how to use Yahoo's prices instead of files. We haven't tested that.

## Do both engines agree?

After the RealTest run, this checks every trade, again from this folder. RealTest must have read the same files, not Yahoo.

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

It ends `Python and RealTest: AGREE`, or `DISAGREE` with the trades that differ. It checks days and prices, not costs. If a trade is only in Python,
the market's share of the account may have been too small for one share: raise `AccountSize`. If it prints two different
returns for a trade, look for a column named `Split` or `RealClose`.

A window still running when your prices end is left out by Python and by this check. RealTest's own list still shows it, with the reason
"end of test" or "end of data": don't count it. Python counts every weekday as a trading day here, as New York is open on each from
16 September to 9 October in a normal year. For a market with other holidays, or open at weekends, a file that ends in the first days of October can differ
between the engines. Once later prices are in, they agree again.

The rest of this page repeats our own study, which needs the series below. The `data/` paths start from the `cat-reviews` folder; make the folders yourself.

## Data you need (not included)

- S&P 500 index, daily closes from 1950, as `data/rt/sp500_2026-12-05/SP500.csv` with columns `date,close`, capitals or not (extra columns and
  earlier years are ignored). Ours ends on 4 December 2026. Only the page of trades needs 1949 as well, for the first 200-day average.

Any vendor works; the numbers will differ slightly from ours.

## Steps (from this folder; `python` is the one in `venv`)

1. `python run.py` prints the result. The next steps need `python run.py --live`, which also writes `numbers.json`, the Python trades
   (`data/rt/autumn_seasonal_out/`) and RealTest's CSV.
2. In RealTest: import and test `rt/autumn_seasonal.rts` (paths are relative to the script).
3. `python compare.py` checks Python and RealTest list the same trades (exit 0 = agree).
4. `python checks.py` prints what the review reports beside the verdict; `--live` also writes `checks.json`.
5. `python chart.py --live` draws the chart. From the `cat-reviews` folder, `python tools/trade_report.py I-037 --live` writes the page of trades,
   from the same S&P 500 file and step 1's trades.

Files: `your_prices.py` and `rt/your_prices.rts` (your prices), `rules.py` (the rule), `run.py` (windows and verdict), `checks.py` (what is reported beside it), `compare.py`, `chart.py`, `rt/autumn_seasonal.rts`, `RESULT.md`.
