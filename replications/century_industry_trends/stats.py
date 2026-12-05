"""The statistics of the paper's Table 1, from daily returns and yyyymmdd dates.

Annualised with 252 days a year. Before 1952 the NYSE also traded on Saturdays,
so this slightly understates early volatility; the paper does not say what it used.
"""
import numpy as np

DAYS = 252


def table(r, dates, mkt, rf):
    alpha, alpha_t, beta, beta_t = alpha_beta(r, mkt, rf)
    return {
        "IRR": irr(r, dates), "Volatility": vol(r), "Sharpe": sharpe(r), "Sharpe (excess)": sharpe(r - rf),
        "Sortino": sortino(r), "MDD": max_drawdown(r),
        "Hit daily": hit(r), "Hit monthly": hit(period_returns(r, dates // 100)),
        "Hit yearly": hit(period_returns(r, dates // 10000)),
        "Skew daily": skew(r), "Skew monthly": skew(period_returns(r, dates // 100)),
        "Skew yearly": skew(period_returns(r, dates // 10000)),
        "Alpha": alpha, "Alpha t": alpha_t, "Beta": beta, "Beta t": beta_t,
        "Worst day": (r.min(), int(dates[r.argmin()])), "Best day": (r.max(), int(dates[r.argmax()])),
    }


def irr(r, dates):
    years = (_day(dates[-1]) - _day(dates[0])).days / 365.25
    return np.prod(1 + r) ** (1 / years) - 1


def vol(r):
    return r.std(ddof=1) * np.sqrt(DAYS)


def sharpe(r):
    return r.mean() * DAYS / vol(r)


def sortino(r):
    downside = np.sqrt(np.mean(np.minimum(r, 0) ** 2)) * np.sqrt(DAYS)
    return r.mean() * DAYS / downside


def max_drawdown(r):
    wealth = np.cumprod(1 + r)
    return float(np.max(1 - wealth / np.maximum.accumulate(wealth)))


def hit(r):
    return float(np.mean(r > 0))


def skew(r):
    d = r - r.mean()
    return float(np.mean(d ** 3) / np.mean(d ** 2) ** 1.5)


def period_returns(r, keys):
    """Compounded return of each run of equal keys (months, years)."""
    edges = np.flatnonzero(np.diff(keys)) + 1
    return np.array([np.prod(1 + chunk) - 1 for chunk in np.split(r, edges)])


def alpha_beta(r, mkt, rf):
    """Eq. 13 on daily excess returns; alpha annualised; t-stats Newey-West."""
    y, x = r - rf, mkt - rf
    X = np.column_stack([np.ones_like(x), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    se = newey_west_se(X, y - X @ coef)
    return coef[0] * DAYS, coef[0] / se[0], coef[1], coef[1] / se[1]


def newey_west_se(X, e, lags=None):
    n = len(e)
    lags = int(4 * (n / 100) ** (2 / 9)) if lags is None else lags
    xe = X * e[:, None]
    S = xe.T @ xe
    for k in range(1, lags + 1):
        g = xe[k:].T @ xe[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(X.T @ X)
    return np.sqrt(np.diag(inv @ S @ inv))


def _day(yyyymmdd):
    import datetime
    d = int(yyyymmdd)
    return datetime.date(d // 10000, d // 100 % 100, d % 100)
