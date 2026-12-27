# Eight ways a backtest lies to you: run it yourself

Page: https://doubler2000.github.io/cat-reviews/learn/quant/tools/

Every simulated number on that page comes from `sims.py`, in this folder. The markets are made up, so you need no prices, and
the random numbers are seeded, so you get the numbers we print. There is no RealTest script here: this page is Python only.

## Set up

Follow sections 1 and 2 of [INSTALL.md](../INSTALL.md): get the whole `cat-reviews` folder, then make the Python environment. `sims.py` alone
isn't enough, because it uses two files from elsewhere in the folder. Then, in PowerShell, go from `cat-reviews` to this folder:

```
cd learn
```

## Run it in Python

`python` here means the one you made with INSTALL.md. In PowerShell type `..\venv\Scripts\python.exe` in its place.

All eight simulations. It takes well under a minute:

```
python sims.py
```

Each line is one section of the page, in order. Names that start with `share` are parts of 1: `share_t2` 0.0223 is 223 strategies in 10,000,
or 1 in 45. Returns and edges are parts of 1 too: 0.0062 is 0.62%. It ends with "Would write learn/numbers.json": nothing was changed. `--live` writes that file.

The "Try it" at the end of each section:

```
python -c "import sims; print(sims.t_value(trades=800))"
python -c "import sims; print(sims.out_of_sample(rules=50))"
python -c "import sims; print(sims.baseline(drift=0))"
python -c "import sims; print(sims.rising_bar(ideas=100))"
python -c "import sims; print(sims.power(trades=436))"
python -c "import sims; print(sims.overlap(hold=1))"
python -c "import sims; print(sims.worst_fills(sd=0.005, gap=0.001, wick=0.001))"
python -c "import sims; print(sims.concentration(lucky=0.10))"
```

What to look at, in the same order: `share_t2` 0.0231, `share_t2_in` 0.719, `share_t2_vs_zero` 0.034, `share_best_t2` 0.8985,
`share_clears` 0.805, `share_naive` 0.046, `edge_worst` 0.0011 and `share_best_1` 0.303.

Change any number in the brackets to run your own. The names you can change are in the first line of each function in `sims.py`.

The two charts. This only says what it would draw; add `--live` to draw them again over ours, in `docs/img/learn`:

```
python charts.py
```
