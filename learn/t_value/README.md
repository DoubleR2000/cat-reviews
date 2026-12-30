# Mister t, the t value: run it yourself

Pages: [Meet Mister t](https://doubler2000.github.io/cat-reviews/learn/quant/t-value/) and
[When Mister t gets it wrong](https://doubler2000.github.io/cat-reviews/learn/quant/t-traps/)

Everything here is made up, so you need no prices. The random numbers are seeded, so you get the numbers we print. There is no RealTest script: this lesson is Python only.

| File | What it is |
|---|---|
| `my_t.py` | your own t, step by step, from a file of returns |
| `returns.csv` | ten made-up years of daily returns to try it on |
| `sims.py` | the experiments behind both pages |
| `numbers.json` | what `sims.py` found, as the pages print it |

## Set up

Follow sections 1 and 2 of [INSTALL.md](../../INSTALL.md): get the whole `cat-reviews` folder, then make the Python environment. You can skip the `pytest` line there: it tests the whole site's code and
takes several minutes. Then, in PowerShell, go from `cat-reviews` to this folder:

```
cd learn\t_value
Set-Alias python "$PWD\..\..\venv\Scripts\python.exe"
```

The second line makes `python` mean the one you just made, until you close the window.

## Run it in Python

The made-up account of "Meet Mister t", section 5. It ends with t = 1.58, twice:

```
python my_t.py returns.csv
```

All the experiments of both pages. It takes a few seconds, and ends with "Would write numbers.json and returns.csv": nothing was changed (`--live` writes them):

```
python sims.py
```

### For "Meet Mister t"

The nine trades with a +12 in place of the first +3 (section 3's "Try it"). Look at `t`: 1.434.

```
python -c "import sims; print(sims.nine_trades((12, -1, 3, -1, 1, 3, -1, 3, -1)))"
```

A real strategy with a Sharpe of 1 in place of 0.5. Look at `years`: 4.

```
python -c "import sims; print(sims.sharpe_years(sharpe=1))"
```

### For "When Mister t gets it wrong"

Tries (section 2). The best of 200 worthless versions: look at `typical`, about 2.7.

```
python -c "import sims; print(sims.tries(counts=(200,)))"
```

Streaks (section 3). Each day keeps half of the day before: `passed` is 0.12, about 1 time in 8.

```
python -c "import sims; print(sims.streaks(carry=0.5))"
```

The bad day (section 4). A crash of 20% about once in 10 years, in 6 years of days: `passed` is 0.09, about 1 time in 11.

```
python -c "import sims; print(sims.daily_crash(every=10))"
```

## Your own returns

Save them as a CSV file with a column named `return`: one row per day, as a decimal, so +1.2% is 0.012. Keep the days you held nothing.

If you know what cash paid each day, put it in a column named `cash`. On a day you held nothing, write the same number in both columns, or 0 in both, so that the day counts as zero. Leave the column out for futures, or for
shares bought against shares sold short, when the returns are only the gains and losses of the trades: the interest was never in them ("The two Sharpe ratios" on the page explains why). Returns should be after costs. Then:

`python my_t.py mine.csv`

For monthly returns add `--per-year 12`, for weekly `--per-year 52`.

## How to read the names in `sims.py`

- `thrown` counts how many of the `runs` reached each t. `theory` is what the bell curve says, as a part of 1: 0.02275 is 1 in 44. For a t of 4 it is 0.0000317, 1 in 32,000, which `sims.py` prints as 0.0 because it rounds to four decimals.
- `swing` is luck's usual swing, and `chance` how often worthless trades do that well.
- `passed` is t of 2 or more. Everything from `fat_tails` on belongs to "When Mister t gets it wrong".
- `median_t_whole` is the typical t: half the runs did better, half did worse.
