# I-063 Santa Claus rally: the sectors

Review: [I-063 Santa Claus rally, "Which sectors carry it?"](https://doubler2000.github.io/cat-reviews/reviews/I-063/#which-sectors-carry-it)
· verdict lines set first: [PLAN.md](PLAN.md).

## Data you need (not included)

Our vendors' terms don't allow us to share prices. To re-run this you need your own copy, in
`data/rt/santa_sectors_2026-12-08/`. All files are daily, oldest first.

| Folder | Files | Columns used |
|---|---|---|
| `etf/` | `<TICKER>_<ISIN>.csv` for the eleven Select Sector SPDRs (XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY) and nine European funds (EWU, ISF, EWG, FEZ, EXW1, VGK, EZU, EXSA, IMEU); `etfs.csv` (`ticker,isin`) | `date,open,high,low,close,RealClose` |
| `etf/dividends/` | `<ISIN>.csv`, one row per dividend (`type` = `div`), amounts as paid | `type,ex_date,value,currency` |
| `stoxx/` | `<CODE>.csv`, the 19 STOXX Europe 600 supersector net-return indices (codes in `run.py`) and `SXXR` | `date,close` |

It also reads the FTSE 100, DAX and Euro Stoxx 50 from the [santa_rally](../santa_rally/README.md) study's `seen/`
folder.

## Steps (from this folder)

1. `python run.py` prints the three judged lines and every sector; `python run.py --live` also writes `numbers.json`,
   every window and RealTest's price files (`data/rt/santa_sectors_out/`).
2. In RealTest: import and test `rt/santa_sectors.rts`. Then `python compare.py` checks both list the same 243 trades
   (exit 0 = agree). The STOXX indices are Python only.

Tests, on made-up data only: `tests/test_santa_sectors.py`.
