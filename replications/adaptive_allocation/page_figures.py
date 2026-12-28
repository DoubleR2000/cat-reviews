"""Standard 16: the figures on docs/reviews/I-065.md, rebuilt from the results files beside this script.

    C:\\Python311\\python.exe page_figures.py     # prints each figure that is missing from the page; writes nothing

Each line below is a piece of the page's text with its figures filled in from the results. A figure typed wrong on
the page makes its piece missing, and the script exits 1. Figures from the book itself or from PLAN.md's power line
are listed at the end and are not checked here.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import settle  # noqa: E402

HERE = Path(__file__).resolve().parent
PAGE = HERE.parents[1] / "docs" / "reviews" / "I-065.md"
BOOK_YEARS, AFTER = "2007-06 to 2014 (book years)", "2015 to 2026-11 (after the book)"


def pct(x, d=1, sign=False):
    return (f"{x:+.{d}%}" if sign else f"{x:.{d}%}").replace("-", "−")


def num(x, d=2):
    return f"{x:.{d}f}".replace("-", "−")


def pieces(n, r, bills):
    j, per, lad, simple, wk, costs = n["judged"], n["periods"], n["ladder"], n["simple"], n["weekly"], n["costs"]
    ours = lambda step, p: lad[step]["ours"][p]
    book = lambda step: lad[step]["book"][BOOK_YEARS]
    out = [
        f"by **{pct(j['edge_year'], 2, True)} a year**", f"{pct(j['edge_year'], 2, True)} a year**, t {num(j['t'])}, against a bar of {j['bar']}",
        f"scaled down to {j['ratio']} of their size",
        f"after 2014 ({num(j['at_realised_ratio']['ratio'], 3)}), the gap is **{pct(j['at_realised_ratio']['edge_year'], 2, True)} a year,",
        f"t {num(j['at_realised_ratio']['t'])}**", f"Above {num(j['at_realised_ratio']['break_even_ratio'], 3)} it is negative",
        f"in which the gap was largest, of the {j['months']}, and it is {pct(n['best_months']['without_best_5']['edge_year'], 2, True)} a year",
        f"a 60/40 mix of US stocks and Treasuries {pct(simple['60% VTI / 40% IEF, monthly']['cagr'])} and US stocks alone {pct(lad['US stocks (VTI)']['ours'][AFTER]['cagr'])}",
        f"our rebuild grows at **{pct(book('35.7 top 5, minimum variance')['cagr'])} a year**",
        f"Equal weight grows at {pct(book('35.2 equal weight')['cagr'])} against",
        f"give {pct(ours('35.7 top 5, minimum variance', BOOK_YEARS)['cagr'])} a year, swings of "
        f"{pct(ours('35.7 top 5, minimum variance', BOOK_YEARS)['vol'])} a year",
        f"and a Sharpe ratio of {num(ours('35.7 top 5, minimum variance', BOOK_YEARS)['sharpe'])}. Equal weight",
        f"over the same years earned\n{num(per[BOOK_YEARS]['ew']['sharpe'])}.",
    ]
    m = n["month_end"]
    out += [f"the portfolio grew\n**{pct(per[AFTER]['aaa']['cagr'])} a year**. The ten funds held equally grew **{pct(per[AFTER]['ew']['cagr'])}**",
            f"returned {pct(j['not_scaled']['edge_year'], 2)} a year more than equal weight (t {num(j['not_scaled']['t'])})",
            f"is {pct(m[AFTER]['aaa']['max_dd'])} on that measure",
            f"In {n['holdings']['months_one_fund_70pct_or_more']} of the {j['months']} months one fund was 70% or more of the portfolio, and the typical largest holding was "
            f"{pct(n['holdings']['median_largest'], 0)}"]
    if n["holdings"]["largest_ever"] != {"signal": "2009-12-31", "weight": 1.0}:
        out.append("THE LARGEST HOLDING IS NOT 100% IN JANUARY 2010")
    for p in per:
        a, e, g = per[p]["aaa"], per[p]["ew"], per[p]["edge"]
        out.append(f"{pct(e['cagr'])}, {num(e['sharpe'])} | {pct(g['edge_year'], 2, True)} | {num(g['t'])} |")
        out.append(f"{pct(a['cagr'])}" + (" a year" if p == BOOK_YEARS else "") + f", {'Sharpe ' if p == BOOK_YEARS else ''}{num(a['sharpe'])} |")
    aaa = simple["35.7 (the book's portfolio)"]
    out += [
        f"The worst after 2014 was **{pct(aaa['max_dd'])}**", f"nowhere to hide: {pct(n['yearly']['aaa']['2022'])} in 2022",
        f"against {pct(n['yearly']['ew']['2022'])} for equal weight",
        f"fell from {pct(per[BOOK_YEARS]['edge']['edge_year'], 2)} a year on the book's years to {pct(j['edge_year'], 2)} after",
        f"about **{costs['orders_a_year']:.0f} orders a year**", f"about **{costs['turnover_a_year']:.0f} times the portfolio a year**",
        f"turns over {simple['equal weight, every 1 month']['turnover_a_year']:.1f} times",
        f"At about {pct(2 * costs['break_even_cost_side'], 2)} to buy and sell the gap is gone",
        f"(as the book trades, but with our costs) | {pct(costs['signal_close_fill']['cagr'])} | {pct(costs['signal_close_fill']['edge_year'], 2, True)} | {num(costs['signal_close_fill']['t'])} |",
        *[f"| {label} after the signal | {pct(costs[k]['cagr'])} | {pct(costs[k]['edge_year'], 2, True)} | {num(costs[k]['t'])} |"
          for k, label in (("two_closes_later", "Two closes"), ("three_closes_later", "Three closes"))],
        f"moves the gap by up to {pct(costs['signal_close_fill']['edge_year'] - j['edge_year'], 2)} a year",
        f"| Next open | {pct(costs['next_open_fill']['cagr'])} | {pct(costs['next_open_fill']['edge_year'], 2, True)} | {num(costs['next_open_fill']['t'])} |",
        f"| Next close (judged) | {pct(aaa['cagr'])} | {pct(j['edge_year'], 2, True)} | {num(j['t'])} |",
        f"low | {pct(costs['worst_fill']['cagr'])} | {pct(costs['worst_fill']['edge_year'], 2)} | {num(costs['worst_fill']['t'])} |",
        f"the gap would be {pct(costs['half_way_to_worst_fill']['edge_year'], 2, True)} a year",
        f"At worst fills the after-2014 gap is {pct(costs['worst_fill']['edge_year'], 2)} a year",
    ]
    for c, label in (("0.0", "None"), ("0.00025", "0.05% (this page)"), ("0.0005", "0.10%"), ("0.001", "0.20% (the plan)"), ("0.0025", "0.50%")):
        v = costs["by_cost"][c]
        out.append(f"| {label} | {pct(v['edge_year'], 2, True)} | {num(v['t'])} |")
    for key, label in (("equal weight, every 1 month", "rebalanced every month"), ("equal weight, every 3 months", "every 3 months"),
                       ("equal weight, every 6 months", "every 6 months"), ("equal weight, every 12 months", "every 12 months"),
                       ("60% VTI / 40% IEF, monthly", "(IEF), monthly"), ("35.7 (the book's portfolio)", "The book's portfolio")):
        s = simple[key]
        out.append(f"{label} | {pct(s['cagr'])} | {num(s['sharpe'])} | {pct(s['max_dd'])} | {s['turnover_a_year']:.1f} times |")
    for step, label in (("US stocks (VTI)", "US stocks only (VTI)"), ("35.2 equal weight", "All ten, equal weight"),
                        ("35.3 each fund 1% a day", "All ten, each sized to swing about 1% a day"),
                        ("35.4 minimum variance", "All ten, minimum variance"), ("35.5 top 5, equal", "Top five, equal weight"),
                        ("35.6 top 5, 1% a day each", "Top five, each sized to swing about 1% a day"),
                        ("35.7 top 5, minimum variance", "Top five, minimum variance (the book's portfolio)")):
        out.append(f"{label} | {num(ours(step, BOOK_YEARS)['sharpe'])} | {num(ours(step, AFTER)['sharpe'])} | "
                   f"{pct(ours(step, AFTER)['cagr'])} | {num(bills[step])} |")
    out += [f"held on average **{n['holdings']['mean_funds_over_2pct']:.1f} funds**",
            f"in **{round(n['holdings']['share_months_3_or_fewer'] * j['months'])} of {j['months']} months**"]
    for key, label in (("35.7 monthly", "Monthly (the book's portfolio)"), ("35.7 weekly", "Weekly"),
                       ("35.7 weekly, 8% volatility cap", "Weekly, swings capped at 8%"),
                       ("35.7 monthly, 8% volatility cap", "Monthly, swings capped at 8%")):
        w = wk[key]
        out.append(f"{label} | {num(w['book_years']['sharpe'])} | {pct(w['after']['cagr'])} | {num(w['after']['sharpe'])} | "
                   f"{w['turnover_a_year']:.1f} times |")
    g, u = r["grid"], r["universes"]
    med = g["median_after_by"]
    out += [
        f"That is {g['runs']} versions", f"between the two periods is **{num(g['rank_correlation_book_vs_after'])}**",
        f"better than **{g['counts']['book_point_beats']['book']} of the {g['runs']}** on its years and better than "
        f"**{g['counts']['book_point_beats']['after']}** afterwards",
        f"had a Sharpe of {num(g['best_in_book_years']['book'])} then and {num(g['best_in_book_years']['after'])} afterwards",
        f"**{g['counts']['best_book_beats_after']}** of the {g['runs']}",
        f"(median Sharpe {num(med['mom']['189'])} against {num(med['mom']['21'])} and {num(med['mom']['63'])})",
        f"({num(min(med['top'][k] for k in '4567'))}–{num(max(med['top'][k] for k in '4567'))} against "
        f"{num(min(med['top'][k] for k in '23'))}–{num(max(med['top'][k] for k in '23'))})",
        f"We drew {u['draws']:,} random lists of ten from {len(u['pool'])} US-listed funds",
        f"of the same ten in {u['counts']['aaa_beats_own_ew']['book']} of the {u['draws']:,} lists",
        f"did so in {u['counts']['aaa_beats_own_ew']['after']} of {u['draws']:,}",
        f"on **{u['counts']['book_universe_beats']['book']}** of the random lists in the book's years and on\n  "
        f"**{u['counts']['book_universe_beats']['after']}** after",
        f"After 2014 the rule's Sharpe on them ({num(u['book_universe']['aaa']['after'])}) was close to holding the same ten\n  equally "
        f"({num(u['book_universe']['ew']['after'])})",
        f"they beat **{u['counts']['book_list_held_equally_beats']['book']}** of the {u['draws']:,} lists held equally in the book's years, and "
        f"**{u['counts']['book_list_held_equally_beats']['after']}** after",
        f"takes the seed ({r['universes']['seed']})",
        f"hold **{pct(n['best_months']['share_of_log_growth']['3'], 0)}**",
        f"best 5 hold **{pct(n['best_months']['share_of_log_growth']['5'], 0)}**",
        f"best 10 hold **{pct(n['best_months']['share_of_log_growth']['10'], 0)}**",
        f"lasted {aaa['longest_dd_days']:,} days",
        "(" + ", ".join(str(v["signals"]) for v in list(n["no_future_data"]["rule"].values())[:2]) +
        f" and {list(n['no_future_data']['rule'].values())[2]['signals']} months)",
        f"| {pct(j['edge_year'], 2, True)}, t {num(j['t'])} | {j['verdict']} |",
    ]
    if any(v["changed"] for v in n["no_future_data"]["rule"].values()):
        out.append("NO FUTURE DATA CHECK FAILED")
    if {v["changed"] for v in n["no_future_data"]["peeking_control"].values()} != {1}:
        out.append("PEEKING CONTROL NOT ONE CHANGE AT EACH CUT")
    out.append("one month changed at each cut")
    return out


FROM_1995, PRIMER = "1995 to 2014 (the book)", "1995 to 2012-05 (the primer)"
STAND_INS = {"VTI": "Vanguard Total Stock Market Index fund", "VGK": "Vanguard European Stock Index fund",
             "EWJ": "Vanguard Pacific Stock Index fund (mostly Japan then)",
             "EEM": "Vanguard Emerging Markets Stock Index fund", "IEF": "Vanguard Intermediate-Term Treasury fund",
             "TLT": "Vanguard Long-Term Treasury fund", "ICF": "Cohen & Steers Realty Shares fund",
             "DBC": "Bloomberg Commodity total-return index", "GLD": "Bloomberg gold total-return index"}
STEPS_1995 = {"35.2 equal weight": "35.2 Ten held equally", "35.3 each fund 1% a day": "35.3 Each fund 1% a day",
              "35.4 minimum variance": "35.4 Minimum variance", "35.5 top 5, equal": "35.5 Top five, equal",
              "35.6 top 5, 1% a day each": "35.6 Top five, 1% a day each",
              "35.7 top 5, minimum variance": "35.7 Top five, minimum variance"}
READING_LABELS = {"60-day covariance (ours)": "60-day covariance (judged)",
                  "6-month correlations, 60-day volatility": "6-month correlations, 60-day volatility (the authors' "
                                                             "2012 post on a related fund)",
                  "6-month correlations, 20-day volatility": "6-month correlations, 20-day volatility (Allocate "
                                                             "Smartly, whose rules it says came from working with the authors)",
                  "120-day momentum, 20-day covariance (Varadi)": "120-day momentum, 20-day covariance (Varadi, 2012)",
                  "6-month covariance weighted to an average age of 20 days": "6-month covariance, recent days "
                                                                              "weighted (average age 20 days)",
                  "Varadi's MVA, 20-day covariance": "Varadi's MVA, 20-day covariance",
                  "Varadi's MVA, 60-day covariance": "Varadi's MVA, 60-day covariance"}


def pieces_1995(rp, px):
    """The 'From 1995' part of the page, from reproduce_1995.json and proxies.csv."""
    lad, end, rd = rp["ladder"], rp["ladder_month_end"], rp["readings"]
    aaa = lad["35.7 top 5, minimum variance"]
    varadi = rd["120-day momentum, 20-day covariance (Varadi)"][PRIMER]
    out = [f"| {etf} | {label} | {px[etf]['monthly_corr']:.3f} |" for etf, label in STAND_INS.items()]
    out += [f"| {label} | {pct(end[k][FROM_1995]['cagr'])}, {num(end[k][FROM_1995]['sharpe'])}, "
            f"{pct(end[k][FROM_1995]['max_dd'])} |" for k, label in STEPS_1995.items()]
    out += [f"| {pct(lad[k][FROM_1995]['cagr'])}, {num(lad[k][FROM_1995]['sharpe'])}, "
            f"{pct(lad[k][FROM_1995]['max_dd'])} |" for k in STEPS_1995]
    out += [f"| {label} | {pct(rd[k][FROM_1995]['cagr'])} | {num(rd[k][FROM_1995]['sharpe'])} | "
            f"{pct(rd[k][FROM_1995]['max_dd'])} | {pct(rd[k]['after_edge']['edge_year'], 2, True)} | "
            f"{num(rd[k]['after_edge']['t'])} |" for k, label in READING_LABELS.items()]
    mva20, mva60 = rd["Varadi's MVA, 20-day covariance"]["2008"], rd["Varadi's MVA, 60-day covariance"]["2008"]
    cash, plain = rp["ladder_with_cash"], lad
    out += [f"in 2008 it made {pct(mva20['cagr'], 1, True)} (20 days) and {pct(mva60['cagr'], 1, True)} (60 days), "
            f"against {pct(rd['60-day covariance (ours)']['2008']['cagr'], 1, True)} for the\njudged reading",
            f"(35.3: {pct(plain['35.3 each fund 1% a day'][FROM_1995]['cagr'])} → "
            f"{pct(cash['35.3 each fund 1% a day'][FROM_1995]['cagr'])}; 35.6: "
            f"{pct(plain['35.6 top 5, 1% a day each'][FROM_1995]['cagr'])} →\n"
            f"{pct(cash['35.6 top 5, 1% a day each'][FROM_1995]['cagr'])})"]
    out += [
        f"grew {pct(-px['DBC']['gap_a_year'])} a year less than DBC",
        f"Vanguard Pacific by {pct(px['EWJ']['gap_a_year'])} a year and Cohen & Steers by {pct(px['ICF']['gap_a_year'])}",
        f"two legs: {pct(rp['fall_of_2009_10']['to the month end'])} in December with 94% in gold, then {pct(rp['fall_of_2009_10']['after it'])} from the month end",
        f"growth, the number the book leads with, does not: we get {pct(aaa[FROM_1995]['cagr'])} a year",
        f"top five held equally grows {pct(lad['35.5 top 5, equal'][FROM_1995]['cagr'])} in both",
        f"and {pct(aaa[FROM_1995]['cagr'])} against 15.0% for the final portfolio",
        f"final portfolio's worst fall is {pct(end['35.7 top 5, minimum variance'][FROM_1995]['max_dd'])}, against the book's −8.8%",
        f"Equal weight's is {pct(end['35.2 equal weight'][FROM_1995]['max_dd'])} against −39.2%, and top five held equally "
        f"{pct(end['35.5 top 5, equal'][FROM_1995]['max_dd'])} against −21.7%",
        f"ours grows {pct(aaa['1995 to 2006 (stand-ins only)']['cagr'])} over 1995 to 2006",
        f"the final portfolio makes {pct(aaa['2007-06 to 2014 (our ETF years)']['cagr'])} a year over mid-2007 to 2014",
        f"{pct(aaa['1995 to 2006 (stand-ins only)']['max_dd'])} from May to June 2006",
        f"{pct(aaa['2007-06 to 2014 (our ETF years)']['max_dd'])} from December 2009 to February 2010",
        f"Our figures from 1995 to May 2012 are {pct(aaa[PRIMER]['cagr'])} a year, Sharpe {num(aaa[PRIMER]['sharpe'])}, "
        f"worst fall {pct(aaa[PRIMER]['max_dd'])} ({pct(varadi['cagr'])},\n{num(varadi['sharpe'])}, "
        f"{pct(varadi['max_dd'])} on Varadi's reading)",
    ]
    return out


def pieces_added(luck, tax):
    """Ranking against luck and taxes, from luck.json and tax.json."""
    c, q, free = luck["counts"], luck["percentiles"], luck["no_costs"]
    book, ew_m, ew_y = (tax[k] for k in ("the book's portfolio (35.7)", "ten funds equally, monthly",
                                          "ten funds equally, yearly"))
    share = lambda t: sorted(round(t[p]["short_term_share"] * 100) for p in ("book", "after"))  # noqa: E731
    span = lambda t: "–".join(dict.fromkeys(f"{v}" for v in share(t))) + "%"  # noqa: E731
    return [
        f"| Top five by momentum | {num(luck['book']['book']['sharpe'])} | {c['book_sharpe_book_beats']:,} of 1,000 | "
        f"{num(luck['book']['after']['sharpe'])} | {c['after_sharpe_book_beats']:,} of 1,000 |",
        f"({num(luck['turnover_after_middle_draw'], 1)} times a year after 2014",
        f"beat {free['book']['book_beats']} of the 1,000 before 2015 and {free['after']['book_beats']} after, and after 2014 its Sharpe was "
        f"{num(free['after']['book'])} against {num(free['after']['middle_draw'])} for the middle draw",
        f"| The middle random draw | {num(q['book_sharpe'][1])} | | {num(q['after_sharpe'][1])} | |",
        f"| The book's portfolio | {span(book)} | {pct(book['book']['drag_a_year'])} | "
        f"{pct(book['after']['drag_a_year'])} |",
        f"| All ten equally, rebalanced monthly | {span(ew_m)} | {pct(ew_m['book']['drag_a_year'])} | "
        f"{pct(ew_m['after']['drag_a_year'])} |",
        f"| All ten equally, rebalanced once a year | {span(ew_y)} | {pct(ew_y['book']['drag_a_year'])} | "
        f"{pct(ew_y['after']['drag_a_year'])} |",
        f"After 2014, before trading costs, the book's portfolio kept {pct(book['after']['after_tax_a_year'])} a year of its "
        f"{pct(book['after']['before_tax_a_year'])}",
        f"all ten held equally and rebalanced monthly kept\n"
        f"{pct(ew_m['after']['after_tax_a_year'])} of {pct(ew_m['after']['before_tax_a_year'])}.",
    ]


STEP_LABELS = {"top five equal against all ten equal": "Top five equal, against all ten equal",
               "all ten risk-sized against all ten equal": "All ten sized by risk, against all ten equal",
               "all ten minimum variance against all ten equal": "All ten minimum variance, against all ten equal",
               "top five risk-sized against top five equal": "Top five sized by risk, against top five equal",
               "top five minimum variance against top five equal": "Top five minimum variance, against top five equal",
               "top five risk-sized against all ten risk-sized": "Top five sized by risk, against all ten sized by risk",
               "top five minimum variance against all ten minimum variance": "Top five minimum variance, against all ten minimum variance"}


def pieces_scrutiny(s):
    """How far the gap can be trusted, from scrutiny.json."""
    after, both = s["scale"]["monthly swings, after 2014"], s["scale"]["daily swings, after 2014"]["idle earns bills"]
    free, paid_for = s["2015_to_2023"].values()
    judged, by_month = s["scale"]["judged (daily swings, 2007-14)"], s["scale"]["monthly swings, 2007-14"]
    paid, flat = judged["idle earns bills"], by_month["idle earns nothing"]
    can_detect = s["detectable_gap_month_at_spread_after_2014"]
    best = [pct(v, 0) for v in s["share_of_log_growth"]["ew"].values()]
    if any(abs(v["gap"]) >= 2 * v["se"] for v in s["steps"].values()):
        return ["A LADDER STEP REACHES TWO STANDARD ERRORS: the page says none does"]
    fell = s["fall_2021_22_by_fund"]
    closest, on_bills = (s[k]["top five minimum variance against all ten minimum variance"] for k in ("steps", "steps_over_bills"))
    return [
        f"ranking first added {num(closest['gap'])}, or {num(closest['gap'] / closest['se'], 1)} standard errors",
        f"that gap is {num(on_bills['gap'])}, or {num(on_bills['gap'] / on_bills['se'], 1)}.",
        f"it is {num(by_month['ratio'], 3)}, and the gap is {pct(flat['edge_year'], 2, True)} a year, t {num(flat['t'])}",
        f"leaves {pct(1 - judged['ratio'], 0)} of it in cash", f"bill rate ({pct(s['bills_a_year'])} a year on average)",
        f"gap is **{pct(paid['edge_year'], 2, True)} a year, t {num(paid['t'])}**",
        f"shrinks to\n{pct(paid['edge_year'], 2, True)} once idle cash",
        f"passes 8 times in 10 is about {pct(can_detect, 2)} a month, {pct(can_detect * 12)} a year",
        f"{num(s['sharpe_over_bills']['aaa'])} for the portfolio and {num(s['sharpe_over_bills']['ew'])} for equal weight",
        f"gives a slope of {num(s['regression']['slope'])} and leaves a gap of {pct(s['regression']['gap_year'], 2, True)} a year, t {num(s['regression']['t'])}",
        f"what Treasury bills paid ({pct(s['bills_compound_a_year'])} a year)",
        f"put the ratio at {num(after['ratio'], 3)}, and the gap is then **{pct(after['idle earns nothing']['edge_year'], 2, True)} a year, t {num(after['idle earns nothing']['t'])}**",
        f"interest on the idle cash, it is {pct(both['edge_year'], 2, True)} a year, t {num(both['t'])}",
        f"in which it was smallest instead, and it is {pct(s['gap_without'][WORST_5], 2, True)}",
        f"({pct(1 - s['scale']['daily swings, after 2014']['ratio'], 0)} smaller day to day, {pct(1 - after['ratio'], 0)} month to month)",
        f"ours made {pct(free['aaa'])} against {pct(free['ew'])} when it trades at the signal close without costs, and {pct(paid_for['aaa'])} against {pct(paid_for['ew'])} with our",
        f"gives t {num(s['fall_t'])}, short of the 2", f"shares are {best[0]}, {best[1]} and {best[2]}",
        f"they lost {pct(-fell['IEF'] - fell['TLT'])} and {pct(-fell['RWX'])} of a total of {pct(-sum(fell.values()))}",
        f"two funds or fewer in {s['months_holding_two_or_fewer']} of",
    ] + [f"| {label} | {'+' if s['steps'][k]['gap'] > 0 else ''}{num(s['steps'][k]['gap'])} | "
         f"{num(s['steps'][k]['se'])} |" for k, label in STEP_LABELS.items()]


WORST_5 = "the gap's worst 5"
NOT_CHECKED_HERE = ("the book's 15.0%, 8.8%, 1.60 and the chart readings 12.4% and 4.2% (book); "
                    "0.78% a month, 0.64%, 214 months, 16th test (PLAN.md power and bar lines); "
                    "16.4%, 9.9%, 1.66 (the book, ch. 36); the 2012 falls (the authors' post of 10 May 2012); 0.33 starts a "
                    "month later (run.py ladder); 0.15% (the independent check's report); the book's ladder column and the primer's 15.4%, 1.71, "
                    "16% (their texts); 16.6% (worked from the book's 15.0% and the chart's 12.4%); 68% Europe and "
                    "94% gold, 100% US stocks (the targets of rules.schedule at 2006-04-28 and 2009-11-30, printed by hand); "
                    "the Engines figures (735 trades and 2 left out: your_prices.py --compare, which "
                    "fails on a difference); 0.22% and +2.95% (the COSTS block, checked above as the cost table)")


def pieces_settling(r):
    row = lambda name, shares: f"| {name} | " + " | ".join(f"{v:.1%}" for v in shares) + " |"  # noqa: E731
    return ([row(k or "First guess", r["shares"][k]) for k in settle.SHOWN]
            + [row("Python's answer", r["exact"]), "| Round | " + " | ".join(r["funds"]) + " |",
               f"the middle one settled after {r['median_rounds']:.0f} rounds and the slowest after {r['most_rounds']}",
               f"add {r['adds'][0] - 1:.0%} more risk than that", f"swung {r['swing']:.1%} a year; a fifth in each fund swung {r['swing_equal']:.1%}",
               "ICF (US property) {}, IEF (Treasuries) {}, VGK (Europe) {}, DBC (commodities) {} and EWJ (Japan) {}".format(
                   *(pct(g, sign=True) for g in r["rose"]))])


def main():
    sys.stdout.reconfigure(encoding="utf-8")            # the list below holds − signs, which a Windows file can't take
    n = json.loads((HERE / "numbers.json").read_text(encoding="utf-8"))
    r = json.loads((HERE / "robustness.json").read_text(encoding="utf-8"))
    rp = json.loads((HERE / "reproduce_1995.json").read_text(encoding="utf-8"))
    px = {row["etf"]: row for row in csv.DictReader((HERE / "proxies.csv").open(encoding="utf-8"))}
    for row in px.values():
        for k in ("monthly_corr", "gap_a_year"):
            row[k] = float(row[k]) if row.get(k) else None
    page = PAGE.read_text(encoding="utf-8")
    luck = json.loads((HERE / "luck.json").read_text(encoding="utf-8"))
    tax = json.loads((HERE / "tax.json").read_text(encoding="utf-8"))
    s = json.loads((HERE / "scrutiny.json").read_text(encoding="utf-8"))
    want = (pieces(n, r, s["sharpe_over_bills_by_step"]) + pieces_1995(rp, px) + pieces_added(luck, tax)
            + pieces_scrutiny(s) + pieces_settling(settle.work_out()))
    flat = lambda t: " ".join(t.split())  # noqa: E731  a line may break anywhere on the page
    missing = [p for p in want if flat(p) not in flat(page)]
    for p in missing:
        print("MISSING:", p)
    print(f"{len(want) - len(missing)} of {len(want)} pieces found. Not checked here: {NOT_CHECKED_HERE}")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
