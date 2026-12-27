# Eight ways a backtest lies to you: run it yourself

Page: https://doubler2000.github.io/cat-reviews/learn/quant/tools/

Every simulated number on that page comes from `sims.py`, in this folder. The markets are made up, so you need no prices, and
the random numbers are seeded, so you get the numbers we print. There is no RealTest script here: this page is Python only.

## Set up

Follow sections 1 and 2 of [INSTALL.md](../INSTALL.md): get the whole `cat-reviews` folder, then make the Python environment. `sims.py` alone
isn't enough, because it uses two files from elsewhere in the folder. You can skip the `pytest` line there: it tests the whole site's code and takes several minutes. Then, in PowerShell, go from `cat-reviews` to this folder:

```
cd learn
Set-Alias python "$PWD\..\venv\Scripts\python.exe"
```

The second line makes `python` mean the one you just made, until you close the window. So the commands below work as they are.

## Run it in Python

All eight simulations. It takes well under a minute:

```
python sims.py
```

Each line is one section of the page, in order. It ends with "Would write learn/numbers.json": nothing was changed (`--live` writes that file).

How to read the names:

- `share_...` is how often something happened, as a part of 1: `share_t2` 0.0223 is 223 in 10,000, or 1 in 45. `t2` means t of 2 or more.
  Except `share_best_1`: that is the best trade's part of the summed log return, so 0.303 is 30%.
- `edge_...`, `trade_worst`, `detectable_edge` and `mean_range` are returns, also as parts of 1: 0.0062 is 0.62%.
- `known` and `formula` are what theory says the share should be. In `t_value` it counts one side, in `overlap` both.
- `_in` is on the years used to choose, `_out` on the years after. `naive` is the plain t, `nw` the Newey-West one.
- `share_nw_long` is Newey-West again, counting neighbours out to `long_lags` days in place of hold − 1.
- `share_best_bar` holds every idea to the last idea's bar. `share_any_own_bar` holds each idea to its own bar, in turn.
- `edge_close` and `edge_worst` are the average trade less the average of any four days, at the close and at the worst fills. `trade_worst` is the
  average trade itself at the worst fills.
- `cases_needed` is the number of trades that lets the test see the edge 8 times in 10.

The "Try it" at the end of each section:

```
python -c "import sims; print(sims.t_value(trades=800, days=2500))"
python -c "import sims; print(sims.out_of_sample(rules=50))"
python -c "import sims; print(sims.baseline(drift=0.0002))"
python -c "import sims; print(sims.baseline(drift=0))"
python -c "import sims; print(sims.baseline(runs=20000))"
python -c "import sims; print(sims.rising_bar(ideas=100))"
python -c "import sims; print(sims.rising_bar(trades=20))"
python -c "import sims; print(sims.power(trades=436))"
python -c "import sims; print(sims.overlap(hold=1))"
python -c "import sims; print(sims.overlap(days=25200))"
python -c "import sims; print(sims.worst_fills(sd=0.005, gap=0.001, wick=0.001))"
python -c "import sims; print(sims.concentration(lucky=0.10))"
```

What to look at, in the same order:

| Section | Look at |
|---|---|
| 1 | `share_t2` 0.0235 |
| 2 | `share_t2_in` 0.719 |
| 3, slower market | `share_t2_vs_zero` 0.1805 |
| 3, flat market | `share_t2_vs_zero` 0.034 |
| 3, more runs | `share_t2_vs_baseline` 0.0165 |
| 4, a hundred ideas | `share_best_t2` 0.8985, `bar` 3.29, `share_best_bar` 0.0525 |
| 4, 20 trades each | `share_best_bar` 0.142 |
| 5 | `share_clears` 0.805 |
| 6, no overlap | `share_naive` 0.046 |
| 6, a hundred years | `share_nw` 0.096, `share_nw_long` 0.047 |
| 7 | `edge_worst` 0.0011, `mean_range` 0.0058 |
| 8 | `share_best_1` 0.303 |

Change any number in the brackets to run your own. The names you can change are in the first line of each function in `sims.py`. In `baseline` and `worst_fills`, `sd` is per day, and so
is `drift`: a drift of 0.0005 a day is 12.6% a year before compounding. In the others, `sd` is the spread of one trade, except in `overlap`, where it is one day's.

The two charts. This only says what it would draw; add `--live` to draw them again over ours, in `docs/img/learn`:

```
python charts.py
```
