# Replication package: "A Century of Profitable Industry Trends" (SSRN 4857230) in Python and RealTest

This reproduces the forum post's numbers. Keep the folder layout as it is: the scripts find the data, and each other, by relative paths.

```
data/french/2026-10-27/        <- put the two French zips here (not included)
replications/century_industry_trends/
    french.py rules.py backtest.py stats.py   the reference backtest (returns level)
    run.py            Table 1, ours vs the paper
    rt_export.py      French returns -> RealTest CSVs (data/rt/century_2026-10-27/)
    compare.py        RealTest vs Python: indicators, trades, statistics
    forum_charts.py   every number and chart in the post
    rt/century.rts         the rules in RealTest, 1926-07 -> 2024-03-28
    rt/century_latest.rts  same, to the last date in the file
    rt/century_charts.rts  RealTest's own trade charts
tests/                22 tests on synthetic data (they refuse to read real data)
```

## Data (Kenneth French Data Library, free download)

| File | URL | sha256 of the copy used (dated 2026-10-27, CRSP 202609) |
|---|---|---|
| `48_Industry_Portfolios_daily_CSV.zip` | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/48_Industry_Portfolios_daily_CSV.zip | `4d6a301b02714307ae577f219091b89c9bdcbb62a0549ac0aefe262b08d09054` |
| `F-F_Research_Data_Factors_daily_CSV.zip` | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip | `96c23b88e651cbfff3740a53f8225e59ee39893371e96385a1d8125ec2cd9c89` |

French revises these files, and a later download will have a different checksum. The numbers will then differ slightly (the market series alone moved 0.38 pp a year between the paper's vintage and this one). Put whichever vintage you have in `data/french/2026-10-27/`, or change `DATA` in `french.py`.

## Steps (from this folder)

1. Python 3.11 with `numpy`, `matplotlib` and `pytest`:
   `python -m pytest tests -q`
   This should print `22 passed`.
2. Print Table 1, ours vs the paper. With this vintage: IRR 18.5%, vol 12.3%, Sharpe 1.38, MDD 29.8%, beta 0.46.
   `python replications/century_industry_trends/run.py`
3. Write the RealTest data:
   `python replications/century_industry_trends/rt_export.py --live`
   Without `--live` it only says what it would write.
4. Run RealTest (tested on 2.0.32). Use the full path to each script:
   `RealTest.exe -import -test <full path>/replications/century_industry_trends/rt/century.rts`
   `RealTest.exe -test <full path>/replications/century_industry_trends/rt/century_latest.rts`
   The paths inside the scripts are `?scriptpath?`-relative. Outputs go to `data/rt/century_out/` and `data/rt/century_latest_out/`. The import writes `century_ff48.rtd` to RealTest's data folder.
5. Compare the two engines:
   `python replications/century_industry_trends/compare.py`
6. Print every number in the post and draw its charts:
   `python replications/century_industry_trends/forum_charts.py --live`

## Conventions worth knowing before you change anything

- Each industry is a total-return index from 1,000 with open = high = low = close. A day with no firms has no bar.
- `TBILL.csv` is not simply rate × 252. RealTest credits day t with the previous bar's annual rate × calendar days / 365.25, and skips a 0 rate. So each row carries the next day's French rate per calendar day, floored at 1e-6. Interest then equals French's daily T-bill exactly.
- The RealTest scripts have no 200% cap; the Python reference has it, switchable with `rules.Options(max_leverage=None)`.
