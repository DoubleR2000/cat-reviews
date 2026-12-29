"""The tables of the I-073 page, built from the result files so that no figure is typed by hand.

    python page_tables.py    # prints them; tests/test_double_sevens_page.py checks the page has them
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = (("US broad", "US broad", "US broad (SPY, MDY, DIA, QQQ, IWM)", 5),       # battery.json, page.json, the page, funds
          ("Sectors (SPDR, incl. XLRE, XLC)", "US sectors", "US sectors", 11), ("Industries", "Industries", "US industries", 22),
          *((g, g, g, n) for g, n in (("Countries and regions (US-listed)", 26), ("Bonds, gold, property", 7),
                                      ("Europe and UK (local listings)", 8))),
          ("All US (47 + 24)", "All US", "All 71 US-listed funds", 71))
EXITS = (("book: 7-day high", "The book: a 7-day high"), ("10-day high", "A 10-day high"), ("20-day high", "A 20-day high"),
         ("first down close after the high", "After the 7-day high, the first down close"),
         *((f"close below {n}-day SMA after the high", f"After the 7-day high, a close under the {n}-day average") for n in (5, 10, 20)),
         ("RSI(2) above 70", "RSI(2) above 70"), ("book + close below 200-day SMA", "The book, or a close under the 200-day average"),
         ("book + disaster stop 2x ATR(20)", "The book, or a close 2 average daily ranges down"))

BASKETS = {"SPY": "SPY", "Equity": "30 share funds", "Bond": "30 bond funds", "Commodity": "30 commodity funds",
           "Europe": "8 Europe and UK funds"}
STEPS = ("raw", "exit", "time", "others", "costs", "later")


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def pct(x, places=2):
    """+0.22% and −0.43%: signed, with a real minus; a figure that rounds to zero has no sign."""
    if round(x * 100, places) == 0:
        return f"{0:.{places}f}%"
    return f"{x * 100:+.{places}f}%".replace("-", "−")


def num(x, places=2):
    return f"{round(x, places) + 0.0:.{places}f}".replace("-", "−")         # + 0.0: a zero has no sign


def table(head, rows):
    lines = [head, ["---"] * len(head), *rows]
    return "\n".join("|" + "|".join(c if c == "---" else f" {c} " for c in row) + "|" for row in lines)


def book():
    """The rebuild of the book's own table beside the figures it printed (ch. 10)."""
    printed = {"SPY": ("SPY", 153, .804, .0085), "QQQ": ("QQQ", 68, .794, .0093), "FXI": ("FXI (China)", 26, .769, .0141),
               "EWZ": ("EWZ (Brazil)", 63, .810, .0182)}
    show = lambda trades, win, average: f"{trades}, {win:.1%}, {pct(average)}"
    return table(["Fund", "Ours: trades, winners, average trade", "The book"],
                 [[name, show(r["trades"], r["win_rate"], r["avg"]), show(*theirs)]
                  for fund, (name, *theirs) in printed.items() for r in [read("numbers.json")["act_1"][fund]]])


def fills():
    line, worst = read("numbers.json")["line_1"], read("battery.json")["fills"]["worst"]
    row = lambda r: [pct(r["trade_mean"]), pct(r["edge"]), num(r["t"])]
    return table(["SPY, 2008 on, 0.05% a side", "Average trade", "Edge", "t"],
                 [["In and out at the signal's close", *row(line["close_fill"])], ["In and out at the next open (judged)", *row(line)],
                  ["Worst fills: in at the signal day's high, out at the exit day's low", pct(worst), "", ""]]).replace("|  |  |", "| | |")


def judged():
    n = read("numbers.json")
    names = {"line_1": "SPY, 2008 to 2026-12-01", "line_2": "S&P 500 index, 1950 to 1992",
             "line_3": "Eight Europe and UK funds, 2008 to 2026-12-01"}
    return table(["", "Trades", "Average trade", "Ordinary uptrend stretch", "Edge", "t (needed)", "Verdict"],
                 [[name, f"{r['trades']:,}", pct(r["trade_mean"]), pct(r["baseline_mean"]), f"**{pct(r['edge'])}**",
                   f"{num(r['t'])} ({r['bar']})", r["verdict"]] for key, name in names.items() for r in [n[key]]])


def holding():
    names = {"strategy": "Double 7's", "buy_and_hold": "Holding SPY", "scaled": "Holding SPY, same time invested"}
    return table(["SPY, with dividends", "Years", "A year", "Volatility", "Max drawdown", "Longest drawdown",
                  "Worst year", "Time invested"],
                 [[name, years, pct(s["cagr"], 1), f"{s['vol']:.1%}", pct(s["max_dd"], 0),
                   f"{s['longest_dd_days'] / 365.25:.1f} y", pct(s["worst_year"], 1), f"{s['invested']:.0%}"]
                  for years in ("to 2007", "2008 on") for key, name in names.items()
                  for s in [read("page.json")[years]["portfolio"][key]]])


def idle_money():
    names = {"strategy": "Double 7's, idle money in bills", "buy_and_hold": "Holding SPY"}
    return table(["SPY, with dividends", "Years", "A year", "Sharpe"],
                 [[name, years, pct(s["cagr"], 1), num(s["sharpe"])] for years in ("to 2007", "2008 on") for key, name in names.items()
                  for s in [read("page.json")[years]["portfolio"]["idle_money_in_bills"][key]]])


def trades():
    return table(["SPY, next open, after costs", "Trades", "Winners", "Average trade", "Average win", "Average loss",
                  "Profit factor", "Worst trade", "Edge", "t"],
                 [[years, str(t["n"]), f"{t['win']:.1%}", pct(t["mean"]), pct(s["avg_win"]), pct(s["avg_loss"]),
                   num(s["profit_factor"], 1), pct(s["worst_trade"]), pct(t["edge"]), num(t["t"])]
                  for years in ("to 2007", "2008 on") for p in [read("page.json")[years]] for t, s in [(p["trades"], p["shape"])]])


def together():
    i = read("idle_days.json")["beside_rsi4"]
    names = {"i041": "RSI(4) alone", "d7": "Double 7's alone", "half_half": "Half the money in each", "buy_hold": "Holding SPY"}
    return table(["SPY, 2008 on, after costs", "A year", "Volatility", "Sharpe", "Max drawdown"],
                 [[name, pct(s["a_year"], 1), f"{s['vol']:.1%}", num(s["sharpe"]), pct(s["max_dd"], 0)]
                  for key, name in names.items() for s in [i[key]]])


def travel():
    t, fair = read("battery.json")["travel"]["groups"], read("page.json")["same_length"]["groups"]
    return table(["2008 on, next open, after costs", "Funds", "Trades", "Edge", "t, by week", "t, one value a day", "Edge, equal length"],
                 [[name, str(funds), f"{g['n']:,}", pct(g["edge"]), num(g["t_week"]), num(g["t_day"]), pct(fair[same]["edge"])]
                  for key, same, name, funds in GROUPS for g in [t[key]]])


def equal_length():
    n, fair = read("numbers.json"), read("page.json")["same_length"]["lines"]
    book = read("page.json")["to 2007"]["trades"]
    n["to 2007"] = {"hold_bars": book["hold"], "edge": book["edge"]}
    names = {"to 2007": "SPY, 1993 to 2007", "line_1": "SPY, 2008 to 2026-12-01", "line_2": "S&P 500 index, 1950 to 1992",
             "line_3": "Eight Europe and UK funds"}
    return table(["", "Days held, median", "Days held, average", "Edge, as judged", "Edge, equal length", "t, equal length"],
                 [[name, str(n[key]["hold_bars"]), num(fair[key]["mean_hold"], 1), pct(n[key]["edge"]), f"**{pct(fair[key]['edge'])}**",
                   num(fair[key]["t"])] for key, name in names.items()])


def waiting():
    """The index filled at the signal's own close, and one close later."""
    w = read("page.json")["waiting"]
    names = {"line_2": "1950 to 1992", "1950 on": "1950 to today, the book's years included", "2008 on": "2008 to today"}
    return table(["S&P 500 index, close fills, after costs", "Trades", "Edge, at the signal's close", "t", "Edge, one close later", "t",
                  "One close later, equal length", "t"],
                 [[name, str(w[key]["0"]["n"]), *(show(s[part]) for s in (w[key]["0"], w[key]["1"], w[key]["1"]["fair"])
                                                  for part, show in (("edge", pct), ("t", num)))]
                  for key, name in names.items()])


def smallest_visible(line):
    """The smallest edge this judged line would show 8 times in 10 at its bar (tools/bar.py's rule), from the spread it turned out to have."""
    r = read("numbers.json")[line]
    return (r["bar"] + 0.84) * r["edge"] / r["t"]


def exits():
    every = read("page.json")["same_length"]["exits"]
    return table(["Same entry rule, exit at", "SPY: trades", "SPY: edge a trade", "t", "SPY: edge a day held", "47 US-listed funds", "Eight Europe and UK funds"],
                 [[name, str(e["spy"]["n"]), pct(e["spy"]["edge"]), num(e["spy"]["t"]), pct(e["spy"]["a_day"], 3), pct(e["us47"]["edge"]),
                   pct(e["eu8"]["edge"])] for key, name in EXITS for e in [every[key]]])


def baskets():
    """[(name on the page, result)] of classes.json, in the page's order."""
    by = read("classes.json")
    return [(name, by[key]) for key, name in BASKETS.items()]


def winners():
    return table(["2008 on", "Trades", "Ended higher", "Same exit, any uptrend day", "The two before costs", "Average win", "Average loss", "Average trade"],
                 [[name, f"{b['trades']:,}", f"{b['win']:.0%}", f"{b['any_day_win']:.0%}",
                   f"{b['win_gross']:.0%}, {b['any_day_win_gross']:.0%}", pct(b["avg_win"]), pct(b["avg_loss"]),
                   pct(b["net"])] for name, b in baskets()])


def steps():
    return table(["% a trade, 2008 on", "Average trade, before costs", "Less the same exit from any day", "Less an equal stretch",
                  "Less the other funds that day", "Equal stretch, after costs", "The same, 2017 on"],
                 [[name, *(pct(b["steps"][k][0]) for k in STEPS)] for name, b in baskets()])


def costs():
    return table(["", "Extra over an equal stretch", "Cost a side that uses it up", "Cost a side we charged"],
                 [[name, pct(b["steps"]["time"][0]), f"{b['break_even']:.2%}", "0.10%" if name.startswith("8") else "0.05%"]
                  for name, b in baskets()])


def counting():
    return table(["", "Trades", "Days they began on", "t, by trade", "t, by week", "t, by month", "Moved copies beaten"],
                 [[name, f"{b['trades']:,}", f"{b['days']:,}", *(num(b["t_counted_by"][k], 1) for k in ("trade", "week", "month and overlap")),
                   f"{b['copies_beaten']:.0%}"] for name, b in baskets()])


def halves():
    of = lambda h: f"{pct(h[0])} (t {num(h[1], 1)})"
    return table(["Extra over an equal stretch, before costs", "2008 to 2016", "2017 to 2026", "Funds above zero"],
                 [[name, of(b["to_2016"]), of(b["from_2017"]), "{} of {}".format(*b["funds_above_zero"])] for name, b in baskets()])


def portfolio():
    p = read("class_portfolio.json")
    names = {"All": "All three together", "Equity": "Shares", "Bond": "Bonds", "Commodity": "Commodities"}
    rows = [[name, *(num(v[k]["sharpe"]) for k in ("rule", "hold", "trend")), pct(v["left"], 1), num(v["left_t"], 1)]
            for key, name in names.items() for v in [p["equal"][key]]]
    v = p["sized"]["All"]
    rows.append(["All three, sized by volatility", *(num(v[k]["sharpe"]) for k in ("rule", "hold", "trend")), pct(v["left"], 1), num(v["left_t"], 1)])
    return table(["Sharpe ratio, 2008 on", "Double 7's", "Holding", "Holding above the 200-day average", "Left of the rule, a year", "t"], rows)


def _sides(rows):
    """One row per length of the average: the rule's trades above it beside those below it."""
    both = lambda s, k, places: [pct(s["above"][k], places), pct(s["below"][k], places) if "below" in s else ""]
    return table(["Average of", "Average trade, above", "below", "Edge, above", "below", "Worst trade, above", "below"],
                 [["no average" if n == "0" else f"{n} days", *both(s, "mean", 2), *both(s, "edge", 2), *both(s, "worst", 1)] for n, s in rows.items()])


def averages_spy():
    return _sides(read("asked.json")["averages"]["SPY"])


def averages_shares():
    return _sides(read("asked.json")["averages"]["Equity"])


def mirror():
    return table(["Short, 2008 on, after costs", "Below the average: trades", "Average trade", "Ended in profit", "Above it: average trade"],
                 [[BASKETS[k], f"{s['below']['n']:,}", pct(s["below"]["mean"]), f"{s['below']['win']:.0%}", pct(s["above"]["mean"])]
                  for k, s in read("asked.json")["mirror"].items()])


def money():
    return table(["SPY, 2008 on, in", "Average trade", "Ended higher", "Edge over an equal stretch", "t, by month"],
                 [[k, pct(s["mean"]), f"{s['win']:.0%}", pct(s["edge"]), num(s["t"])] for k, s in read("asked.json")["currencies"].items()])


def before_1993():
    old = read("asked.json")["before_1993"]
    late = old["1982 to 1992"]
    rows = (("S&P 500 index, 1963 to 1992", old["index"]["1963 to 1992"]), ("24 big shares, 1963 to 1992", old["big shares"]["1963 to 1992"]),
            ("S&P 500 index, May 1982 to 1992", late["index"]), ("The same trades on the S&P 500 future", late["same trades on the future"]))
    return table(["Close fills, after costs, equal length", "Trades", "Edge, at the signal's close", "t", "Edge, one close later", "t"],
                 [[name, str(r["wait 0"]["n"]), *(f(r[w][k]) for w in ("wait 0", "wait 1") for f, k in ((pct, "edge"), (num, "t")))] for name, r in rows])


def near_the_close():
    c = read("asked.json")["close"]
    row = lambda name, s, same: [name, str(s["n"]), pct(s["mean"]), f"{s['win']:.0%}", same]
    return table(["SPY, November 2008 on, after costs", "Trades", "Average trade", "Ended higher", "Entries on the rule's own day"],
                 [row("The next open (judged)", c["next open"], "all"), row("The exact close (the book)", c["exact close"], "all"),
                  *(row(f"Decided {m} minutes before, filled at the close", c[f"min{m}"]["at the close"], f"{c[f'min{m}']['same_day']} of {c[f'min{m}']['of']}")
                    for m in (5, 10, 30))])


IDLE = {"SPY": "**No rule:** just hold SPY", "cash": "Double 7's, then nothing: the money sits in cash", "bills": "Double 7's, then Treasury bills",
        "SPY in uptrend": "Double 7's, then SPY whenever it is above its 200-day average", "trend alone": "**No Double 7's:** SPY when it is above its 200-day average, bills when it isn't",
        "RSI(4)": "Double 7's, then RSI(4) on SPY", "share funds": "Double 7's, then Double 7's on the 30 share funds", "share funds before costs": "The same as row 7, but before any costs",
        "GLD": "Double 7's, then gold (GLD)", "TLT": "Double 7's, then long US government bonds (TLT)"}
IDLE_MORE = {"TLT in uptrend": "Long US government bonds (TLT), above its average", "IEF": "7-10 year US government bonds (IEF)", "IEF in uptrend": "The same, above its average",
             "AGG": "US bonds of all kinds (AGG)", "AGG in uptrend": "The same, above its average", "LQD": "US company bonds (LQD)",
             "LQD in uptrend": "The same, above its average", "GLD in uptrend": "Gold, above its average", "DBC": "Commodities (DBC)",
             "DBC in uptrend": "The same, above its average", "EFA": "Shares outside the US (EFA)", "EFA in uptrend": "The same, above its average",
             "EEM": "Emerging markets (EEM)", "EEM in uptrend": "The same, above its average", "bond funds": "Double 7's on the 30 bond funds",
             "commodity funds": "Double 7's on the 30 commodity funds", "all funds": "Double 7's on all three groups"}


def _idle(rows, head, first):
    """The rows of idle_days.json, numbered so that the text can point at them."""
    found = read("idle_days.json")
    found = found["choices"] | {"share funds before costs": found["checks"]["share funds before costs"]}
    return table(["Row", head, "A year", "Worst fall", "Sharpe", "Sharpe to 2016", "Sharpe 2017 on"],
                 [[str(n), name, pct(r["all"]["a_year"], 1), pct(r["all"]["max_dd"], 0), *(num(r[p]["sharpe"]) for p in ("all", "to 2016", "2017 on"))]
                  for n, (key, name) in enumerate(rows.items(), first) for r in [found[key]]])


def idle_days():
    return _idle(IDLE, "What holds your money", 1)


def idle_days_more():
    return _idle(IDLE_MORE, "Double 7's on SPY, then", len(IDLE) + 1)


TABLES = {"idle_days": idle_days, "idle_days_more": idle_days_more, "averages_spy": averages_spy, "averages_shares": averages_shares, "mirror": mirror, "money": money, "before_1993": before_1993,
          "near_the_close": near_the_close,
          "winners": winners, "steps": steps, "costs": costs, "counting": counting, "halves": halves, "portfolio": portfolio,
          "book": book, "fills": fills, "judged": judged, "equal_length": equal_length, "holding": holding, "idle_money": idle_money, "trades": trades, "together": together, "travel": travel, "exits": exits, "waiting": waiting}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")                    # the minus sign, when the output is sent to a file
    print("\n\n".join(build() for build in TABLES.values()))
