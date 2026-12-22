# I-064 Gold and silver at the turn of the year

Review: [I-063 Santa Claus rally, "A lead I wasn't looking for: gold"](https://doubler2000.github.io/cat-reviews/reviews/I-063/#a-lead-i-wasnt-looking-for-gold)
· verdict lines set first: [PLAN.md](PLAN.md).

## Data you need (not included)

Our vendors' terms don't allow us to share prices. To re-run this you need your own copy, in
`data/rt/gold_turn_2026-12-08/`. All files are daily, oldest first.

| Folder | Files | Columns used |
|---|---|---|
| `futures/PL/`, `futures/PA/` | one file per contract, `<ROOT><month code><2-digit year>.csv` | `date,close` |
| `etf/` | `<TICKER>_<ISIN>.csv` for GDX and GDXJ; `etfs.csv` (`ticker,isin`) | `date,open,high,low,close,RealClose` |
| `etf/dividends/` | `<ISIN>.csv`, one row per dividend (`type` = `div`), amounts as paid | `type,ex_date,value,currency` |

It also reads gold and silver futures (`GC`, `SI`) and the funds GLD, SLV and SPY from the
[santa_rally](../santa_rally/README.md) study's folder.

## Steps (from this folder)

1. `python run.py` prints the two judged lines, the worst-price result and the split between gold's move and the
   rest; `python run.py --live` also writes `numbers.json`, every window and RealTest's price files
   (`data/rt/gold_turn_out/`).
2. In RealTest: import and test `rt/gold_turn.rts`. Then `python compare.py` checks both list the same 37 gold-miner
   trades (exit 0 = agree). The futures are Python only.

Tests, on made-up data only: `tests/test_gold_turn.py`.
