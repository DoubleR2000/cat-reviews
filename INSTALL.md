# Install and run

You can use Python, RealTest, or both. Everything is here except the prices: our vendors don't allow us to share them,
so you bring your own. The examples here are the Santa Claus rally's (`santa_rally`, with `santa_sectors` and `gold_turn`). Any other study whose folder holds a `your_prices.py`
runs the same way, and its README says what differs: the columns it needs, the dividends, the names of its files and what the made-up prices should give. Where the two differ, follow the README. Tested on Windows 11 with Python 3.11 and RealTest 2.0.33.

## 1. Get the files

On the GitHub page press **Code**, then **Download ZIP**, and unzip it. The folder is called
`cat-reviews-main`; rename it `cat-reviews`. With git:

```
git clone https://github.com/DoubleR2000/cat-reviews.git
```

## 2. Python

1. Install Python 3.11 (64-bit) from python.org: 3.11.9 is the last with a Windows installer. In the installer, tick **Add python.exe to PATH**.
2. Open PowerShell in the `cat-reviews` folder (in File Explorer: right-click inside it, **Open in Terminal**) and run
   these lines one at a time:

```
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pytest tests -q --ignore=tests/test_site.py
```

The last line should say "passed" and no "failed". If a test failed for lack of memory, close other programs and run them again. Run the tests before you move the made-up prices out, as some of them read those.
The tests left out check the website, which you don't need.
Elsewhere in this repository, `python` means the one you just made: `venv\Scripts\python.exe` inside `cat-reviews`. On a
Mac or Linux it is `venv/bin/python` (not tested here).

## 3. RealTest

RealTest is a paid Windows program from mhptrading.com, with a 30-day free trial (so its licence file says).
To run a script:

1. **File > Open**, and choose the `.rts` file inside `cat-reviews`. Leave it in its folder: it finds its files from there.
2. Run **Import**, which loads the prices.
3. Run **Test**, which lists the trades.

The same from PowerShell, in the `cat-reviews` folder, with RealTest installed in its usual place (we ran it with RealTest closed):

```
& "$env:SystemDrive\RealTest\RealTest.exe" -import -test "$PWD\replications\santa_rally\rt\your_prices.rts" | Out-Null
```

In our test the prompt came back when RealTest had closed. A run that worked prints nothing; one that failed prints RealTest's error message
(our test, in a PowerShell window). The trades are then in `your_prices_trades.csv`, beside
the script: check that the file's time is the time of your run.
For another study, put its folder in place of `santa_rally` and its script in place of `your_prices.rts`. Its README names the list it saves.

To check a run from PowerShell, open `batchlog.txt` in RealTest's own folder. It is written anew each time: `OK` lines when the run worked, and the error when it didn't.
Read all of it. With the trade list open in another program, ours said `Unable to create` the list, then `OK`, and the old list stayed
(our test, with 2.0.33; the manual says such a run ends with code 9 and no `OK`). So close the list before you run, and check its time afterwards.
In RealTest's own window, errors pop up.

## 4. Your prices

One CSV file per market, named after it (`SPY.csv`), one row per trading day:

```
Date,Open,High,Low,Close,Volume
2026-01-30,405.95,406.76,399.35,400.15,1000000
```

- Put them in `data/my_prices/`. Both engines read that folder, so there is no path to change.
- It comes with made-up prices, named MADE_UP, to check your install. Move that file to any other folder once your own files are in, or RealTest trades it beside them. Keep it: some of the tests read it, so put it back before you run those again.
- For the Santa Claus rally only `Date` and `Close` are needed, and capitals don't matter. Python trades on `Close` alone. RealTest
  also reads `AdjClose` (and, in our test, `Adj Close`), `RealClose`, `Split` and `Dividend`: delete those you don't mean it to use.
- Dates as `2026-01-30`. Day first (30/01/2026): `--dates DMY` in Python, and `CSVDateFmt: DMY` under `DataPath` in RealTest. Month first
  (01/30/2026): `--dates MDY` in Python; in RealTest, `CSVDateFmt: MDY` under `DataPath`, unless its own date setting is already month first.
- Commas between the columns and points in the numbers. Python also reads semicolons; RealTest needs `CSVDelim: Semicolon` under
  `DataPath`. Without it, in our test with a good file beside it, it skipped the semicolon file with no message.
- **Dividends**, for the Santa Claus rally. Python uses the `Close` column and leaves `Adj Close` out; RealTest used both in our test, so its trades then
  differed. For dividends to count in both, put `Adj Close` in the `Close` column, then delete the `Adj Close` column. If your file has no `Adj Close`, ask your vendor whether its `Close` includes dividends. A sign that it does: for a fund that pays them and never split, an old close is lower than the price published that day.
- Some studies' RealTest scripts have a switch to read Yahoo's prices. We haven't tested it for the Santa Claus rally; another study's README says if it has one, and if we tested it.

## 5. First run

```
cd replications\santa_rally
..\..\venv\Scripts\python.exe your_prices.py
```

This reads the made-up prices and prints 23 windows. If it does, Python works. In RealTest, Import and Test
`rt\your_prices.rts`: it lists the same 23 trades (its percentages are after costs, Python's Return column is before).

Then put your own files in and run both again. To start RealTest from PowerShell, go back to `cat-reviews` first (`cd ..\..`) and
use the line in section 3. Then, back in the study's folder (`cd replications\santa_rally`),
check that the two agree on every trade:

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

It ends `Python and RealTest: AGREE` and the number of windows (23 on the made-up prices), or `DISAGREE` with the trades that differ below it.

For the Santa Claus rally the Python option `--cost` is for the round trip and its twin in the RealTest script, `costSide`, is for each side. In another study `--cost` may be for each side too: its README says. Change both.

Files kept somewhere else: name the folder after `your_prices.py`, and put it on the `DataPath` line in RealTest.

## 6. Our own study

The other scripts in a study's folder (`run.py`, `compare.py` and the rest) repeat our own tests. They need the price files
listed in its README, and stop with the name of the first one missing. Another vendor's prices can give slightly different
numbers.

## 7. With an AI assistant

Open the `cat-reviews` folder in your assistant and ask:

> Read INSTALL.md and the README of the study I want, <the folder>. Install what is needed, run its your_prices.py on the
> made-up prices, then on my own price files in <your folder>. Don't change the rule. Show me the output.

## If something fails

| Message | What to do |
|---|---|
| `No module named 'polars'` | Use the Python inside `venv`, not another one. |
| `Missing file: ...` | It names the file and how to get it. |
| `can't read the date` | Add `--dates DMY` or `--dates MDY`. |
| `no date column`, `no open column` and the like | Rename your column to `Date`, `Open` and so on. |
| `only in Python` when comparing | If the script buys whole shares, the market's share of the account may be too small for one: raise `AccountSize`. If that isn't it, look for days or years missing from the file, and see the study's README. |
| RealTest: `CSV DataPath does not exist` | Correct the `DataPath` line. If the script reads the study's own price files, first run the command its README gives to write them. |
| RealTest: `No files with .csv extension were found` | The folder is empty: put your price files in `data/my_prices/`, or move MADE_UP.csv back. |
| RealTest: `No symbols were imported` | Check that the files have a header row and commas between the columns (or add `CSVDelim: Semicolon`, section 4). |

The three RealTest messages are the ones it gave in our own tests.
