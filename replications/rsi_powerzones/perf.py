"""I-041 as a portfolio: the strategy's daily returns and the usual statistics, beside buy-and-hold.

Each unit is half the capital (two units = fully invested); cash earns nothing. Units are marked to market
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


def stats(daily_returns):
    """CAGR, volatility, Sharpe and Sortino (rf = 0), max drawdown, Calmar, time invested."""
    r = daily_returns["ret"].to_numpy()
    dates = daily_returns["date"]
    years = (dates[-1] - dates[0]).days / 365.25
    growth = float(np.prod(1 + r))
    cagr = growth ** (1 / years) - 1 if years > 0 else float("nan")
    vol = float(r.std(ddof=1) * np.sqrt(DAYS))
    downside = float(np.sqrt(np.mean(np.minimum(r, 0) ** 2)) * np.sqrt(DAYS))
    mdd = float(drawdown(r).min())
    return {"cagr": cagr, "vol": vol, "sharpe": float(r.mean() * DAYS / vol) if vol else float("nan"),
            "sortino": float(r.mean() * DAYS / downside) if downside else float("nan"), "max_dd": mdd,
            "calmar": cagr / abs(mdd) if mdd else float("nan"), "invested": float(daily_returns["invested"].mean()),
            "growth": growth, "years": years}


def between(daily_returns, lo, hi):
    return daily_returns.filter(pl.col("date").is_between(lo, hi, closed="left"))
