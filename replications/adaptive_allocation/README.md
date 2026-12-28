# I-065 Adaptive Asset Allocation (Butler, Philbrick and Gordillo, 2016, Fig 35.7)

Review: https://doubler2000.github.io/cat-reviews/reviews/I-065/ — verdict **Marginal**.

At each month's last close, rank ten funds by their return over 126 trading days and keep the top five. Split the money between them so that
the last 60 days of prices give the lowest swings (*minimum variance*, no short positions, no cap). Trade at the next close.

The month's last day is the last one your files hold before a new month begins. The scripts are for testing, not for live orders.

## Your prices

[INSTALL.md](../../INSTALL.md) sets up Python and RealTest. The RealTest script needs version 2.0.32.8 or later (it uses `#repeat`); we ran it on 2.0.33. It reads your CSV files only: it has
no switch for Yahoo's prices. Either engine works alone, and neither needs our data. This study reads its own
folder, `data/my_funds/`: make it inside `cat-reviews` and put one CSV per fund there. Until you do, Python reads the made-up prices in
`made_up/`, which only check your install. What this study needs beyond the guide:

- **Funds.** The book's ten are VTI, VGK, EWJ, EEM, IEF, TLT, ICF, RWX, DBC and GLD. Any five or more funds work. `funds` in the RealTest script
  must be the number of files. It is ten as shipped. With ten files and `funds: 9`, or seven files and `funds: 10`, it listed no trades and gave no warning.
- **Columns.** Keep `Date` and `Close` and delete the rest.
- **Dividends must be inside `Close`.** The rule compares bond funds with stock funds, and a bond fund's return is mostly its dividends. If your file has an
  `Adj Close` column, put its values in `Close` first.
- **The same trading days in every file.** Python stops and names the fund and the day when one is missing. The RealTest script doesn't check, so run Python once on new files. The files must end on the same day too.
- Only the days all the funds have are used. The first trade comes after 126 of them.

## Run it in Python

From this folder (`python` here means the one you made with INSTALL.md: `..\..\venv\Scripts\python.exe`):

```
python your_prices.py
```

It prints the weights set at the last finished month's end, then the portfolio beside all your funds held equally: growth a year, swings,
Sharpe ratio, worst fall and how much is traded. On the made-up prices it counts 279 finished trades. `--cost` is for buying and selling
together, in percent (0.05 as shipped, 0.025 each way). `--from 2015-01-01` starts the summary there. The book's own prices end in 2014, so judge the rule on
the years after. `--help` lists the options.

## Run it in RealTest

Your prices go in `data/my_funds/` first. To try it on the made-up prices instead, delete the two slashes at the start of the script's second line, and put them back for
your own. Then open this script, Import, and Test:

```
rt/your_prices.rts
```

Or run this in PowerShell from the `cat-reviews` folder (INSTALL.md, section 3, explains it):
`& "$env:SystemDrive\RealTest\RealTest.exe" -import -test "$PWD\replications\adaptive_allocation\rt\your_prices.rts" | Out-Null`

If it says `CSV DataPath does not exist`, the folder `data/my_funds/` isn't there yet. If it says `No files with .csv extension were found`, that folder is empty: put your ten files in it (INSTALL.md names another folder for this message; here it is this one). On the made-up prices it lists the same 279 trades and 2 more that were still open and are closed on the last day, marked "end of test". It saves them in `your_prices_trades.csv` beside it.

The list has no costs. The script sells every fund and buys it again each month so that each takes its new weight, and a commission would be charged on all of it. In a
real account only the change trades. We did the costs, and the comparison with holding everything, in Python.

## Do both engines agree?

After the RealTest run, this checks every trade, again from this folder:

```
..\..\venv\Scripts\python.exe your_prices.py --compare rt\your_prices_trades.csv
```

On the made-up prices, add `made_up` before `--compare`. It says `Python and RealTest: AGREE`, or `DISAGREE` with the trades that differ. It checks the fund, both days, the return and the
weight. The script buys whole shares, so a weight may be off by about one share. Weights under 0.05% are left out of Python's list; RealTest may buy a few shares of them.
A trade still open on the last day doesn't count.

## The C program (you don't need it)

We first said RealTest's own script couldn't work out these weights. We were wrong: `rt/your_prices.rts` does. The C program we wrote because of that mistake is still here, in `rt_c/`, for
anyone who wants to see how one plugs into RealTest. It makes the same trades. RealTest's maker says this feature is for experienced programmers: a faulty C program can crash RealTest.

1. **Get Microsoft's C compiler.** Install Visual Studio Community or Build Tools from visualstudio.microsoft.com, and in its installer tick **Desktop development with C++**.
   Community is the first download on that page; Build Tools is under All Downloads, Tools for Visual Studio. We used Build Tools 2026.
2. **Build it.** In PowerShell, from this folder:

   `.\rt_c\build.cmd`

   If RealTest isn't in its usual place, name its folder: `.\rt_c\build.cmd "D:\My RealTest"`. The build ends with `Built rtdll.dll`.
3. **Give it to RealTest.** Close RealTest first. It loads one file called `rtdll.dll`, so if you already have your own there, keep a copy of it.

   `Copy-Item rt_c\rtdll.dll "$env:SystemDrive\RealTest"`

   If you once changed `UserDllPath` in `realtest.ini`, copy it to that folder instead.
4. **Run it.** Open `rt_c/your_prices_c.rts`, Import, and Test. Or in PowerShell, still from this folder:

   `& "$env:SystemDrive\RealTest\RealTest.exe" -import -test "$PWD\rt_c\your_prices_c.rts" | Out-Null`

   It reads the same price files as the plain script. To try it on the made-up prices, delete the two slashes at the start of this script's own second line. With another number of files, change `funds` and the 10 in `#repeat i from 1 to 10`. Change only one, and ours listed no trades.
5. **Check it.** From this folder again. On the made-up prices this says `AGREE on 279 trades`:

   `..\..\venv\Scripts\python.exe your_prices.py made_up --compare rt_c\your_prices_c_trades.csv`

   For your own prices, put the two slashes back, Import and Test again, and leave out `made_up`.

If RealTest says `rtdll.dll could not be loaded or has no DllDataCalc function`, step 3 didn't happen, or the file went to another folder. To undo it all, delete `rtdll.dll` from RealTest's folder, and `adaptive_allocation_c.rtd` from its `Data` folder.

On our own series, from `rt_c/`: `python check_rt.py` tries the C program without RealTest on ten settings. `python rt_export.py --live`, then `aaa.rts` in RealTest, then `python compare_rt.py`
repeats the run we first published. Make the folder `data/rt/aaa_out/` first.

The rest of this page repeats our own study, which needs the series below. The `data/` paths start from the `cat-reviews` folder; make the folders yourself.

## Data you need (not included)

In `data/rt/aaa_2026-12-09/`, for each fund in `markets.csv` (the book's ten) and `wider.csv` (all 35, for `robustness.py` only):

- `<ticker>_<isin>.csv`, daily, with columns named exactly `date,open,high,low,close,volume,RealClose`. The prices are adjusted for splits and not for dividends.
  `RealClose` is the close as traded, before any split adjustment.
- `dividends/<isin>.csv`: one row per dividend, with columns `ex_date,value,currency`. The value is the cash paid per share as traded, on the day the share goes without it.
  Other columns are ignored.

In `data/rt/aaa_proxies_2026-12-10/`, for the years before the funds existed (`reproduce_1995.py`, and `scrutiny.py` for the Treasury bill rate):

- Yahoo's chart answers for VTSMX, VEURX, VPACX, VEIEX, VFITX, VUSTX, CSRSX and ^IRX, as JSON. The file names are in `proxies.py` (`YAHOO` and `BILLS`).
- `BCOMTR.csv` and `BCOMGCTR.csv`: the Bloomberg commodity and gold total-return indices.

Our prices end on 8 December 2026 and the judged months on 30 November. Another vendor's numbers will differ slightly.

## Steps (from this folder; `python` is the one in `venv`)

Each script prints its results. Those marked `--live` write their file only when you add it.

1. `python insample.py`: the book's years only, before the judged run.
2. `python run.py --live`: the verdict and the main tables (`numbers.json`), and `docs/files/I-065/` (weights, trades, daily returns).
3. `python scrutiny.py --live`: how far the gap can be trusted (`scrutiny.json`).
4. `python robustness.py --live`: 480 settings and 1,000 random lists of funds (`robustness.json`). This one is slow.
5. `python luck.py --live`: the momentum pick against 1,000 random picks (`luck.json`).
6. `python tax.py --live`: US tax on the gains (`tax.json`).
7. `python proxies.py` and `python reproduce_1995.py --live`: the book's table from 1995 (`reproduce_1995.json`).
8. `python charts.py --live`: the charts. `python page_figures.py` checks most of the page's figures against these files, and names the ones it can't.
9. `python trades_page.py --live` writes the page of trades.
10. `python settle.py`: how the RealTest script's weights settle, round by round.

For RealTest on our own series, we put each fund's closes with the dividends added back in `data/my_funds/` and ran `rt/your_prices.rts`.

Files: `your_prices.py` and `rt/your_prices.rts` (your prices), `rules.py` (the rule), `rt_c/` (the C program), `data.py` (reading our series), `PLAN.md` (the verdict lines, written before the run).
