# I-063 Santa Claus rally: the sectors

Review: [I-063 Santa Claus rally, "Which sectors carry it?"](https://doubler2000.github.io/cat-reviews/reviews/I-063/#which-sectors-carry-it)
· verdict lines set first: [PLAN.md](PLAN.md).

## Your prices

Put them in `data/my_prices/`, one CSV per market, with at least `Date` and `Close`. Until you do, both engines read the
made-up prices there, which only check your install. When you add yours, move the MADE_UP file out: RealTest would trade it too. This study's
markets are XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV and XLY. The scripts run whatever is in the folder, so take any other file out: on another market you get that market's
window, not this study. [INSTALL.md](../../INSTALL.md) sets up Python and
RealTest. Either engine works alone, and neither needs our data.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe` from this folder):

```
python ../santa_rally/your_prices.py
```

Add `--help` for the options.

## Run it in RealTest

Open this script, then Import and Test (its notes say how to use Yahoo's prices instead of files):

```
rt/your_prices.rts
```

## Do both engines agree?

After the RealTest run, `python ../santa_rally/your_prices.py --compare rt/your_prices_trades.csv` checks every trade and
ends `Python and RealTest: AGREE`. RealTest's own percentages are after costs, Python's Return column is before.
Close `rt/your_prices_trades.csv` before you run RealTest again: while another program held it open, the old list stayed (our test).

The rule is the one in [santa_rally](../santa_rally/README.md), here for XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY. Your results will differ from ours where your markets, years or prices differ, and
because these scripts charge 0.10% a round trip where this study used 0.05% (`--cost` in Python, `costSide` in RealTest's
`santa_rally` script, which changes it for all three studies). These two scripts run the window on
each fund. They don't rank the sectors or work out the three judged spreads; only `run.py` does, on our data layout.

The rest of this page repeats our own study, which needs every series below.

## Data you need for our study (not included)

Our vendors' terms don't allow us to share prices. To re-run this you need your own copy, in
`data/rt/santa_sectors_2026-12-08/`. All files are daily, oldest first.

| Folder | Files | Columns used |
|---|---|---|
| `etf/` | `<TICKER>_<ISIN>.csv` for the eleven Select Sector SPDRs (XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY) and nine European funds (EWU, ISF, EWG, FEZ, EXW1, VGK, EZU, EXSA, IMEU); `etfs.csv` (`ticker,isin`) | `date,open,high,low,close,RealClose` |
| `etf/dividends/` | `<ISIN>.csv`, one row per dividend (`type` = `div`), amounts as paid and in the same unit as the fund's price (pence if the price is in pence); a fund that pays none still needs a file with the header line | `type,ex_date,value,currency` |
| `stoxx/` | `<CODE>.csv`, the 19 STOXX Europe 600 supersector net-return indices (codes in `run.py`) and `SXXR` | `date,close` |

It also reads the FTSE 100, DAX and Euro Stoxx 50 from the [santa_rally](../santa_rally/README.md) study's `seen/`
folder.

## Steps (from this folder)

1. `python run.py` prints the three judged lines and every sector; `python run.py --live` also writes `numbers.json`,
   every window and RealTest's price files (`data/rt/santa_sectors_out/`).
2. In RealTest: import and test `rt/santa_sectors.rts`. Then `python compare.py` checks both list the same 243 trades
   (exit 0 = agree). We ran the STOXX indices in Python; there is no RealTest script for them.

Tests, on made-up data only: `tests/test_santa_sectors.py`.
