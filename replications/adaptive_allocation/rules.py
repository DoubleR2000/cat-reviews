"""I-065 Adaptive Asset Allocation (Butler, Philbrick & Gordillo 2016, Fig 35.7): the rules.

At each month's last close, rank the assets by their return over `mom_days`, keep the top `top_n`, weight them
from the covariance of the last `cov_days` daily returns, and trade at the close `lag` days later. Between trades
the weights drift with prices. Prices are total-return closes in one wide frame: date, then one column per asset.
"""
import numpy as np
import polars as pl
from scipy.optimize import minimize
from scipy.stats import norm

CRUMB = 0.0005                                # a weight under 0.05% is the solver's leftover, not a holding


def signal_dates(dates):
    """The last trading day of each month in `dates`."""
    d = pl.DataFrame({"date": dates})
    return d.group_by(month=pl.col("date").dt.truncate("1mo")).agg(pl.col("date").max()).sort("date")["date"].to_list()


def assets(closes):
    return [c for c in closes.columns if c != "date"]


def window(closes, on, days):
    """The last `days` + 1 closes up to and including `on` (None if the history is shorter)."""
    end = closes["date"].search_sorted(on, side="right")       # rows dated on or before `on`
    return closes.slice(end - days - 1, days + 1) if end > days else None


def top(closes, on, n, lookback):
    """The `n` assets with the highest return over the last `lookback` days, best first. An asset with any
    missing close in the window (not yet trading) is not ranked."""
    w = window(closes, on, lookback)
    growth = {a: w[a][-1] / w[a][0] for a in assets(closes) if w[a].null_count() == 0}
    return sorted(growth, key=growth.get, reverse=True)[:n]


def covariance(closes, on, names, days, vol_days=None, mean_age=None):
    """Covariance of the last `days` daily returns; with `vol_days`, the correlations of the last `days` scaled
    by the volatilities of the last `vol_days` (the authors' 2012 reading: 6-month correlations, 60-day vol).
    With `mean_age`, each day is weighted by a decay chosen so that the average weighted day is `mean_age` days
    old (exponential weighting, newest day heaviest)."""
    w = window(closes, on, days).select(names).to_numpy()
    r = w[1:] / w[:-1] - 1
    if mean_age is None:
        cov = np.cov(r, rowvar=False).reshape(len(names), len(names))
    else:
        cov = np.cov(r, rowvar=False, aweights=decay_weights(len(r), mean_age)).reshape(len(names), len(names))
    if vol_days is None:
        return cov
    sd = np.sqrt(np.diag(cov))
    recent = r[-vol_days:].std(axis=0, ddof=1)
    return cov / np.outer(sd, sd) * np.outer(recent, recent)


def decay_weights(n, mean_age):
    """Weights for n days, oldest first, falling by mean_age / (mean_age + 1) a day into the past."""
    keep = mean_age / (mean_age + 1)
    return keep ** np.arange(n - 1, -1, -1)


def mva(cov):
    """Varadi's Minimum Variance Algorithm (CSSA, April 2013, as in his spreadsheet): each fund's average
    covariance with all funds (its own variance included) is turned into a normal score, 1 - N(z), so funds that
    move least with the rest score highest; those scores, as shares, are multiplied by inverse-variance shares
    and rescaled to sum to 1."""
    avg = cov.mean(axis=1)
    spread = avg.std(ddof=1)
    score = 1 - norm.cdf((avg - avg.mean()) / spread) if spread > 0 else np.ones(len(cov))
    w = score / score.sum() * (1 / np.diag(cov)) / (1 / np.diag(cov)).sum()
    return w / w.sum()


def equal(cov):
    return np.full(len(cov), 1 / len(cov))


def inverse_vol(cov):
    x = 1 / np.sqrt(np.diag(cov))
    return x / x.sum()


def min_variance(cov):
    """Long-only weights summing to 1 with the lowest portfolio variance."""
    n = len(cov)
    scale = np.trace(cov) / n                     # the solver behaves on numbers near 1
    found = minimize(lambda w: w @ (cov / scale) @ w, equal(cov), method="SLSQP", bounds=[(0, 1)] * n,
                     constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}], options={"ftol": 1e-12})
    if not found.success:
        raise RuntimeError(f"minimum variance did not solve: {found.message}")
    w = np.clip(found.x, 0, None)
    return w / w.sum()


def vol_sized(cov, daily_risk=0.01):
    """The book's naive risk parity (Fig 35.3, 35.6): each of the n assets gets 1/n of the capital sized to
    `daily_risk` volatility a day; if that asks for more than 100% in all, everything is scaled down to 100%.
    The rest is cash."""
    raw = daily_risk / np.sqrt(np.diag(cov)) / len(cov)
    return raw / max(raw.sum(), 1.0)


def capped_to_vol(w, cov, annual_target, days=252):
    """Scale weights down so the portfolio's expected volatility is at most `annual_target`; never up."""
    vol = float(np.sqrt(w @ cov @ w * days))
    return w * min(1.0, annual_target / vol) if vol > 0 else w


WEIGHERS = {"equal": equal, "inverse_vol": inverse_vol, "min_variance": min_variance, "vol_sized": vol_sized,
            "mva": mva}


def week_ends(dates):
    """The last trading day of each week in `dates`."""
    d = pl.DataFrame({"date": dates})
    return d.group_by(week=pl.col("date").dt.truncate("1w")).agg(pl.col("date").max()).sort("date")["date"].to_list()


def schedule(closes, top_n, mom_days, cov_days, weigher, dates=None, vol_target=None, vol_days=None,
             mean_age=None):
    """{signal date: {asset: weight}} for every signal date with enough history.

    vol_target: if given, the weights are scaled down to that annual volatility (no leverage)."""
    need = max(mom_days, cov_days)
    out = {}
    for on in signal_dates(closes["date"]) if dates is None else dates:
        if window(closes, on, need) is None:
            continue
        names = top(closes, on, top_n, mom_days)
        cov = covariance(closes, on, names, cov_days, vol_days, mean_age)
        w = WEIGHERS[weigher](cov)
        if vol_target is not None:
            w = capped_to_vol(w, cov, vol_target)
        out[on] = dict(zip(names, (float(x) for x in w)))
    return out


def without_crumbs(targets):
    """`targets` with every weight under CRUMB set to nothing: what an account would hold."""
    return {d: {a: (w if w >= CRUMB else 0.0) for a, w in t.items()} for d, t in targets.items()}


def trades(closes, targets):
    """One row per fund and month: bought at the close after a signal, sold at the close after the next one. `ret` is before costs."""
    days, price = closes["date"].to_list(), {a: closes[a].to_list() for a in assets(closes)}
    signals = sorted(targets)
    rows = []
    for signal, following in zip(signals, signals[1:]):
        i, j = days.index(signal) + 1, days.index(following) + 1
        rows += [{"market": a, "signal": signal, "entry": days[i], "exit": days[j], "weight": w, "ret": price[a][j] / price[a][i] - 1,
                  "signal_close": price[a][i - 1], "entry_close": price[a][i], "exit_close": price[a][j]}
                 for a, w in targets[signal].items() if w >= CRUMB]
    return pl.DataFrame(rows)


def backtest(closes, targets, cost_side, lag=1, opens=None, worst=None, cash=None):
    """Daily returns of trading to `targets` ({signal date: {asset: weight}}) on the day `lag` days later.

    The return of day i is earned on the weights held after day i-1's close; a trade pays `cost_side` on each
    unit of weight bought or sold. Cash (weights summing below 1) earns nothing, or with `cash` (one daily rate
    per row of `closes`) earns that day's rate. By default the trade is at the
    close. `opens` (a frame like `closes`): trade at that day's open instead. `worst` ((highs, lows), frames
    like `closes`): trade at the close's weights but buy at the day's high and sell at its low.
    """
    names = assets(closes)
    if cash is not None and opens is not None:
        raise ValueError("cash interest is only modelled for close fills")
    cash = np.zeros(closes.height) if cash is None else np.asarray(cash, dtype=float)
    px = closes.select(names).to_numpy()
    day_ret = np.vstack([np.zeros(len(names)), px[1:] / px[:-1] - 1])
    missing = np.isnan(day_ret)                   # an asset not trading yet (its closes are null)
    day_ret[missing] = 0.0
    if opens is not None:
        op = opens.select(names).to_numpy()
        overnight = np.vstack([np.zeros(len(names)), op[1:] / px[:-1] - 1])
        intraday = px / op - 1
    if worst is not None:
        buy_extra = worst[0].select(names).to_numpy() / px - 1
        sell_extra = 1 - worst[1].select(names).to_numpy() / px
    dates = closes["date"].to_list()
    trade_on = {}
    for on, w in targets.items():
        i = dates.index(on) + lag
        if i < len(dates):
            trade_on[i] = np.array([w.get(a, 0.0) for a in names])
    held = np.zeros(len(names))
    ret, turnover = np.zeros(len(dates)), np.zeros(len(dates))
    for i in range(len(dates)):
        if i in trade_on and opens is not None:
            night = held @ overnight[i]
            at_open = held * (1 + overnight[i]) / (1 + night) if held.sum() else held
            turnover[i] = np.abs(trade_on[i] - at_open).sum()
            day = trade_on[i] @ intraday[i]
            ret[i] = (1 + night) * (1 + day) - 1 - turnover[i] * cost_side  # cost as the close fill charges it
            held = trade_on[i] * (1 + intraday[i]) / (1 + day) if trade_on[i].sum() else trade_on[i]
            continue
        if (held[missing[i]] != 0).any():
            raise ValueError(f"a held asset has no price on {dates[i]}")
        ret[i] = held @ day_ret[i] + (1 - held.sum()) * cash[i]
        grown = held * (1 + day_ret[i])
        held = grown / (1 + ret[i]) if held.sum() else grown
        if i in trade_on:
            delta = trade_on[i] - held
            turnover[i] = np.abs(delta).sum()
            ret[i] -= turnover[i] * cost_side
            if worst is not None:
                ret[i] -= np.clip(delta, 0, None) @ buy_extra[i] + np.clip(-delta, 0, None) @ sell_extra[i]
            held = trade_on[i]
    return pl.DataFrame({"date": dates, "ret": ret, "turnover": turnover, "invested": np.full(len(dates), 1.0)})
