# I-063 Santa Claus rally: every asset class (2026-12-08)

**Limits**
- **Not independent evidence** (`evidence.py independence`): the 24 seen indices outside the US give +1.43 pp a year
  (t 4.40) over the same years, correlation 0.81 with the 13 judged ones. Beyond what they share, the 13 add +0.32 pp
  (t 1.22).
- **Power** (`evidence.py power`): the bond, commodity and currency lines could detect 0.43, 1.02 and 0.51 pp against
  the 0.20, 0.50 and 0.20 asked for. Their Avoid means the data can't tell.
- **The clean-start rule** dropped 17 of the UAE's 21 windows and 12 of Pakistan's 29 (`evidence.py cleaning`). With
  them back: +1.43 pp, t 4.79.
- **The tax groups** place each country by its 2025-26 rules for all 29 years.

Verdict lines: `PLAN.md`, timestamped before any judged result (`PLAN.md.ots`, OpenTimestamps).
Rule (Hirsch, 1972): buy at the close of the 6th-last trading day of the year, sell at the close of the 2nd
trading day of January. Edge = the window's return after costs minus a normal 7-trading-day return of the same
calendar span; pooled to one figure per year; t across years.

**Sources reproduced first** (`reproduce.py`, exit 0):
- **The Almanac's S&P 500 table:** all 57 years 1969–2025 match to its printed decimal, average 1.21% (theirs 1.2%).
- **danw's SPY Dec 24 → Jan 5 open → open:** 25 trades. Net of 0.10% round trip we get 64% winners and 0.61% a year;
  his figures are 64% and 0.62%. Before costs it is 72%: two trades gain under 0.04% (2020, 2024).

## Verdicts (`run.py`; Python and RealTest agree on all 340 equity trades, `compare.py` exit 0)

| Line | Markets | Years | Mean yearly edge | t | Verdict |
|---|---|---|---|---|---|
| 1. Equities | 13 MSCI countries not looked at before | 1997–2025 | **+1.51 pp** | **+4.51** | **Tradeable** (the effect exists; not a product) |
| 2. Government bonds | ZT, ZF, ZN, ZB, Bund futures | 1988–2025 | −0.18 pp | −1.48 | Avoid |
| 3. Commodities | 15 futures | 1959–2025 | +0.45 pp | +1.62 | Avoid |
| 4. Currencies vs USD | EUR, JPY, GBP, AUD, CAD, CHF futures | 1972–2025 | +0.18 pp | +1.32 | Avoid |

Bar: t ≥ 2.58 one-sided for equities, |t| ≥ 2.81 for the two-sided futures lines (four judged lines, idea #7).
Line 1 counts 11 of 13 countries positive; Morocco (−0.9 pp) and UAE (4 years) are the exceptions.

**Line 1 under attack** (`reports.py attacks`):
- **Any one country dropped:** t 4.1–4.8.
- **Turkey's 1999 window removed** (+29.6%, during the IMF-deal rally): t 4.3.
- **The same window slid to 228 other points in the year:** none reaches t 4.51; the best is 3.45. The signal peaks
  on Hirsch's days and is gone 4 days either side.
- **Weak spot, it is fading:** 1997–2010 gives +2.36 pp (t 4.5); 2011–2025 gives +0.72 pp (t 2.3, below the bar).

**Independent re-run (2026-12-08): AGREE.**
- **Own code from the raw files, without our rules:** the same +1.51 pp, t 4.51.
- **Other reasonable choices all stay Tradeable:**
  - no span scaling: +1.60, t 4.74;
  - median baseline: +1.58, t 4.68;
  - closed-day rule switched off: +1.01, t 4.07;
  - 0.5% cost: +1.11, t 3.32.
- **Split at 2010:** 2010–2025 gives +0.78 pp, t 2.61. Split at 2011 it is +0.72, t 2.3, so the recent half sits
  right at the bar.
- **Not checked:** whether MSCI's date stamps line up with each market's local close.

## By decade, the main indices (`reports.py decades`, reported: these 29 were seen before)

| Pooled edge, pp | 1950s | 1960s | 1970s | 1980s | 1990s | 2000s | 2010s | 2020–25 |
|---|---|---|---|---|---|---|---|---|
| US (S&P, Dow, Nasdaq, NDX, R2000) | +1.62 | +0.74 | +2.66 | +1.09 | +0.79 | +1.48 | **−0.29** | **−0.30** |
| Outside the US (24 indices) | +1.10 | +1.49 | +1.76 | +1.26 | +1.55 | +2.22 | +0.44 | **+1.13** (t 2.4) |

The US edge was positive every decade from the 1920s to the 2000s and has been negative since 2010. Outside the US
it shrank in the 2010s and came back in 2020–25: Hang Seng +2.7, Nifty +2.1, Sensex +1.9, SMI +1.5, FTSE 250 +1.4.
The Nasdaq 100 was up in only 1 of the 6 years since 2020.

## Why: what each asset class and each country rules out (reported, not judged)
- **Tax-loss selling does not explain it across countries** (`reports.py taxes`, 34 countries, one index each,
  1997–2025):
  - (a) tax year ends 31 Dec, gains taxed: +1.33 pp (t 3.6).
  - (b) no tax on listed-share gains: +1.45 pp (t 4.2). Switzerland, Hong Kong, Singapore, Turkey since 2006,
    Indonesia, Thailand, and others.
  - (c) tax year ends in another month: +1.54 pp (t 5.8).
  - At their own tax-year ends the (c) countries show little: UK +0.8, Australia +0.3, India +0.8, Pakistan +1.1,
    South Africa −0.6, none with t above 1.6.
- **Germany's** edge fell from +2.8 pp (1997–2008) to +0.2 (2009–2025) after shares lost their 1-year tax
  exemption. Every European index faded after 2010 too, so this does not single out tax.
- **It is not the turn of every month** (`reports.py month_turns`): the same window at the other eleven month
  ends averages +0.16 pp (highest t: March, +0.83 pp, t 2.1; largest edge: October, +0.99 pp, t 1.6); December gives +1.42 pp (t 4.45).
- **Asset classes:** the risky ones lean up but do not pass, while havens are flat or down:
  - Up: commodities (RBOB +2.5, crude +1.7, silver +1.5, gold +0.9, copper +0.8; natural gas −2.8), the AUD +0.65
    and sterling +0.30.
  - Flat or down: the yen and Swiss franc about 0, the Bund and 30-year Treasury about −0.3.

  That pattern fits holiday or new-year risk appetite. It fits neither Treasury supply (that predicts bonds up)
  nor a year-end dollar effect, which shows in neither direction.

What is left after these tests: a calendar-year-end effect on equities worldwide, strongest in smaller and emerging
markets, not tied to local tax law. The candidates still standing are flows that follow the calendar year
everywhere: fund year-end reporting, new-year inflows, holiday trading. None is tested here.

## Liquid ETFs, the dollar, volatility, December so far (`mechanisms.py`, reported, not judged)
**ETFs**, total return, 0.05% round trip, Hirsch's window:
- **US equity ETFs:** nothing. SPY +0.36 pp (t 0.9), QQQ +0.51 (0.9), IWM +0.29 (0.5), DIA +0.23 (0.6), each from
  launch to 2025. danw's Dec 24 → Jan 5 window is weaker still (SPY +0.03, IWM −0.37).
- **Bonds and the dollar:** flat. TLT −0.25, IEF +0.02, LQD +0.12, UUP −0.07, FXE −0.16. HYG +0.41 (t 1.0) is the
  only bond fund leaning up; credit is where tax selling is plausible.
- **Gold and silver stand out:** GLD +1.58 pp (t 3.1, 86% up, 2004–25) and SLV +2.54 (t 3.0). They survive the worst
  fill (+1.0 / +1.2%).
  - The futures agree since 2004 (GC +1.80, t 3.7; SI +2.65, t 3.0), but not before: GC 1975–2003 +0.15 (t 0.2).
  - It starts when GLD launched. These are 2 of 28 ETF rows, read after looking: a lead for its own pre-set test,
    not a finding.
- **USO** +1.68 (t 0.95) and **DBC** +1.12 (t 1.3) are noisy.

**Dollar index future (DX):** −0.11 pp (t −0.6), 1985–2025. It moves as the mirror of Line 4's six currencies
(correlation −0.91), so there is no year-end dollar effect over this window.

**Bonds against equities:**
- Correlation of the window's edge with the S&P 500's: −0.08 (49 years); with Line 1's: −0.21.
- Bonds are a little weaker when equities fall: −0.46 pp in down years, −0.09 in up years.
- Too weak to call.

**Volatility:**
- **The VIXY (2011–17) / VXX (2018–25) short gains +1.8% over the window** (60% of years, 2011–25), but a short over any normal week of
  the same span gains more: edge −0.31 pp with no borrow fee, −0.48 at 5% a year.
  - danw's VXX short profits from VXX's steady decay, not from Santa.
- **VIX and VSTOXX rise over the window:** log +5.2% (t 2.4) and +6.7% (t 3.4).
  - That fits the known holiday pattern in implied volatility: it sags into Christmas and resets in January.
  - So it is not a sign of rising fear.

**December so far** (the last November close → the entry close) **does not predict the window.**
- Slope per year across markets, mean and t across years: 13 judged markets +0.03 (t 0.5); 29 seen indices
  +0.01 (t 0.2).
- If anything a strong December is followed by a slightly stronger window (judged: +2.00 pp after > +2%,
  +1.22 pp after < −2%). There is no rebound after a weak December.

## The standard's checks on Line 1 (`standard.py`, exit 0)
- **Fills:**
  - In and out one day later: +1.95% a trade net, against +1.88% on Hirsch's days.
  - Break-even extra cost: 0.74% a side.
  - Worst fill: not possible, since MSCI prints closes only.
- **Against buy and hold**, 13 countries × 1/13, 1997 → Jan 2026, local currency, price only:

| | CAGR | Vol | Sharpe | Max DD | Calmar | Time invested |
|---|---|---|---|---|---|---|
| Santa window | 1.6% | 1.5% | 1.09 | −2.5% | 0.67 | 2.4% |
| Buy and hold | 8.8% | 10.8% | 0.80 | −44.7% | 0.20 | 86% |
| Hold scaled to 2.4% invested | 0.3% | 0.3% | 0.80 | −1.6% | 0.16 | 2.4% |

- **Trades:**
  - 340 trades, 245 winners (72%), average +1.84% net, profit factor 3.9.
  - Best +29.6% (Turkey 1999), worst −12.5% (Morocco 2008).
  - Longest losing run: 5.
- **Signal or exit:** the window slid to 228 other places in the year never reaches the turn's t (`reports.py
  attacks`).
- **Truncation:** 556 windows before cuts at mid-2005, 2015 and 2020 are unchanged when later bars are removed.
  A rule made to peek at the last bar fails it (35 market-cuts differ).

## Still open
- **RealTest covers Line 1 only.** The futures lines (each window held in one contract) are Python only.
- **Tax facts not checked against a source:** Spain's 2-month rule, Japan having no wash-sale rule, the UK 30-day
  rule since 1998, Australia's TR 2008/1, US s1091, and the tax-year ends of Hong Kong, New Zealand and Sri Lanka
  (`tax.csv`). The rest cite PwC Worldwide Tax Summaries or the source named per row.
- **Belgium's** new 10% tax starts in 2026, so all our years count it as untaxed.
- **Korea:** only large holders pay, and their status is tested at year-end.

## Data
- **MSCI country indices:** local-currency price indices, copied 2026-12-08 (`data/rt/santa_2026-12-08/judged`,
  sha256 in PROVENANCE.txt). Closed days, printed by MSCI as an unchanged close, are removed.
- **Futures:** Barchart individual contracts (`.../futures`, sha256 per file). Each window is held in the nearest
  contract delivering at least 25 days after the exit.
- **Equity indices:** our daily index files.

Not in the repo; see PROVENANCE.

Reproduce:
1. `reproduce.py`, then `run.py --live`.
2. `reports.py`.
3. RealTest `-import -test rt/santa.rts`.
4. `compare.py`.
