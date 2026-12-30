"""I-073's page quotes the result files: every table word for word, and the figures in its sentences."""
import csv
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "replications" / "double_sevens"
_spec = importlib.util.spec_from_file_location("double_sevens_page_tables", CODE / "page_tables.py")
tables = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tables)
PAGE = (ROOT / "docs" / "reviews" / "I-073.md").read_text(encoding="utf-8")
FLAT = "\n".join(line.strip() for line in PAGE.splitlines())         # a table may sit inside a folded note
WORDS = " ".join(PAGE.split())                       # a sentence may wrap anywhere
page, battery, baskets = (json.loads((CODE / f).read_text(encoding="utf-8")) for f in ("page.json", "battery.json", "classes.json"))
pct, num, fair = tables.pct, tables.num, page["same_length"]


@pytest.mark.parametrize("name", tables.TABLES)
def test_each_table_is_the_result_files_own(name):
    assert tables.TABLES[name]() in FLAT


def sentences():
    near, risk, rand, close = page["overlap"], battery["luck_risk"], battery["random_entries"], page["close"]
    after, before, ranks = page["2008 on"], page["to 2007"], fair["n_ranks"]
    shares, both = risk["best_share"], battery["i041"]
    settings = [v["after"] for v in fair["n"].values()]
    slow = [v["after"] for n, v in fair["n"].items() if int(n) >= 31]
    vix = battery["why"]["vix_spy_from_1993-01-01"]
    recent = battery["why"]["vix_spy_from_2008-01-01"]["2"]
    night = battery["calendar_overnight"]
    assert min(s["t"] for s in slow) > 3
    # the order buys on every day the rule does, and on the few it gets wrong
    assert close['days_an_order_buys'] - len(close['of_which_the_rule_does_not']) == near['entries']
    return [
        f"{near['near']} of the {near['entries']} Double 7's trades", f"**{near['any_uptrend_day']:.0%} of all uptrend days**",
        f"correlation of {num(both['daily_corr_when_either_holds'])}",
        f"there were {close['days_an_order_buys']} days, with the rule out of a trade, when SPY closed at or below such an entry price",
        f"On {len(close['of_which_the_rule_does_not'])} of them, in {' and '.join(date.fromisoformat(d).strftime('%B %Y') for d in close['of_which_the_rule_does_not'])}",
        f"SPY opened {close['open_above_the_buy_close']:.2%} higher", f"{close['open_above_the_sell_close']:.2%} higher",
        f"The edge fell from {pct(before['trades']['edge'])} to {pct(after['trades']['edge'])}",
        f"(a t of {num(page['fade']['t'])}",
        f"the edge is {pct(fair['lines']['line_1']['edge'])}, smaller than what luck typically gives (t {num(fair['lines']['line_1']['t'])})",
        f"They averaged {pct(rand['random_mean'])} a trade (from a separate draw, so it is in no table here); the rule made {pct(rand['signal_mean'])}",
        f"Only {round(rand['p'] * 10001) - 1} of the 10,000",
        f"you wait {num(page['any_day']['mean_hold'], 1)} days on average for the 7-day high that lets you sell. Buy at the 7-day low, and you wait {num(fair['lines']['line_1']['mean_hold'], 1)}",
        f"For each day held, it was **{ranks['7_book_years']}th of 39**", f"**{ranks['7_after']}th of 39** after 2008",
        f"to {pct(risk['without_best_5']['edge'])}, t {num(risk['without_best_5']['t'])}",
        f"the edge is {pct(page['without_best_5']['both'])}, t {num(page['without_best_5']['both_t'])}",
        f"the rank correlation is {num(ranks['correlation'])}", f"{sum(s['edge'] > 0 for s in settings)} of the 39 settings",
        f"on {min(s['n'] for s in slow)} to {max(s['n'] for s in slow)} trades each",
        f"best 3 of the 186 trades made {shares['3']:.0%} of it, the best 5 made {shares['5']:.0%} and the best 10 made {shares['10']:.0%}",
        f"average win since 2008 is {pct(risk['avg_win'])} and the average loss {pct(risk['avg_loss'])}",
        f"had an edge of {pct(vix['2']['edge'])} after costs ({vix['2']['n']} trades, t {num(vix['2']['t_week'], 1)}), against "
        f"{pct(vix['0']['edge'])} and {pct(vix['1']['edge'])}",
        f"only {recent['n']} trades: {pct(recent['edge'])}, t {num(recent['t_week'], 1)}",
        f"{night['entries_turn_of_month']:.0%} of the entries", f"{night['profit_share_turn_of_month']:.0%} of the profit",
        f"{pct(night['trade_overnight'])} a trade overnight and {pct(night['trade_session'])} during the day",
        f"goes from {pct(page['rsi4']['judged_edge'])} to {pct(page['rsi4']['edge'])}",
        f"last {num(page['rsi4']['mean_hold'], 1)} days on average against a median of {page['rsi4']['median_hold']:.0f}",
        f"All {page['trade_list']['trades']:,} trades"]


def test_the_sentences_quote_the_result_files():
    assert [s for s in sentences() if s not in WORDS] == []


def step_sentences():
    """What the ten steps say about the five baskets (classes.json)."""
    spy, funds, bonds, goods, europe = (baskets[k] for k in ("SPY", "Equity", "Bond", "Commodity", "Europe"))
    of = lambda b, step: pct(b["steps"][step][0])
    hundred = lambda x: f"{x * 100:.0f}"
    near, t = funds["neighbours_down"], funds["t_counted_by"]
    assert spy["win"] == pytest.approx(page["2008 on"]["trades"]["win"]) and spy["trades"] == page["2008 on"]["trades"]["n"]
    assert spy["any_day_win"] == pytest.approx(page["any_day"]["win"], abs=0.001)
    assert all(abs(b["win_gross"] - b["any_day_win_gross"]) < 0.011 for b in baskets.values())      # "give or take 1 in 100"
    assert all(b["t_counted_by"]["month and overlap"] < 2.5 for b in baskets.values())
    assert all(-b["avg_loss"] > b["avg_win"] for b in baskets.values())
    assert funds["steps"]["costs"][1] < 1 and WORDS.count("The three lists** (") == 1
    return [
        f"this rule has won **{hundred(spy['win'])} times in 100**", f"you still win **{hundred(spy['any_day_win'])} times in 100**. And even that small gap comes only from trading costs. Leave them out, and both ways of buying win **{hundred(spy['win_gross'])}** times in 100.",
        f"On SPY the rule wins {hundred(spy['win'])} times in 100 and \"any day\" wins {hundred(spy['any_day_win'])}.",
        f"{hundred(spy['win_gross'])} and {hundred(spy['any_day_win_gross'])} on SPY, {hundred(bonds['win_gross'])} and {hundred(bonds['any_day_win_gross'])} on bonds",
        f"{funds['trades']:,} trades are not {funds['trades']:,} pieces of evidence", f"(t {num(t['trade'], 1)})", f"(t {num(t['month and overlap'], 1)})",
        f"SPY's trades made {of(spy, 'raw')}. Take away what their twins made, and {of(spy, 'time')} is left. For the 30 share funds, {of(funds, 'time')} is left of {of(funds, 'raw')}",
        f"for commodities {of(goods, 'time')}, for Europe {of(europe, 'time')}",
        f"SPY against the others: {of(spy, 'others')}. The share funds: {of(funds, 'others')}. Bonds {of(bonds, 'others')}, commodities "
        f"{of(goods, 'others')}, Europe {of(europe, 'others')}",
        f"about {2 * funds['steps']['others'][0] / funds['steps']['others'][1]:.2%} either way",
        f"{hundred(near['signal_days'])} in 100 of the others are also lower than a week before, against {hundred(near['any_day'])} in 100",
        f"puts it at {of(funds, 'exit')}, this one at {of(funds, 'time')}",
        f"{of(spy, 'costs')} a trade on SPY (0.25 less 0.05 to buy and 0.05 to sell) and {of(funds, 'costs')} on the share funds (0.24 less the same)", f"{hundred(bonds['win'])} against {hundred(bonds['any_day_win'])}",
        f"trade of {pct(bonds['net'])}", f"better than {hundred(spy['copies_beaten'])} in 100 of them, on the share funds better than {hundred(funds['copies_beaten'])} in 100",
        f"does that well {hundred(1 - spy['copies_beaten'])} times in 100 on SPY, and {hundred(1 - funds['copies_beaten'])} on the share funds",
        f"lost {-funds['worst']:.0%}"]


def result_sentences():
    """The judged lines, the portfolio and the checks in step 9, wherever the prose repeats them."""
    n = json.loads((CODE / "numbers.json").read_text(encoding="utf-8"))
    one, two, three = (n[f"line_{k}"] for k in (1, 2, 3))
    sharpe = lambda years, who: num(page[years]["portfolio"]["idle_money_in_bills"][who]["sharpe"])
    days, shares = battery["calendar_overnight"], baskets["Equity"]
    europe = n["line_3"]["per_market"]
    up = lambda funds: sum(battery["travel"]["funds"][f]["edge"] > 0 for f in funds)
    return [
        f"{pct(one['trade_mean'])} (the rule) − {pct(one['trade_mean'] - one['edge'])[1:]} (the market anyway) = **{pct(one['edge'])}** a trade",
        f"here about {one['edge'] / one['t']:.2%}", f"{one['edge'] * 100:.2f} ÷ {one['edge'] / one['t'] * 100:.2f}, which is about one and a half ({num(one['t'])}, with all the decimals)", f"so the bar stood at {one['bar']}.",
        f"from any day in an uptrend, and you made {pct(one['trade_mean'] - one['edge'])}. (Why {one['hold_bars']} days? Because that is a typical trade of this rule. More than half of the rule's trades last {one['hold_bars']} days or less.) So the rule added **{pct(one['edge'])}**",
        f"comes to {pct(two['edge'])} a trade on {two['trades']} trades, t {num(two['t'])}", f"pooled, {pct(three['edge'])}, Avoid",
        f"a Sharpe ratio of {sharpe('to 2007', 'strategy')} against {sharpe('to 2007', 'buy_and_hold')}",
        f"both counts ({sharpe('2008 on', 'buy_and_hold')} against {sharpe('2008 on', 'strategy')})",
        f"the *average* trade lasts {num(fair['lines']['line_1']['mean_hold'], 1)} days",
        f"for the next morning cost {one['close_fill']['trade_mean'] - one['trade_mean']:.2%} a trade",
        f"their t of {num(shares['t_counted_by']['trade'], 1)} would", f"drop from {num(shares['t_counted_by']['trade'], 1)} to {num(shares['t_counted_by']['month and overlap'], 1)}",
        f"t is {num(fair['exits']['RSI(2) above 70']['spy']['t'])} on SPY",
        f"{days['uptrend_days_turn_of_month']:.0%} of all uptrend days", f"stretch made {pct(days['base_overnight'])} and {pct(days['base_session'])}",
        f"To tell {pct(one['edge'])} from nothing",
        f"The 30 share funds made {shares['trades']:,} trades.",
        f"{up(set(battery['travel']['funds']) - set(europe))} of the 71 US-listed funds were above zero",
        f"{'no one two three four'.split()[up(europe)]} were above zero on the verdict's comparison",
        f"counted by week, the judged t was {num(three['t'])}.",
        f"Europe's t is {num(battery['travel']['groups']['Europe and UK (local listings)']['t_week'])} here and {num(three['t'])} in the verdict",
        f"SPY has {n['act_2']['tr_trades']} trades since 2008 instead of {n['act_2']['price_trades']}", f"{n['act_2']['shared_entries']} trades since 2008 begin on the same day with and without"]


def half_in_spy(hold):
    """What 1 became with half of it kept in SPY and half in idle cash. The same sum gives the 30% row of the page's own table."""
    grown = lambda share: math.exp((share * hold["sharpe"] * hold["vol"] - (share * hold["vol"]) ** 2 / 2) * hold["years"])
    after = page["2008 on"]["portfolio"]
    assert grown(after["scaled"]["invested"]) == pytest.approx(after["scaled"]["growth"], rel=0.005)
    assert hold["vol"] / 2 == pytest.approx(after["strategy"]["vol"], abs=0.002)                # "swung about as much as the rule did"
    assert grown(0.5) < 3 and 0.5 * hold["max_dd"] < after["strategy"]["max_dd"]           # half of SPY's fall alone is deeper than the rule's worst
    return grown(0.5)


def in_market(s):
    """The average return of a day the money was in the market."""
    return s["sharpe"] * s["vol"] / s["invested"] / 252


def idle_must_earn(rule, hold):
    """What the money must make a year, while the rule is out of the market, to end where SPY did."""
    return (hold["growth"] / rule["growth"]) ** (1 / ((1 - rule["invested"]) * rule["years"])) - 1


def limits_sentences():
    """What the page says the test could have seen, what idle money earns, and how the book was rebuilt."""
    n = json.loads((CODE / "numbers.json").read_text(encoding="utf-8"))
    power, own, thirties = page["power"], page["own_average"], page["waiting"]["decades"]["1930s"]
    after, line = page["2008 on"]["portfolio"], fair["lines"]["line_1"]
    rule, hold = after["strategy"], after["buy_and_hold"]
    paid = page["to 2007"]["portfolio"]["idle_money_in_bills"]
    boot = battery["bootstrap"]
    bills = after["idle_money_in_bills"]["strategy"]
    assert n["line_1"]["first"].startswith("2009-06") and boot["edge"] == pytest.approx(n["line_1"]["edge"])
    assert paid["strategy"]["cagr"] == pytest.approx(paid["buy_and_hold"]["cagr"], abs=0.003)
    assert power["edge"] < tables.smallest_visible("line_1") and round(power["trades_for_8_in_10"], -1) == 250
    return [
        f"{own['before_day_200']} of the {n['act_1']['SPY']['trades']} trades begin there", f"we get {own['trades']} trades, {own['win_rate']:.1%}, {pct(own['avg'])}",
        f"the rule scored {num(bills['sharpe'])}, with its idle money in bills, and SPY {num(after['idle_money_in_bills']['buy_and_hold']['sharpe'])}",
        f"grown to about ${rule['growth'] * 100:.0f}00 by 1 December 2026".replace("$245", "$24,5"), f"grown to about ${hold['growth'] * 100:.0f}00.".replace("$712", "$71,2"),
        f"worst fall was {-rule['max_dd']:.0%}, against {-hold['max_dd']:.0%} for SPY", f"It made about ${half_in_spy(hold) * 10:.0f},000, though its worst fall was deeper, 29%",
        f"the rule made about {in_market(rule):.2%}, and SPY about {in_market(hold):.2%}",
        f"has to earn about {idle_must_earn(rule, hold) * 100:.0f}% a year on the days the rule is out",
        f"the book's own years had an edge of {pct(power['edge'])}", f"sees an edge that size {power['chance'] * 100:.0f} times in 100",
        f"The book's own years showed {pct(power['edge'])} on these terms",
        f"takes SPY's {num(n['line_1']['t'])} to {num(page['yardstick_overlap']['t'])}",
        f"at {pct(thirties['0']['edge'])}, or {pct(thirties['1']['edge'])} a close later", f"That is {thirties['0']['n']} trades",
        f"between {pct(boot['lo'])} and {pct(boot['hi'])} 95 times in 100", f"about {boot['edge'] - line['edge']:.2%} lower"]


def test_the_limits_quote_the_result_files():
    assert [s for s in limits_sentences() if s not in WORDS] == []


def waiting_sentences():
    """What one day's wait does to the old index, and what each judged line could have seen."""
    w, day = page["waiting"], page["waiting"]["day_after"]
    seen = {k: f"{tables.smallest_visible(k):.2%}" for k in ("line_1", "line_3")}
    sixties = w["decades"]["1960s"]
    assert all(w["decades"][f"{y}s"]["0"]["edge"] < 0 for y in range(1940, 1990, 10)) and abs(w["line_2"]["1"]["t"]) < 0.5
    assert sixties["0"]["edge"] < 0 and all(w["1950 on"][k]["t"] < 2.85 for k in "012")
    both = w["1950 on"]["1"]["fair"]
    assert [d for d, v in w["decades"].items() if v["1"]["edge"] < 0] == ["1940s", "1960s"]
    return [
        f"equal length it is {pct(both['edge'])}, t {num(both['t'])}", f"after a buy signal it fell {-day['signal']:.2%} on average, and the day after a sell signal it rose {day['exit']:.2%}",
        f"On an ordinary uptrend day the index made {pct(day['any_uptrend_day'])}", f"shows a little: {pct(w['1950 on']['1']['edge'])}, t {num(w['1950 on']['1']['t'])}",
        f"(the 1960s {pct(sixties['1']['edge'])} with the wait, t {num(sixties['1']['t'])})", f"only if the gain were about {seen['line_3']} a trade or more",
        f"it can see about {seen['line_3']} or more, and line 1 about {seen['line_1']}"]


def test_the_waiting_story_quotes_the_result_file():
    """Its two columns at the signal's close are the judged line's and the decades' own, so the wait is the only change."""
    n = json.loads((CODE / "numbers.json").read_text(encoding="utf-8"))["line_2"]
    w = page["waiting"]
    assert (w["line_2"]["0"]["edge"], w["line_2"]["0"]["t"]) == pytest.approx((n["edge"], n["t"]))
    assert w["line_2"]["0"]["fair"] == pytest.approx(fair["lines"]["line_2"])
    assert {k: v["0"]["edge"] for k, v in w["decades"].items()} == pytest.approx({k: v["edge"] for k, v in battery["decay"]["sp500_decades"].items()})
    assert [s for s in waiting_sentences() if s not in WORDS] == []


def test_the_repeated_results_quote_the_result_files():
    assert [s for s in result_sentences() if s not in WORDS] == []


def test_the_steps_quote_the_result_file():
    assert [s for s in step_sentences() if s not in WORDS] == []


def test_the_exit_story_matches_the_numbers():
    assert fair["exit_pick"]["best_in_book_years"] == "RSI(2) above 70" and fair["exit_pick"]["its_rank_after"] == 1
    a_day = {k: v["spy"]["a_day"] for k, v in fair["exits"].items()}
    assert a_day["close below 20-day SMA after the high"] < a_day["book: 7-day high"] < a_day["RSI(2) above 70"]


def picked_sentences():
    """Which exit and which length the book's years would have picked, and what became of them."""
    plan, lengths, rsi = battery["exits"]["pick_on_book_years"], fair["n"], fair["exits"]["RSI(2) above 70"]
    book = fair["exits"]["book: 7-day high"]
    a_day = lambda years: sorted(lengths, key=lambda n: -lengths[n][years]["a_day"])
    longest, judged = a_day("book_years")[0], [n for n in a_day("book_years") if lengths[n]["book_years"]["n"] >= 30]
    after = lengths[longest]["after"]
    assert plan["best_1993_2007"] == "10-day high" and plan["of"] == 10
    assert rsi["us47"]["edge"] < book["us47"]["edge"] and rsi["eu8"]["edge"] < 0
    gold = battery["travel"]["funds"]["GLD"]
    return [
        f"the 10-day high, which came {plan['its_rank_after_2008']}th of the ten after 2008",
        f"{longest} days, and since 2008 it made {pct(after['edge'])} a trade over an ordinary stretch, t {num(after['t'])}",
        f"that pick rests on {lengths[longest]['book_years']['n']} trades in the book's years (it has {after['n']} since)",
        f"{rsi['book_years']['a_day'] * 100:+.3f}% a day in the book's years against {book['book_years']['a_day'] * 100:+.3f}% for the book's exit",
        f"it was behind then ({pct(rsi['book_years']['edge'])} against {pct(book['book_years']['edge'])})",
        f"are {pct(fair['lines']['to 2007']['edge'])} (t {num(fair['lines']['to 2007']['t'])}) and {pct(fair['lines']['line_1']['edge'])} (t {num(fair['lines']['line_1']['t'])})",
        f"made {pct(gold['edge'])} a trade over an ordinary stretch ({gold['n']} trades, t {num(gold['t'])})",
        f"trades began on {battery['travel']['groups']['All US (47 + 24)']['days']:,} days",
        f"that was {judged[0]} days. It then came {a_day('after').index(judged[0]) + 1}th of 39"]


def test_the_picks_quote_the_result_files():
    assert [s for s in picked_sentences() if s not in WORDS] == []


def test_no_exit_stands_out_on_the_wider_funds():
    judged = [s for how in ("15a price", "15b protective") for s in battery["exits"][how].values()]
    t = [s[group]["t_week"] for s in [*judged, *fair["exits"].values()] for group in ("us47", "eu8")]
    assert len(t) == 40 and 1.3 < max(map(abs, t)) < 1.4
    assert "no exit can be told from zero: counted by week, no t is beyond 1.4 either way, on the verdict's comparison or on this one" in WORDS


def test_a_trade_from_open_to_open_counts_its_nights():
    """SPY's trades from the page's own list: the time invested is the days held, without a day more for the exit's morning."""
    with open(ROOT / "docs" / "files" / "I-073" / "trades.csv", encoding="utf-8", newline="") as f:
        held = sum(int(r["bars"]) for r in csv.DictReader(f) if r["ticker"] == "SPY" and r["entry_signal"] >= "2008")
    after = page["2008 on"]["portfolio"]
    share = after["scaled"]["invested"]
    assert after["strategy"]["invested"] == pytest.approx(share) == pytest.approx(battery["luck_risk"]["time_in"])
    assert held / share == pytest.approx(4759, abs=2) and f"about {round(share, 1):.0%} of the time" in WORDS


def test_the_trade_list_is_counted_by_market():
    with open(ROOT / "docs" / "files" / "I-073" / "trades.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    index = sum(r["market"].startswith("S&P 500 index") for r in rows)
    local = sum(r["group"].startswith("Europe") for r in rows)
    assert f"All {len(rows):,} trades: {len(rows) - index - local:,} on the 71 US-listed funds and {local:,} on the eight" in WORDS
    assert f"and {index} on the S&P 500 index" in WORDS


def test_the_opening_gives_the_worst_trade_and_the_size_it_allows():
    with open(ROOT / "docs" / "files" / "I-073" / "trades.csv", encoding="utf-8", newline="") as f:
        spy = [r for r in csv.DictReader(f) if r["ticker"] == "SPY"]
    book, since = (min(rows, key=lambda r: float(r["net"])) for rows in (
        [r for r in spy if r["entry_signal"] < "2008"], [r for r in spy if r["entry_signal"] >= "2008"]))
    lost = lambda r: f"{-float(r['net']):.1%}"  # noqa: E731
    month = lambda day: date.fromisoformat(day).strftime("%B %Y")  # noqa: E731
    drop = lambda years, who: page[years]["portfolio"][who]["max_dd"]  # noqa: E731
    low, size = page["deepest_close"]["2008 on"], round(1000 / -float(since["net"]), -2)
    judged = [r for r in spy if r["entry_signal"] >= "2008"]
    years = (date.fromisoformat(judged[-1]["exit"]) - date(2008, 1, 1)).days / 365.25
    yearly = sum(float(r["net"]) for r in judged) / years
    assert round(len(judged) / years) == 10
    opening = " ".join(PAGE.split("\n## ")[0].split())
    assert [s for s in (
        f"It lost {lost(since)}, after costs. It was bought in {month(since['entry'])}. In the book's years the worst lost {lost(book)} ({month(book['entry'])})",
        f"you put in about ${size:,.0f}, which is $1,000 divided by {lost(since)}.",
        f"At that size the rule makes about ${round(size * yearly, -2):,.0f} a year: ten trades or so, at {pct(page['2008 on']['trades']['mean'])} each",
        f"80.4% winners, +0.85% a trade. Read those two beside what it could cost you. In our own test of the same years the worst trade lost {lost(book)}.",
        f"called the *max drawdown*, was {-drop('to 2007', 'strategy'):.0%}, with all the money in every trade",
        f"The worst of those trades lost {lost(since)}, and the max drawdown was {-drop('2008 on', 'strategy'):.0%}. "
        f"Holding SPY, it was {-drop('2008 on', 'buy_and_hold'):.0%}.",
        f"at the end of one day in {month(low['day'])} it stood {-low['fall']:.1%} below the price paid, about ${round(size * -low['fall'], -2):,.0f} on those ${size:,.0f}",
    ) if s not in opening] == []
    assert low["bought"] == since["entry"] and float(since["net"]) < float(book["net"])


def test_the_size_of_the_fall_quotes_the_trade_page():
    trades = (ROOT / "docs" / "trades" / "I-073.md").read_text(encoding="utf-8")
    low, high = re.search(r"Move over the 5 days before: lowest fifth (\S+%), highest fifth (\S+%)", trades).groups()
    assert f"came after the deepest five-day falls made {low} on average, the shallowest fifth {high}" in WORDS


def test_the_tables_print_when_the_output_goes_to_a_file():
    """Windows then uses its old code page, which has no minus sign."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")} | {"PYTHONIOENCODING": "cp1252"}
    done = subprocess.run([sys.executable, "-B", "page_tables.py"], cwd=CODE, env=env, capture_output=True)
    assert done.returncode == 0, done.stderr.decode()[-300:]


def test_the_fairer_count_and_the_bills_quote_the_result_files():
    """Trades needed for the edge over equal days, Europe's edge on those days at 0.05% a side, and what bills paid."""
    line, europe = fair["lines"]["line_1"], fair["lines"]["line_3"]
    needed = line["n"] * ((2.85 + 0.84) / line["t"]) ** 2
    bills = json.loads((CODE / "class_portfolio.json").read_text(encoding="utf-8"))["bills"]
    assert f"For the fairer {pct(line['edge'])} it would be about {round(needed, -3):,.0f}." in WORDS
    assert f"it would still be below zero, {pct(europe['edge'] + 0.001)}" in WORDS and f"about {bills:.1%} a year.*" in WORDS


def test_the_reasons_given_for_our_choices_are_true():
    """The bar is the 23rd test's and a useless rule clears it once in 460; nine trades in ten are over after 15 days."""
    n = json.loads((CODE / "numbers.json").read_text(encoding="utf-8"))["line_1"]
    luck = lambda t: 1 / (1 - NormalDist().cdf(t))
    assert n["bar"] == round(NormalDist().inv_cdf(1 - 0.05 / 23), 2) and round(luck(n["bar"]), -1) == 460 and round(luck(1.96)) == 40
    assert "This was the 23rd test on this site, so the bar stood at 2.85." in WORDS and "once in 460 tries" in WORDS
    with open(ROOT / "docs" / "files" / "I-073" / "trades.csv", encoding="utf-8", newline="") as f:
        held = [int(r["bars"]) for r in csv.DictReader(f) if r["ticker"] == "SPY" and r["entry_signal"] >= "2008"]
    assert sum(b <= 15 for b in held) / len(held) == pytest.approx(0.9, abs=0.02) and "by then nine trades in ten are over" in WORDS
    grid, late = battery["n_grid"], page["2008 on"]["portfolio"]["strategy"]
    up = lambda settings: sum(s["edge"] > 0 for s in settings.values())
    assert {k: up(v) for k, v in grid["filters"].items()} == {"None": 36, "100": 38, "150": 38, "200": 38, "250": 38}
    assert up(grid["entry_exit_grid"]) == 352 and "352 of them added something" in WORDS
    book = battery["exits"]["15a price"]["book: 7-day high"]["spy"]["edge"]
    assert max(s["spy"]["edge"] for k, s in battery["exits"]["15c time"].items() if k.startswith("fixed")) < book
    assert late["longest_dd_days"] / 365.25 == pytest.approx(2.5, abs=0.05) and "it took two and a half years to get back" in WORDS
    assert n["edge"] * 10000 == pytest.approx(22, abs=0.5) and fair["lines"]["line_1"]["edge"] * 10000 == pytest.approx(15, abs=0.5)
    fall = page["2008 on"]["portfolio"]["buy_and_hold"]["max_dd"]
    assert 1 / (1 + fall) > 2 and "you need to more than double what is left" in WORDS
    europe = json.loads((CODE / "numbers.json").read_text(encoding="utf-8"))["line_3"]["edge"]
    assert f"The edge goes from {pct(europe)} to {pct(europe + 2 * 0.0005)} a trade" in WORDS                    # half the cost, twice
    c = json.loads((CODE / "class_portfolio.json").read_text(encoding="utf-8"))["equal"]["All"]
    assert f"200-day average {pct(c['trend']['a_year'], 1)}, holding {pct(c['hold']['a_year'], 1)}, Double 7's {pct(c['rule']['a_year'], 1)}" in WORDS
    stops = [battery["exits"]["15c time"][f"book + {k}-day time stop"]["spy"]["edge"] for k in (5, 10, 20)]
    assert f"from {pct(book)} to {pct(stops[0])}, {pct(stops[1])} and {pct(stops[2])} a trade" in WORDS
    spy, funds = baskets["SPY"], baskets["Equity"]
    assert [round(b["steps"]["time"][0] * 100, 2) for b in (spy, funds)] == [0.25, 0.24]
    assert max(b["t_counted_by"]["month and overlap"] for b in baskets.values() if isinstance(b, dict) and "t_counted_by" in b) < 2
    assert f"drops from {num(funds['t_counted_by']['month and overlap'], 1)} to {num(funds['steps']['costs'][1])}" in WORDS
