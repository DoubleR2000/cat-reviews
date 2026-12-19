"""A strategy as a portfolio: its daily returns and the usual statistics, beside buy-and-hold.

In strategy_returns (I-041's trade model) each unit is half the capital (two units = fully invested); cash earns nothing. Units are marked to market
daily at a fixed weight (a daily-rebalanced approximation of holding the shares).
"""
import numpy as np
import polars as pl

DAYS = 252


def strategy_returns(daily, trades, cost_side, unit=0.5):
    """Daily returns of the strategy: `unit` of capital per unit held, a cost of `cost_side` per unit bought or sold."""
    d = daily.sort("date")
    dates = d["date"].to_list()
    ix = {x: i for i, x in enumerate(dates)}
    held = np.zeros(len(dates))           # units held after the close of day i
    traded = np.zeros(len(dates))         # units bought or sold at the close of day i
    for r in trades.iter_rows(named=True):
        buys = [ix[r["entry"]]] + ([ix[r["added"]]] if r["added"] else [])
        out = ix[r["exit"]]
        for b in buys:
            held[b:out] += 1
            traded[b] += 1
        traded[out] += len(buys)
    close = d["close"].to_numpy()
    day = np.concatenate([[0.0], close[1:] / close[:-1] - 1])
    weight_before = np.concatenate([[0.0], held[:-1]]) * unit
    ret = weight_before * day - traded * unit * cost_side
    return pl.DataFrame({"date": dates, "ret": ret, "invested": weight_before})


def buy_and_hold_returns(daily):
    d = daily.sort("date")
    return d.select("date", ret=(pl.col("close") / pl.col("close").shift(1) - 1).fill_null(0.0), invested=pl.lit(1.0))


def drawdown(ret):
    wealth = np.cumprod(1 + np.asarray(ret))
    return wealth / np.maximum.accumulate(wealth) - 1


def longest_drawdown_days(dates, dd):
    """Calendar days of the longest stretch below a previous high (to the last date if never recovered)."""
    longest, start = 0, None
    for d, x in zip(dates, dd):
        if x < 0 and start is None:
            start = d
        elif x >= 0 and start is not None:
            longest, start = max(longest, (d - start).days), None
    if start is not None:
        longest = max(longest, (dates[-1] - start).days)
    return longest


def trade_stats(net, slip_base=0.0):
    """Per-trade statistics on net returns; break_even_slip = extra cost a side that takes the mean to `slip_base`."""
    x = np.asarray(net)
    wins, losses = x[x > 0], x[x <= 0]
    streak = run = 0
    for v in x:
        run = run + 1 if v <= 0 else 0
        streak = max(streak, run)
    return {"profit_factor": float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf"),
            "avg_win": float(wins.mean()) if len(wins) else float("nan"),
            "avg_loss": float(losses.mean()) if len(losses) else float("nan"),
            "worst_trade": float(x.min()), "best_trade": float(x.max()), "max_losing_streak": streak,
            "break_even_slip": float((x.mean() - slip_base) / 2)}


def stats(daily_returns):
    """CAGR, volatility, Sharpe and Sortino (rf = 0), max drawdown, Calmar, time invested, best and worst
    calendar year, longest drawdown in days, Ulcer index (root mean square drawdown)."""
    r = daily_returns["ret"].to_numpy()
    dates = daily_returns["date"]
    years = (dates[-1] - dates[0]).days / 365.25
    growth = float(np.prod(1 + r))
    cagr = growth ** (1 / years) - 1 if years > 0 else float("nan")
    vol = float(r.std(ddof=1) * np.sqrt(DAYS))
    downside = float(np.sqrt(np.mean(np.minimum(r, 0) ** 2)) * np.sqrt(DAYS))
    dd = drawdown(r)
    mdd = float(dd.min())
    yearly = (daily_returns.group_by(year=pl.col("date").dt.year()).agg(y=(1 + pl.col("ret")).product() - 1)["y"])
    return {"best_year": float(yearly.max()), "worst_year": float(yearly.min()),
            "longest_dd_days": longest_drawdown_days(dates, dd), "ulcer": float(np.sqrt(np.mean(dd ** 2))),
            "cagr": cagr, "vol": vol, "sharpe": float(r.mean() * DAYS / vol) if vol else float("nan"),
            "sortino": float(r.mean() * DAYS / downside) if downside else float("nan"), "max_dd": mdd,
            "calmar": cagr / abs(mdd) if mdd else float("nan"), "invested": float(daily_returns["invested"].mean()),
            "growth": growth, "years": years}


def entry_overlap(trades_by_market, anchor, since):
    """How far the other markets' trades are separate events, from `since` on.

    trades_by_market: {ticker: frame with an `entry` date column}. Returns the other markets' trade count, the
    number of distinct (Monday-start) weeks they enter in, and the share of them entered in a week the `anchor`
    market also entered. Markets that fall together trade together, so many trades can be few events.
    """
    weeks = lambda t: t.filter(pl.col("entry") >= since)["entry"].dt.truncate("1w")
    anchor_weeks = weeks(trades_by_market[anchor]).to_list()
    others = pl.concat([weeks(t) for k, t in trades_by_market.items() if k != anchor])
    return {"trades": others.len(), "weeks": others.n_unique(),
            "in_anchor_weeks": float(others.is_in(anchor_weeks).mean())}


def between(daily_returns, lo, hi):
    return daily_returns.filter(pl.col("date").is_between(lo, hi, closed="left"))
