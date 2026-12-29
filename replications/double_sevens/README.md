# I-073 Double 7's: run it yourself

The rule: a fund above its 200-day average closes at its lowest close of the last 7 days: in at the next open. It closes at its
highest close of the last 7 days: out at the next open. The page is [I-073](https://doubler2000.github.io/cat-reviews/reviews/I-073/).

There are two ways to use this folder, and the first needs no more than one file of prices:

1. **The rule on your own prices**, in Python or in RealTest. Either one is enough; neither needs the other.
2. **The whole study** (Python): every number on the page. It needs the files listed under [Prices for the whole study](#prices-for-the-whole-study).

Everything is here except prices, which our vendors don't let us pass on. New to Python or RealTest? [INSTALL.md](../../INSTALL.md) sets up both, step by step.

## Your prices

They go in the folder `data/my_prices` at the top of the repository, one CSV per fund, named after the fund. It comes with one file of made-up prices, `MADE_UP.csv`,
so you can check that everything works first. Move it out of the folder once your own files are in, or it is counted with them. Keep it, because some of the tests read it:

```text
cat-reviews/
    data/my_prices/MADE_UP.csv     (move it out later)
    data/my_prices/SPY.csv
    replications/double_sevens/
```

Each file has one row per trading day, with the columns in any order. `Adj Close` is optional (see Dividends), and so is `Volume`: SPY gave the same trades in both programs without it:

```text
Date,Open,High,Low,Close,Adj Close,Volume
2026-11-30,741.10,744.02,738.55,743.61,743.61,61234500
```

- **Dividends.** Either `Open`, `High`, `Low` and `Close` are already adjusted for dividends, or there is a column named `Adj Close`, which both programs read (we ran RealTest on a copy of SPY's prices moved away from their adjusted values: with `Adj Close` beside them 186 trades came out, without it 190). Without
  one or the other the rule still runs, but on slightly different trades (in Python, 189 on SPY since 2008, not 186).
- **History.** Start at least 200 trading days before the first trade you want: for the page's line, SPY from early 2007 or before.
- **Dates** are read as 2026-11-30, with the year in four digits, in both programs (our own files are written so). For 30/11/2026 add `--dates DMY` in Python, and in the RealTest script the line `CSVDateFmt:` tab `DMY` under the `DataPath` line that ends in `my_prices/`.
  Without that line RealTest gave no error on a day-first file, only wrong results (126 trades on SPY, not 186).
  For 11/30/2026 add `--dates MDY` in Python, and in the same place in the script the line `CSVDateFmt:` tab `MDY`.

## Run it in Python

You need Python 3.11. From this folder, in a terminal (after INSTALL.md the first line is done, and `python` is `..\..\venv\Scripts\python.exe`):

```
python -m pip install -r ../../requirements.txt
python your_prices.py
```

It prints one line per file. For the made-up prices it should be the first line here; the second is our own SPY prices, to 1 December 2026, and the page's first verdict line:

| Fund | Trades | Rose | Average | Days | Ordinary | Edge | t | Same length |
|---|---|---|---|---|---|---|---|---|
| MADE_UP | 131 | 89 | +0.37% | 6 | +0.18% | +0.20% | 0.89 | +0.11% |
| SPY | 186 | 135 | +0.50% | 6 | +0.28% | +0.22% | 1.47 | +0.15% |

`python your_prices.py --help` lists the options: other years (`--from 2015-01-01 --to 2019-12-31`), other costs (`--cost 0.2`, in % a side), every trade (`--trades`: fund, day in, day out, return after costs)
and another folder of prices (`python your_prices.py <folder>`).

**With only your own files in `data/my_prices`, stop here.** The commands below are the whole study: they need the files listed under
[Prices for the whole study](#prices-for-the-whole-study), and stop with a message naming the first one missing. Each command prints its results and writes nothing; the longest takes a minute or two.
`page_tables.py` reads the result files in this folder, which come with it. `charts.py` only names the charts; with `--live` it draws them, several of them from the prices.

```
python run.py
python classes.py
python class_portfolio.py
python battery.py
python page_numbers.py
python asked.py
python idle_days.py
python page_tables.py
python charts.py
```

With `--live` they also write their result files (`numbers.json`, `classes.json` and so on), the trade list and the charts.

## Run it in RealTest

You need RealTest and nothing else: no Python, no other script. The account is $100,000, and costs are 0.05% of the trade on each side.

1. Put your price files in `data/my_prices`, as above. To take SPY from Yahoo instead, open the script and delete the two slashes in front of `#define` near the top.
2. Open the script in RealTest, then Import, then Test:

```
rt/double_sevens.rts
```

The Results window, and the file `double_sevens_results.csv` beside the script, show the trades, the share of winners, the average trade, the average ordinary stretch (the benchmark `ordinary_stretch`) and the edge between
the two. On the made-up prices alone: 131 trades, 67.9%, +0.37%, +0.18%, +0.20%. On our SPY prices alone: 186 trades, 72.6%, +0.50%, +0.28%, +0.22%; Yahoo's SPY, taken on
28 December 2026, gave the same five. The trades are saved beside the script, in `double_sevens_trades.csv`, where a trade still open on the last day is listed too.

With several funds the account is shared equally between them, and the averages count every trade of every fund once. `hold` (6 days, SPY's middle holding time) is the same for all; Python works out each fund's own.

## Check that the two agree

After both have run on the same files:

```
python your_prices.py --compare rt/double_sevens_trades.csv
```

It ends with AGREE, or lists every trade that differs. RealTest begins on 1 January 2008 with no trade open, and the comparison starts Python the same way; the table
above follows each fund from its first day, so on a few funds it has one trade more or fewer. The last line of the comparison counts
the trades both list, so it can be one more than the table's. A trade not yet closed on the `--to` day is in the table and left out of the comparison.

For other years, give `--from` and `--to`, and in the script, under `Settings`, change `StartDate: 2008-01-01` and `EndDate: Latest` to the same days. For years before 1994, also change `StartDate: 1993-01-01` under `Import` to a year or more before your `--from`: the 200-day average needs those prices. For another cost, give `--cost` and change
`costSide`, also in % a side. When a fund's price
stays unchanged for a week, its close is both the 7-day low and the 7-day high: RealTest sells and buys back at the same open, while Python waits for the next low.
This script fills at the open, and on a day when a fund didn't trade (volume 0 and four equal prices) RealTest waited for the next open in our test, while Python doesn't, so the lists can differ there too.

For the study's own funds, `python compare.py --live` writes the price files, and RealTest is started with a switch and the script's full path (in PowerShell, from this folder):

```
python compare.py --live
& "$env:SystemDrive\RealTest\RealTest.exe" -define us_funds -import -test "$PWD\rt\double_sevens.rts" | Out-Null
python compare.py
```

The same with `--classes` and `-define class_funds` covers the 170 funds of the three lists.

## Prices for the whole study

All under `data/rt/` at the top of the repository. Prices are daily, adjusted for splits but not for dividends; the code adds the dividends itself.

| Folder | Files | Columns |
|---|---|---|
| `d7_2026-12-15/rsi/` | `<TICKER>_<ISIN>.csv` for the 55 funds of [markets.csv](../rsi_powerzones/markets.csv) | date, open, high, low, close, volume, RealClose |
| `d7_2026-12-15/sectors/` | the same for the 24 funds of [sectors.csv](sectors.csv) | the same |
| `d7_classes_2026-12-19/` | the same for the 170 funds of [fund_lists.json](fund_lists.json) and the bill fund SHV (copied, not used in the results) | the same |
| `dividends/` inside each of the three | `<ISIN>.csv` | type (`div`), ex_date, pay_date, value, currency |
| `d7_2026-12-15/sp500/` | `SP500.csv`, the S&P 500 index from 1928 | date, open, high, low, close |
| `d7_2026-12-15/vix/` | `VIX.csv`, from 1993 | date, close |
| `d7_asked_2026-12-28/` | `near_close.csv`, the S&P 500 E-mini future 30, 10 and 5 minutes before New York's close and at it | date, min30, min10, min5, at_close |
| the same | `fx.csv`, daily closes | date, EURUSD, GBPUSD, USDJPY, USDCHF, AUDUSD, USDCAD |
| the same | `big_shares.csv`, 24 American shares from 1962 to 1992, with dividends in the price | date, ticker, close, volume |
| the same | `sp_futures.csv`, the nearest S&P 500 future's daily return, 1982 to 2002 | date, ret |
| `d7_bills_2026-12-23/` | `DGS3MO.csv`, the 3-month Treasury yield, free from FRED | date, value (% a year) |

`RealClose` is the price as it printed that day. London prices are in pence (GBX), as in `markets.csv`. The page's prices end on 1 December 2026; other prices, or a later end, give slightly different numbers.
[fund_lists.json](fund_lists.json) says which funds were on each year's list; `copy_classes.py` shows how it was chosen, and `copy_data.py`, `copy_classes.py` and `copy_asked.py` are our own
copying tools, which you don't need.

## What is what

| File | What it does |
|---|---|
| `PLAN.md`, `PLAN.md.ots` | the pass marks, written and timestamped before the run |
| `engine.py` | the rule, the fills, the yardstick and the t |
| `run.py` | the book rebuilt, then the three judged lines |
| `your_prices.py`, `rt/double_sevens.rts` | the rule on your prices |
| `classes.py`, `class_portfolio.py`, `battery.py`, `page_numbers.py` | the ten steps, the portfolios, the other tests |
| `asked.py`, `fed_meetings.csv` | seven more questions: the average's length, both sides of it, the mirror, Federal Reserve weeks, currencies, before 1993, just before the close |
| `idle_days.py` | what the money could do on the days the rule is out of SPY: 23 choices |
| `page_tables.py`, `charts.py` | the page's tables and charts, from the result files (`numbers.json`, `battery.json`, `page.json`, `classes.json`, `class_portfolio.json`, `asked.json`, `idle_days.json`) |
| `compare.py` | Python against RealTest, trade by trade |
| `RESULT.md` | our notes on every result |

They also use `tools/prices.py`, `tools/perf.py` and `tools/own_prices.py`, and `rules.py` and `markets.csv` in `replications/rsi_powerzones`, all in this repository.

Tests: `python -m pytest tests -q --ignore=tests/test_site.py` at the top of the repository. They use made-up prices only.
