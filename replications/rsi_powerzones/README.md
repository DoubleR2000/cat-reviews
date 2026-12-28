# I-041 RSI(4) PowerZones (Connors, *Buy the Fear, Sell the Greed*)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-041/ — verdict **Tradeable**, on SPY, and narrowly. Verdict lines, set first: [PLAN.md](PLAN.md).

Above the 200-day average, buy at the close when the 4-day RSI closes under 30. Buy a second, equal unit at a later close under 25 while the first is held.
Sell everything at the close when RSI(4) closes above 55. A first signal already under 25 is still one unit.
RSI is Wilder's and the average is a simple one, both on closes. A unit is half the account.

## Your prices

[INSTALL.md](../../INSTALL.md) sets up Python and RealTest. Either engine works alone, and neither needs our data. Put your prices in
`data/my_prices/`, one CSV per market. Until you do, both engines read the made-up prices there, which only check your install; then
move the MADE_UP file to any other folder. What this study needs beyond that guide:

- `Date` and `Close`, with these names; capitals don't matter. Dates as `2026-01-30`, or see INSTALL.md, section 4.
- At least 200 days before the first trade: the rule needs a 200-day average.
- RealTest also uses columns named `AdjClose` (and, in our test, `Adj Close`), `RealClose`, `Split` or `Dividend`: delete those you don't mean it to use. Delete a
  `Symbol` column too: the file's name says which market it is.
- **Splits.** `Close` must be adjusted for splits, and there should be no `Split` column: our Python script never adjusts for one, so the day of a split would look like a crash.
- **Dividends.** The review counts them. For the same here, put `Adj Close` in the `Close` column and delete the `Adj Close` column. With both columns in the file, Python uses
  `Close` and RealTest uses both, so some trades differ.
- End all the files on the same day. If one stops earlier, exactly on the day a trade is sold, RealTest marks that trade "end of data"
  and the comparison shows it as only in Python.

## Run it in Python

From this folder, `replications\rsi_powerzones` (`python` here means the one you made with INSTALL.md, so type `..\..\venv\Scripts\python.exe` in its place):

```
python your_prices.py
```

On the made-up prices it prints 135 trades, 87 of them with a second unit. The Return column is the average of the units bought, before costs.
In the summary, Won and Average are after costs.
The summary has one line for the years to 2017, which the book's test covers, and one for the years from 2018. Judge the rule on the later ones, once there are 30 trades.
"Ordinary" is the same market bought on any day it closed above its 200-day average and held as long as the median trade, at no cost.
"Edge" is Average minus Ordinary. Under the summary comes the edge's t: how large it is against the trades' own scatter. The review asked for 2.39. Under that,
luck can't be ruled out (the Russell 2000 in the review: edge +0.33%, t = 0.61).
The last lines say where the rule stands on the last day of each file: a trade open or not, how many units, RSI(4), and which side of its average the close is.
Add `--help` for the options. `--cost` is for the round trip (0.10 as shipped); its twin in the RealTest script, `costSide`, is
for each side (0.05). Change both.

## Run it in RealTest

Open this script, then Import and Test (INSTALL.md, section 3, also gives a line for PowerShell, to run from the `cat-reviews` folder):

```
rt/your_prices.rts
```

RealTest lists each unit as a trade of its own, so on the made-up prices it lists 222: 135 for `first_unit` and 87 for `second_unit`. It saves them in
`your_prices_trades.csv` beside it. Its percentages are after costs; Python's Return column is before.
The account is $100,000: half of it is for each unit, split evenly between the markets that have a price that day. So with several markets a second unit can be larger or
smaller than the first, if a market joined or left in between. The RealTest script lists trades only: for the ordinary hold and the edge, run the Python one.
The script's notes say how to use Yahoo's prices instead of files. We haven't tested that.
As the script reads them, Yahoo's prices don't have the dividends in, so the rule sees an ex-dividend drop as a fall and its trades can differ from the review's.

## Do both engines agree?

After the RealTest run, this checks every unit, again from this folder. RealTest must have read the same files, not Yahoo.

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

It ends `Python and RealTest: AGREE`, or `DISAGREE` with the first 20 differences. The number beside either word is how many units Python lists, not how many differ. It checks days and prices, not costs. If a unit is only in Python,
the market's share of the account may have been too small for one share: raise `AccountSize`. If it prints two different
returns for a unit, look for a column named `Split` or `RealClose`.

If one engine sells a day or more after the other and everything else matches, look at RSI(4) on the earlier day. Within about 0.0001 of 55 the two can round to different sides of the line. It
happened on 4 of our 17,408 trades. Neither is wrong; the rule has no answer for an exact tie.

A trade still open on the last day of your prices has no sale yet. Python's list and this check leave it out. RealTest's own list may still show it, with the reason
"end of test" or "end of data".

## Change the rule

The sell line is `rsi4 > 55` in `rt/your_prices.rts`, and `exit_=55` in `rules.py` for Python. The review shows what 50 to 65 did on SPY.

1. Work on a copy of this whole folder, beside it in `replications`: our own scripts use `rules.py` too.
2. Change both lines. The notes in the scripts will still say 55.
3. Run Python, then Import and Test again in RealTest, and compare. A trade list left over from the old rule gives `DISAGREE`.

An RSI(4) that closes within about 0.0001 of your new line can split the two engines, as at 55.

The rest of this page repeats our own study, which needs the series below. The `data/` paths start from the `cat-reviews` folder; make the folders yourself.

## Data you need (not included)

For each of the 55 ETFs in [markets.csv](markets.csv) (ticker, ISIN, currency, group), in `data/rt/rsi_2026-12-05/`:

- `<TICKER>_<ISIN>.csv`, daily, columns `date,open,high,low,close,volume,RealClose`:
  `close` adjusted for splits only, `RealClose` as traded. Ours end on 1 December 2026.
- `dividends/<ISIN>.csv`, columns `type,ex_date,pay_date,value,currency,...`, one row
  per dividend (`type` = `div`), amounts as paid. A fund that pays none (GLD) has a header-only file.
  A missing file is not reported: that market runs as if it paid nothing. We hold none for the FTSE 100 and DAX funds:
  both reinvest their dividends, so their prices already include them.

`checks.py` also needs Kenneth French's daily factors file, for the T-bill rate:
`data/french/2026-10-27/F-F_Research_Data_Factors_daily_CSV.zip`.

The 47 US ETFs are Connors' lists in *The Alpha Formula* (tables 5.1 and 8.1); the eight European and UK listings are the longest-history ETF we hold for each
index (SMI and OMX 30: none held). Any vendor works; the numbers will differ slightly from ours.

Each series starts where its history is clean (`prices.clean_start`): after the last gap over 10 calendar days
and the last full year under 225 bars. That trims, for example, the CAC 40 ETF to 2013, IBEX 35 to 2009,
FTSE MIB to 2011 and Belgium (EWK) to 2003. Dividends are added back in the run (`prices.total_return`), one dated on a day without a price on the next day that has one; pence
lines (MIDD) take GBP dividends × 100. The stored files are never changed.

## Steps (from this folder; `python` is the one in `venv`)

1. `python run.py` prints every market and period. The next steps need `python run.py --live` (about 20 minutes), which also writes `numbers.json`, the
   Python trades and daily returns (`data/rt/rsi_out/`), and RealTest's CSVs with dividends in, plus `symbols.csv`
   (a fine TickSize: without it our RealTest runs rounded fills to the cent).
2. In RealTest: import and test `rt/rsi_powerzones.rts` (each unit is its own strategy).
3. `python compare.py` checks Python and RealTest list the same trades, second units and exits (exit 0 = agree; exits
   on a day RSI(4) closed within 0.001 of 55 are counted as ties and set aside).
4. `python checks.py` prints what the review reports beside the verdict; `--live` also writes `checks.json`.
5. `python no_future.py` checks that no trade changes when later prices are taken away; `--live` also writes `no_future.json`.
6. `python charts.py --live` draws the review's charts into `docs/img/I-041/` and writes the downloadable trade
   list `docs/files/I-041/trades.csv`. From the `cat-reviews` folder, `python tools/trade_report.py I-041 --live` writes the page of trades.

Files: `your_prices.py` and `rt/your_prices.rts` (your prices), `rules.py` (the rule), `run.py` (55 markets and the verdict), `checks.py` (what is reported beside it),
`no_future.py`, `compare.py`, `charts.py`, `rt/rsi_powerzones.rts`.
