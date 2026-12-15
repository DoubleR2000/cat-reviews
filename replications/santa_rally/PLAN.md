# I-063 Santa Claus rally: verdict lines, set before the run

Drafted 2026-12-08 from the plan Riccardo approved that day, and widened the same day at his request ("test it on
bond, commodity, FX ... basically all asset classes", "use liquid products", the evolution by decade, tax
differences by country). No result on any judged series below has been computed. **Draft, awaiting his OK.** Once
he OKs it, it is timestamped (`tools\stamp.py stamp`) and committed; the results come in a later commit. Not pushed
before the review is approved.

**What was already looked at (disclosed):** an exploratory run on 29 equity index series (S&P 500, Dow, Nasdaq,
NDX, Russell 2000, TSX, FTSE 100/250, DAX, CAC, Euro Stoxx 50, SMI, IBEX, FTSE MIB, AEX, OMXS30, ATX, BEL20,
Nikkei, TOPIX, Hang Seng, KOSPI, TAIEX, STI, ASX 200, Nifty, Sensex, Ibovespa, NZX 50) found the window strong
outside the US and gone in the US since 2000. Those 29 are **reported, never judged**. No bond, commodity or
currency return over the window has been computed.

**Measured before writing this (read-only, no returns):** volume and history of every candidate.
- **Futures:** all 27 roots below trade at least 18,000 contracts a day (median, 2025 on). Each has 28–67 usable
  years under the contract rule.
- **Country ETFs:** the ETFs for the unseen countries are thin. EDEN and ENOR trade $0.5m a day; THD, UAE, EPHE,
  TUR and EWM trade $2–6m; EZA and EIDO $9–11m. They are dropped as a judged line: nobody would trust a verdict on
  them.

**Why it might work (one reason per mechanism, each with the direction it predicts):**
1. **Tax-loss selling ends, then buyers return.** Investors sell losers before the tax year closes and buy back
   after. Predicts: **equities up**, most where the tax year ends 31 Dec *and* gains are taxed. Nothing in
   Treasuries, currencies or commodities.
2. **Holiday risk appetite.** Thin, optimistic holiday trading and new-year inflows. Predicts: risky assets up
   (equities, commodities, AUD) and havens down (Treasuries, Bund, JPY, CHF).
3. **Year-end dollar funding squeeze.** Banks shrink their balance sheets into 31 Dec, the dollar is scarce, and it
   eases in January. Predicts: **USD up into year-end, down after**. Over Hirsch's window (which straddles the turn),
   the sign is not predicted.
4. **No Treasury supply over the holidays.** Bond prices fall before auctions and recover after (Lou, Yan & Zhang
   2013, *Review of Financial Studies*). The last week of December has almost no auctions. Predicts: **Treasuries
   up**.
5. **Commodity index reweighting** (BCOM, S&P GSCI) happens on the 6th–10th business days of January, after the
   window. Predicts: **nothing inside the window**. A positive commodity result would point to mechanism 2 instead.

The asset-class lines are tested **both ways**, because only mechanism 4 gives one clear sign. Equities are tested
one way (up), as the folklore claims.

**The rule (Yale Hirsch, *Stock Trader's Almanac*, named 1972):** buy at the close of the 6th-last trading day of the
year, and sell at the close of the 2nd trading day of January. Trading days are each market's own.

## Data rules (set before the run)
- **MSCI closed days:** a row whose close equals the previous close exactly is a day the market was shut (MSCI
  publishes a value on local holidays). It is removed before trading days are counted. Measured: 20 of 21 rows on
  25 Dec / 1 Jan are unchanged in the Christmas-closing markets. **Not applied to futures.** There, an unchanged
  settlement is a real trading day (277 of 9,622 window days, 2.9%; most in ZT, grains, cattle and cotton), and
  Barchart has 2 rows on 25 Dec / 1 Jan in 27 roots (ZB, HG), which are explained before the run.
- **Clean start:** `prices.clean_start` with the gap limit raised from 10 to **14 calendar days**, because Indonesia
  (Lebaran, 11–12 days), UAE and Pakistan (Eid, 11 days) close for that long.
- **Futures contract rule (one rule for every window, the baseline's too):** hold the nearest contract whose
  delivery month begins at least 25 calendar days after the window's exit. This keeps the window clear of first
  notice and last trade (e.g. ZS skips January and takes March; CL takes February). It uses the calendar, not volume,
  because Barchart's old bars carry volume 0. Return = the contract's close-to-close change ÷ the entry close (an
  excess return, with no stitching and no roll inside the window). A window that is not wholly inside one contract's
  bars is skipped and counted.
- **ETFs:** total return (`prices.total_return`). For bond ETFs this matters: their December distributions fall
  inside the window. ETFs with no dividends file are not used.

## The measure (all lines)
- **Trade return:** the window's close-to-close return, net of costs. Costs: 0.10% round trip for indices; 0.05% for
  futures (assumed, not measured: a tick plus commission).
- **Baseline:** that series' mean 7-trading-day return per calendar day, over the same years and with the same
  contract rule, × the window's calendar span.
- **Edge per series-year:** trade return minus baseline. **Per year:** the mean over the series in the line that
  year. Correlated series (six currencies against one dollar, five bond contracts) count as one observation a year.
  **t:** one-sample t of the yearly edges.
- **The bar.** I-063 has four judged lines, and each counts as a test. With 6 ideas tested before, the one-sided bar
  is `tools/bar.py 10` → **t ≥ 2.58**. A two-sided line counts twice (`tools/bar.py 20`) → **|t| ≥ 2.81**.

## Line 1, judged: equities, 13 unseen country indices (does the effect exist?)
MSCI local-currency price indices: Morocco, Indonesia, Malaysia, Thailand, UAE, Philippines, Sri Lanka, Denmark,
Hungary, Norway, Pakistan, South Africa and Turkey. Years 1997 → 2025, each index from its clean start. Copy:
`data/rt/santa_2026-12-08/judged/`. **An existence test, not a product:** no liquid instrument tracks most of them.

| Verdict | Line |
|---|---|
| **Tradeable** (the effect exists) | mean yearly edge ≥ +0.50 pp and t ≥ 2.58 |
| **Marginal** | edge > 0, short of that |
| **Avoid** | edge ≤ 0 |
| **Too few trades** | fewer than 20 years with at least 5 countries |

## Lines 2–4, judged: liquid futures, tested both ways
Barchart individual contracts, each window held in one contract. Every year the contract rule allows, up to the
window that closes in January 2026.

| Line | Roots | Edge threshold |
|---|---|---|
| **2. Government bonds** | ZT, ZF, ZN, ZB (US 2/5/10/30-year), GG (Bund) | ±0.20 pp |
| **3. Commodities** | CL, NG, RB, HO, GC, SI, HG, ZC, ZS, ZW, LE, HE, KC, SB, CT | ±0.50 pp |
| **4. Currencies vs USD** | E6, J6, B6, A6, D6, S6 (EUR, JPY, GBP, AUD, CAD, CHF), long the currency | ±0.20 pp |

The thresholds are my judgement, not measured: bond and currency moves are smaller than commodity moves.

| Verdict | Line |
|---|---|
| **Tradeable** | \|mean yearly edge\| ≥ the threshold and \|t\| ≥ 2.81. The direction is the one found (long or short) |
| **Marginal** | \|t\| ≥ 2.0, short of Tradeable |
| **Avoid** | \|t\| < 2.0 |
| **Too few trades** | fewer than 20 years with at least 3 roots |

## Reported, not judged
1. **Sources reproduced first.**
   - The Almanac's S&P 500 table, 1969–2025: every year within 0.1 pp, average 1.2%.
   - danw's RealTest table (forum topic 7060): SPY long, first day on or after 24 Dec → first day on or after
     5 Jan, open → open, 2000-06 → 2025-11. 25 trades, 64% winners, at most one trade's difference.
2. **By decade, the main indices in the US and abroad.** The window's return, its edge, and the share of winning
   years, per decade (1930s → 2020s), for each of the 29 seen indices as far back as its daily data goes:
   - S&P 500, Dow and Nasdaq from the 1930s; Nikkei from the 1950s; DAX and TSX from the 1960s; Hang Seng from 1964.
   - The rest from the 1980s or 1990s.
   - A decade is shown only with at least 8 years in it.
   - Also pooled: US against ex-US, per decade.
3. **Tax: why countries should differ.** One table per seen country, plus the 13 judged ones. It is filled from
   official or tax-authority sources before the run, and each fact carries its reference. The columns:
   - the tax-year end;
   - whether residents pay tax on gains from listed shares;
   - whether losses can offset gains;
   - a wash-sale or bed-and-breakfast rule (US 30 days; UK 30 days since 1998; Canada's superficial-loss rule);
   - any year-end quirk (for example Korea's year-end test for "major shareholder" tax status, or a wealth tax read
     on 1 January).

   The countries are grouped **before any group result is computed**:
   - (a) the tax year ends 31 Dec and gains are taxed;
   - (b) the tax year ends 31 Dec and there is no tax on listed-share gains (e.g. Hong Kong, Singapore, Switzerland for
     private investors; to be confirmed from sources);
   - (c) the tax year ends in another month (UK April, Australia June, India and New Zealand March, South Africa
     February, Pakistan June).

   **Prediction (mechanism 1):** the edge is (a) > (b), and for (c) the rebound moves to the month after that tax
   year closes: Australia in early July, the UK in early-to-mid April. Those other-month windows are measured with
   the same rule. Exploratory, since the 29 are seen, so it is reported, not judged.
4. **Liquid ETFs (total return):** TLT, IEF, LQD, HYG (credit, where tax-loss selling in bonds is plausible), GLD,
   SLV, USO, DBC, UUP, FXE; and SPY, QQQ, IWM, DIA. danw's Dec 24 → Jan 5 window beside Hirsch's.
5. **DX (dollar index future)** beside Line 4's pooled currencies. Bonds against equities in the same years: does the
   bond move have the opposite sign (risk appetite) or the same sign (supply)?
6. **The volatility short:** VIXY (2011) / VXX (2018) short over the window, with no borrow fee and with 5% a year;
   VIX and VSTOXX over the window against the same calendar span elsewhere.
7. **December so far:** the window's return regressed on the return from the last November close to the entry close,
   per market and pooled.
8. **The standard's checks** (`REVIEW_STANDARD.md` steps 6–11):
   - Fills: the worst fill (the entry bar's high, the exit bar's low, where real OHLC exists) and the break-even cost.
   - Buy and hold over the same years, trade statistics, and random 7-day windows.
   - The truncation test, and Python vs RealTest on every trade.

## Not tested here
Single stocks: the tax-loss rebound (I-015) and stock baskets are left for later, by Riccardo's ruling on
2026-12-08 ("strictly on indices and ETFs"). Equity index futures: every liquid one tracks a market already seen.
