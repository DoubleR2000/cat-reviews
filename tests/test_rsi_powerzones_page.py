"""The I-041 page prints the figures the scripts wrote: numbers.json (run.py), checks.json (checks.py) and no_future.json."""
import functools
import json
import re
from datetime import date
from pathlib import Path
from statistics import median

import pytest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "replications" / "rsi_powerzones"
PAGE = re.sub(r"\s+", " ", (ROOT / "docs" / "reviews" / "I-041.md").read_text(encoding="utf-8").replace("**", ""))
NUMBERS, CHECKS, CUTS = (json.loads((STUDY / f"{n}.json").read_text(encoding="utf-8")) for n in ("numbers", "checks", "no_future"))
SPY, MARKETS, CASH, EACH = CHECKS["spy"], CHECKS["markets"], CHECKS["cash"], CHECKS["each"]
OLD, NEW = (NUMBERS["SPY"]["periods"][p] for p in ("to 2017", "2018 on"))
V = NUMBERS["SPY"]["verdict"]
GROUPS = list(dict.fromkeys(v["group"] for v in NUMBERS.values()))


def pct(x, d=2, sign="+"):
    return f"{x:{sign}.{d}%}".replace("-", "−")


def loss(x, d=1):
    return f"{-x:.{d}%}"


def has(*words):
    missing = [w for w in words if w not in PAGE]
    assert not missing, missing


def test_the_verdict_paragraph():
    has(f"the average trade made {V['trade_mean']:.2%} after costs", f"An ordinary uptrend hold, bought on any day SPY closed above its 200-day average and kept four days, made {V['baseline_mean']:.2%}",
        f"The edge is {V['edge']:.2%} on {V['trades']} trades, t = {V['welch_t']:.2f}",
        f"The next open was tested afterwards: the edge is {EACH['SPY']['next_open']['edge']:.2%}, t = {EACH['SPY']['next_open']['t']:.2f}",
        f"every dollar once instead of every trade and the edge is {SPY['per_dollar']['edge']:.2%}, t = {SPY['per_dollar']['t']:.2f}, under the line; against holds as long as each unit's own it is {SPY['per_dollar_own_length']['edge']:.2%}, t = {SPY['per_dollar_own_length']['t']:.2f}",
        f"bought one unit made {SPY['by_units']['one unit']['mean']:.2%} on average", f"made {SPY['by_units']['two units']['mean']:.2%}.",
        f"SPY earns {pct(EACH['SPY']['next_open']['mean'])} a trade, not {pct(V['trade_mean'])}")
    assert V["hold_bars"] == 4 and V["verdict"] == "Tradeable" and EACH["SPY"]["next_open"]["t"] >= 2.39
    assert [k for k in ("SPY", "MDY", "DIA", "QQQ", "IWM") if EACH[k]["verdict"] == "Tradeable"] == ["SPY"]
    assert all(e["fills"]["high to low"] < 0 for e in EACH.values()) and "every one of the 55 markets loses money" in PAGE
    front = (ROOT / "docs" / "reviews" / "I-041.md").read_text(encoding="utf-8")
    assert f"in_book: {OLD['30/25']['avg_net']:.6f}" in front and f"after: {V['trade_mean']:.6f}" in front


def test_the_book_table():
    for name, cells in {"1993-2017, 30/25": "units_added", "1993-2017, 25/20": "units_added", "1993-2008, 25/20": "per_cash", "2009-2017, 25/20": "per_cash"}.items():
        for basis in ("with dividends", "as traded"):
            b = CHECKS["book"][f"{name}, {basis}"]
            has(f"| {basis} | {b['trades']} | {b['won']:.1%} | {pct(b[cells])} | {b['days']:.1f} |")


def test_the_judged_tables():
    has(f"| 1993–2017 | {OLD['30/25']['trades']} | {OLD['30/25']['net_win_rate']:.1%} | {pct(OLD['30/25']['avg_net'])} |",
        f"| {V['trades']} | {NEW['30/25']['net_win_rate']:.1%} | {pct(V['trade_mean'])} | {pct(V['baseline_mean'])} | {pct(V['edge'])} | +{V['welch_t']:.2f} |")
    for name, p in (("to 2017", OLD["30/25"]), ("2018 on", NEW["30/25"])):
        has(f"| {name} | {p['trades']} | {p['net_win_rate']:.1%} | {pct(p['avg_net'])} | {pct(p['avg_win'])} | {pct(p['avg_loss'])} | {p['profit_factor']:.1f} | "
            f"{pct(p['worst_trade'])} | {p['max_losing_streak']} |")
    low = SPY["levels_25_20"]
    assert 0.3 < SPY["chance_to_clear"]["0.004"] < 0.4 and low["verdict"] == "Tradeable" and low["trades"] == NEW["25/20"]["trades"]
    plain, best = NUMBERS["SPY"]["verdict_price_only"], V["concentration"]
    has(f"{plain['trades']} trades, {pct(plain['trade_mean'])}, edge {pct(plain['edge'])}, t = {plain['welch_t']:.2f}",
        f"a true edge of {SPY['smallest_edge']:.2%} would clear the line eight times in ten, one of 0.40% about one time in three", f"Allow for that and t is {SPY['t_with_overlap']:.2f}",
        f"since 2018: {low['trades']} trades, {pct(low['mean'])} on average, edge {pct(low['edge'])}, t = {low['t']:.2f}", f"runs from {pct(SPY['edge_low'])} to {pct(SPY['edge_high'])}",
        f"The average trade lasts {SPY['mean_days']:.1f}", f"the edge is {pct(SPY['own_length']['edge'])}, t = {SPY['own_length']['t']:.2f}",
        *(f"best {n} {words} {best['best_share'][n]:.0%}" for n, words in (("3", "of the 80 trades made"), ("5", "made"), ("10", "made"))),
        f"the edge is still {pct(best['without_best_5']['edge'])}, t = {best['without_best_5']['welch_t']:.2f}")


def test_how_close_it_was():
    c = SPY["crash"]
    has(f"RSI(4) closed at {c['rsi']:.2f}, for a loss of {loss(c['net'], 2)}", f"Had SPY closed {c['room']:.2%} lower that day", f"for a loss of {loss(c['missed_net'])}",
        f"SPY's edge is then {pct(c['missed']['edge'])} and t = {c['missed']['t']:.2f}: {c['missed']['verdict']}",
        f"They lost {loss(EACH['MDY']['worst'])} and {loss(EACH['IWM']['worst'])}")
    assert c["missed_exit"] == "2020-03-25"
    lines = SPY["sell_line"]
    has("| Edge | " + " | ".join(pct(s["edge"]) for s in lines.values()) + " |", "| t | " + " | ".join(f"{s['t']:.2f}" for s in lines.values()) + " |",
        "| Worst trade | " + " | ".join(pct(s["worst"], 1) for s in lines.values()) + " |")
    assert [k for k, s in lines.items() if s["verdict"] == "Marginal"] == ["57", "58", "60", "65"]


def test_one_unit_or_two():
    for name in ("one unit", "two units"):
        u = SPY["by_units"][name]
        has(f"| {name.capitalize()} bought | {u['trades']} | {u['won']:.0%} | {pct(u['mean'])} | {u['days']:.1f} |")
    p, f = SPY["per_dollar"], SPY["first_unit_only"]
    twice, before_costs = SPY["both_at_once"], SPY["by_units"]["two units"]["mean"] + 2 * NUMBERS["SPY"]["cost_side"]
    has(f"| {pct(V['trade_mean'])} | {pct(V['edge'])} | {V['welch_t']:.2f} |", f"| Each dollar put in once | {pct(p['mean'])} | {pct(p['edge'])} | {p['t']:.2f} |",
        f"| Each trade's gain on the whole account | {pct(SPY['on_account'])} |", f"The two-unit trades made {SPY['by_units']['two units']['mean']:.2%} after costs and {before_costs:.2%} before",
        f"the edge is {pct(twice['edge'])}, t = {twice['t']:.2f}: just over the line", f"the other {twice['book_won']:.1%} and {pct(twice['book_units_added'])}",
        f"the edge is {pct(SPY['per_dollar_own_length']['edge'])}, t = {SPY['per_dollar_own_length']['t']:.2f}", f"an ordinary seven-day hold in an uptrend, before costs, made {SPY['by_units']['two units']['usual_hold_as_long']:.2%}",
        f"makes {pct(f['mean'])} a trade, edge {pct(f['edge'])}, t = {f['t']:.2f}: {f['verdict']}", f"on {SPY['entries_under_25']} of the 80 days SPY was bought")
    assert round(SPY["by_units"]["two units"]["days"]) == 7


def test_the_portfolio_table_and_cash():
    for period, label in ((OLD, "to 2017"), (NEW, "2018 on")):
        for who, name in (("strategy", "Strategy"), ("buy_and_hold", "Buy and hold"), ("buy_and_hold_scaled", "Buy and hold, same average capital")):
            r = period["portfolio"][who]
            has(f"| {name} | {label} | {pct(r['cagr'])} | {r['vol']:.1%} | {r['sharpe']:.2f} | {r['sortino']:.2f} | {pct(r['max_dd'], 0)} | {r['calmar']:.2f} | {r['ulcer']:.1%} |",
                f"| {pct(r['worst_year'])} | {period['portfolio']['strategy']['invested'] if who != 'buy_and_hold' else 1:.0%} |")
    d = SPY["days_in_a_trade"]
    has(f"It holds a position on {d['to 2017']:.0%} of days up to 2017 and {d['2018 on']:.0%} since", f"bills paid {CASH['bills_a_year']:.1%} a year",
        f"makes {CASH['strategy_cagr_with_bills']:.1%} a year instead of {CASH['strategy_cagr']:.1%} (the table's {NEW['portfolio']['strategy']['cagr']:.2%} runs", f"with the rest in bills, makes {CASH['same_capital_with_bills']:.1%}",
        f"it scores {CASH['strategy']['over_bills']:.2f} and SPY {CASH['hold']['over_bills']:.2f} (over zero, on the same days: {CASH['strategy']['at_zero']:.2f} and {CASH['hold']['at_zero']:.2f})",
        f"Of the {CASH['us_funds']} US-listed funds the strategy then beats holding in {CASH['strategy_ahead']['over_bills']}, against {CASH['strategy_ahead']['at_zero']} with cash at nothing on the same days")
    assert CASH["last_day"] == "2026-09-30"


def test_the_55_markets():
    count, big, fifths = MARKETS["verdicts"], MARKETS["big_losses"], MARKETS["volatility_fifths"]
    has(f"{count['Tradeable']} of the 55 pass, {count['Marginal']} are Marginal and {count['Avoid']} are Avoid", f"Of all 55 markets we ran, {count['Tradeable']} do",
        f"the {big['trades']} trades that lost 5% or more ({big['trades'] / MARKETS['trades']:.1%} of {MARKETS['trades']:,}) summed to −{-big['sum']:.1f}; the other "
        f"{MARKETS['trades'] - big['trades']:,} summed to +{big['the_rest']:.1f}", f"held two units (against {MARKETS['two_units']:.0%} of all trades)",
        f"({MARKETS['second_unit_next_day']:.0%} of the trades that take one, across the 55 markets)",
        f"earned {pct(fifths['all years'][0])}, the fifth at the highest {pct(fifths['all years'][-1])}", f"the volatile end won in {MARKETS['markets_where_the_volatile_end_won']} of 55",
        f"the gap is smaller: {pct(fifths['2018 on'][0])} and {pct(fifths['2018 on'][-1])}", f"The next-open trade is positive in {MARKETS['next_open_positive']}".replace("The", "the"),
        f"has {MARKETS['median_break_even_side']:.2%} a side before its average trade reaches zero")
    assert MARKETS["pass"] == ["SPY", "XLK", "EWA", "EWN", "EWP", "EWU", "EWT", "EZU", "EPP", "EFA"] and big["two_units"] == big["trades"]
    for k in ("SPY", "DIA", "QQQ", "IWM", "MDY"):
        e = EACH[k]
        has(f"| {k} | {pct(e['edge'])} | {e['t']:.2f} | {pct(e['next_open']['edge'])} | {e['next_open']['t']:.2f} | {pct(e['worst'], 1)} |")
    his = MARKETS["his_equity_etfs"]
    has(f"{his['all']['won']:.1%} over {his['all']['trades']:,} trades", f"{his['to 2017']['won']:.1%} up to 2017 ({his['to 2017']['trades']:,} trades), "
        f"{his['2018 on']['won']:.1%} since 2018 ({his['2018 on']['trades']:,})")
    after, before = ({k: v["periods"][p]["30/25"]["avg_net"] for k, v in NUMBERS.items()} for p in ("2018 on", "to 2017"))
    has(f"positive in {sum(x > 0 for x in after.values())} of 55 markets, and lower than before 2018 in {sum(after[k] < before[k] for k in after)} of them")
    ahead = {p: sum(v["periods"][p]["portfolio"]["strategy"]["sharpe"] > v["periods"][p]["portfolio"]["buy_and_hold"]["sharpe"] for v in NUMBERS.values()) for p in ("to 2017", "2018 on")}
    has(f"on Sharpe in {ahead['to 2017']} of 55 markets; since then in {ahead['2018 on']}", f"in {55 - ahead['2018 on']} of 55 markets (47 US funds")
    deep = sum(p["strategy"]["max_dd"] / p["buy_and_hold"]["max_dd"] >= 0.85 for p in (v["periods"]["2018 on"]["portfolio"] for v in NUMBERS.values()))
    has(f"in {deep} of the 55 markets the maximum drawdown", f"in {deep} markets it is nearly as deep")


@pytest.mark.parametrize("group", GROUPS)
def test_both_group_tables(group):
    old, new = ([v["periods"][p] for v in NUMBERS.values() if v["group"] == group] for p in ("to 2017", "2018 on"))
    middle = lambda rows, *keys: median(functools.reduce(dict.get, keys, r) for r in rows)  # noqa: E731
    better = lambda rows, what: sum(r["portfolio"]["strategy"][what] > r["portfolio"]["buy_and_hold"][what] for r in rows)  # noqa: E731
    has(f"| {group} | {len(new)} | {pct(middle(old, '30/25', 'avg_net'))} | {pct(middle(new, '30/25', 'avg_net'))} | {middle(new, '30/25', 'net_win_rate'):.0%} | "
        f"{better(old, 'sharpe')} | {better(new, 'sharpe')} | {better(new, 'max_dd')} |",
        f"| {group} | {len(new)} | {pct(middle(new, 'forward', '5', 'mean'))} | {pct(middle(new, 'forward', '5', 'base_mean'))} | "
        f"{sum(r['forward']['5']['perm_p'] < 0.05 for r in new)} |")


@pytest.mark.parametrize("k", NUMBERS)
def test_every_market_row(k):
    v = NUMBERS[k]
    p, port = v["periods"]["2018 on"], v["periods"]["2018 on"]["portfolio"]
    s, b = port["strategy"], port["buy_and_hold"]
    num = lambda x: f"{x:.2f}".replace("-", "−")  # noqa: E731
    has(f"| {k} | {v['market']} | {v['first_bar'][:4]} | {p['30/25']['trades']} | {p['30/25']['net_win_rate']:.0%} | {pct(p['30/25']['avg_net'])} | "
        f"{pct(p['next_open_30/25']['avg_net'])} | {num(s['sharpe'])} ({num(b['sharpe'])}) | {pct(s['max_dd'], 0)} ({pct(b['max_dd'], 0)}) |")


def test_the_fills():
    a, b, gap = EACH["SPY"]["fills"], EACH["L100"]["fills"], SPY["gap"]
    for key, name in {"close to close": "| the signal's close (the book) | the signal's close |", "open to close": "| next open | the signal's close |",
                      "close to open": "| the signal's close | next open |", "open to open": "| next open | next open |",
                      "high to low": "| the signal bar's high (worst) | the exit bar's low (worst) |"}.items():
        has(f"{name} {pct(a[key])} | {pct(b[key])} |")
    has(f"SPY opened {gap['all buys']:.2%} higher on average the next morning, against {gap['uptrend days']:.2%} after an ordinary uptrend day", f"SPY opened {gap['sales']:.2%} higher on average",
        f"SPY's {pct(EACH['SPY']['next_open']['mean'])} against {pct(EACH['SPY']['next_open']['mean'] - EACH['SPY']['next_open']['edge'])} is an edge of "
        f"{pct(EACH['SPY']['next_open']['edge'])} (t = {EACH['SPY']['next_open']['t']:.2f}); for the FTSE 100 the edge is {pct(EACH['L100']['next_open']['edge'])} (t = {EACH['L100']['next_open']['t']:.2f})",
        f"is {V['break_even_slip']:.2%} on SPY ({EACH['SPY']['break_even_side']:.2%} to break even outright)")


def test_what_was_checked_after_the_run():
    beats, table = MARKETS["signal_beats_any_entry"], NEW["forward"]
    has(f"with the same exit earns {pct(EACH['SPY']['any_entry_same_exit'])} a trade after costs; the signal's trades earn {pct(V['trade_mean'])}, t = {EACH['SPY']['signal_over_any_entry_t']:.2f}",
        f"(t = {EACH['L100']['signal_over_any_entry_t']:.2f})", f"clears t = 2 in {sum(beats.values())} markets", f"checked at {CUTS['cuts']:,} cut dates across the 55 markets, {CUTS['changed']} differences",
        f"is caught at {CUTS['changed_when_peeking']} of them", f"is within luck (t = {SPY['since_the_book_t']:.2f})",
        f"still won {SPY['from_2009']['won']:.0%} of its {SPY['from_2009']['trades']} trades")
    assert [beats[g] for g in GROUPS] == [3, 3, 11, 4, 1]
    for days, f in table.items():
        has(f"| {days} | {f['win_rate']:.0%} | {pct(f['avg_win'])} | {pct(f['avg_loss'])} | {f['win_loss']:.2f} | {pct(f['mean'])} | {f['std']:.2%} | {pct(f['base_mean'])} | "
            f"{f['welch_t']:.2f} | {f['perm_p']:.3f} |")
    s = SPY["after_signal"]
    has(f"({s['1']['signal_sd']:.2%} against {s['1']['uptrend_sd']:.2%} at one day)", "gives p = " + ", ".join(f"{s[h]['spacing_kept_p']:.3f}" for h in ("1", "5")) + f" and {s['10']['spacing_kept_p']:.3f}")
    five = [v["periods"]["2018 on"]["forward"]["5"] for v in NUMBERS.values() if v["group"] != "US broad"]
    has(f"in {sum(f['mean'] > f['base_mean'] for f in five)} of {len(five)} markets")
    assert all(f["perm_p"] >= 0.05 for f in five) and all(f["welch_t"] < 2 for f in table.values())
    weeks = (date(2026, 12, 1) - date(2018, 1, 1)).days // 7 + 1          # calendar weeks, 1 January 2018 was a Monday
    others = NUMBERS["SPY"]["others_overlap_2018_on"]
    has(f"{others['trades']:,} trades start in {others['weeks']} of the period's {weeks} weeks, about nine a week, and {others['in_anchor_weeks']:.0%} of them")


def test_the_rsis_length_and_the_morning_after():
    n = SPY["rsi_length"]
    has(f"and t is {n['5']['t']:.2f} and {n['6']['t']:.2f}: Marginal", f"the edge is {pct(n['3']['edge'])}, t = {n['3']['t']:.2f}")
    assert n["5"]["verdict"] == n["6"]["verdict"] == "Marginal" and round(n["5"]["worst"], 3) == round(n["6"]["worst"], 3) == -0.173
    jump, gap = SPY["jump_after_a_buy"], SPY["gap"]
    has(f"Waiting costs the average trade {jump['per trade']:.2%}", f"at once: {jump['one unit']:.2%} by the morning",
        f"opened {gap['sales']:.2%} higher on average, against {gap['uptrend days']:.2%} after any uptrend day", f"within luck (t = {SPY['sale_gap_t']:.2f})",
        f"the correlation is −{abs(SPY['next_trade_correlation']):.2f}")


def test_the_books_years_beside_an_ordinary_hold():
    has("| 1993–2017 | 200 | 89.5% | +1.14% | +0.19% | +0.95% | +9.71 |")       # the reader's script prints the same row on SPY's file
    shy = EACH["SHY"]
    has(f"(SHY) are among the 22 (t = {shy['signal_over_any_entry_t']:.2f}), and their average trade lost {abs(NUMBERS['SHY']['periods']['2018 on']['30/25']['avg_net']):.2%}")
