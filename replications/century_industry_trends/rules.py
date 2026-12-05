"""The trading rules of Zarattini & Antonacci, "A Century of Profitable Industry Trends"
(SSRN 4857230, version 2025-10-02), equations 3-12.

Prices are T x N arrays, one column per asset; NaN means not tradable that day.
Everything known at the close of day t is used at day t; nothing later.
"""
from dataclasses import dataclass, field

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ATR_PER_ABS_CHANGE = 1.4          # eq. 3: ATR ~ 1.4 x mean absolute daily change
UP_DAYS, DOWN_DAYS, K = 20, 40, 2
VOL_DAYS, TARGET_VOL, MAX_LEVERAGE = 14, 0.015, 2.0


@dataclass(frozen=True)
class Options:
    """Choices the paper leaves open. Defaults are the standard reading."""
    ema: str = "span"             # "span": alpha = 2/(n+1); "wilder": alpha = 1/n
    vol_ddof: int = 1             # sample (1) or population (0) volatility
    n_assets: int | str | None = None   # N in 1.5%/N; None = all columns; "active" = those with data that day
    max_leverage: float | None = MAX_LEVERAGE   # None = no cap (like for like with a RealTest run that has none)


@dataclass
class TradeState:
    in_trade: np.ndarray
    stop: np.ndarray
    entries: list = field(default_factory=list)   # {"t", "j", "by"}
    exits: list = field(default_factory=list)


@dataclass
class Run:
    state: TradeState
    weights: np.ndarray

    @property
    def in_trade(self):
        return self.state.in_trade


def run(price, returns=None, opts=Options()):
    returns = simple_returns(price) if returns is None else returns
    upper, lower = bands(price, opts.ema)
    state = trade_states(price, upper, lower, opts.ema)
    n_assets = opts.n_assets or price.shape[1]
    if n_assets == "active":
        n_assets = np.maximum(np.isfinite(returns).sum(axis=1, keepdims=True), 1)
    return Run(state, weights(state.in_trade, returns, n_assets, TARGET_VOL, opts.vol_ddof, opts.max_leverage))


def bands(price, ema_mode="span"):
    """Eq. 7 and 11: enter on the tighter upper band, stop on the tighter lower band."""
    upper = np.minimum(donchian_up(price, UP_DAYS), keltner_up(price, UP_DAYS, K, ema_mode))
    lower = np.maximum(donchian_down(price, DOWN_DAYS), keltner_down(price, DOWN_DAYS, K, ema_mode))
    return upper, lower


def trade_states(price, upper, lower, ema_mode="span"):
    """Eq. 7 entry (close >= yesterday's upper band) and eq. 12 ratcheted stop
    (exit on a close below yesterday's stop; the stop never moves down)."""
    T, N = price.shape
    in_trade = np.zeros((T, N), dtype=bool)
    stop = np.full((T, N), np.nan)
    stop_by = np.full(N, "", dtype=object)
    state = TradeState(in_trade, stop)
    don_up, kel_up = donchian_up(price, UP_DAYS), keltner_up(price, UP_DAYS, K, ema_mode)
    don_dn, kel_dn = donchian_down(price, DOWN_DAYS), keltner_down(price, DOWN_DAYS, K, ema_mode)
    for t in range(1, T):
        p, was = price[t], in_trade[t - 1]
        with np.errstate(invalid="ignore"):
            exit_now = was & (p < stop[t - 1])
            hold = was & ~exit_now & np.isfinite(p)
            enter = ~was & (p >= upper[t - 1]) & np.isfinite(lower[t])
            raised = hold & (lower[t] > stop[t - 1])
        for j in np.flatnonzero(exit_now):
            state.exits.append({"t": t, "j": j, "by": stop_by[j]})
        for j in np.flatnonzero(enter):
            state.entries.append({"t": t, "j": j, "by": "donchian" if don_up[t - 1, j] <= kel_up[t - 1, j] else "keltner"})
        lower_by = np.where(don_dn[t] >= kel_dn[t], "donchian", "keltner")
        stop_by = np.where(raised | enter, lower_by, stop_by)
        stop[t] = np.where(hold, np.fmax(stop[t - 1], lower[t]), np.nan)
        stop[t] = np.where(enter, lower[t], stop[t])
        in_trade[t] = hold | enter
    return state


def weights(in_trade, returns, n_assets, target=TARGET_VOL, ddof=1, max_leverage=MAX_LEVERAGE):
    """Eq. 8-10: each held asset gets (target/N) / its 14-day vol; total capped at max_leverage (200%)."""
    sigma = rolling(returns, VOL_DAYS, lambda w: w.std(axis=-1, ddof=ddof))
    with np.errstate(divide="ignore", invalid="ignore"):
        raw = np.where(in_trade, (target / n_assets) / sigma, 0.0)
    raw = np.nan_to_num(raw, nan=0.0, posinf=0.0)
    if max_leverage is None:
        return raw
    total = raw.sum(axis=1, keepdims=True)
    return np.where(total > max_leverage, raw * max_leverage / np.where(total == 0, 1, total), raw)


def keltner_up(price, n, k, ema_mode="span"):
    return ema(price, n, ema_mode) + ATR_PER_ABS_CHANGE * k * mean_abs_change(price, n)


def keltner_down(price, n, k, ema_mode="span"):
    return ema(price, n, ema_mode) - ATR_PER_ABS_CHANGE * k * mean_abs_change(price, n)


def donchian_up(price, n):
    return rolling(price, n, lambda w: w.max(axis=-1))


def donchian_down(price, n):
    return rolling(price, n, lambda w: w.min(axis=-1))


def mean_abs_change(price, n):
    change = np.vstack([np.full((1, price.shape[1]), np.nan), np.abs(np.diff(price, axis=0))])
    return rolling(change, n, lambda w: w.mean(axis=-1))


def ema(price, n, mode="span"):
    """Exponential average that restarts after a gap (an asset with no data yet)."""
    alpha = 2 / (n + 1) if mode == "span" else 1 / n
    out = np.full(price.shape, np.nan)
    prev = np.full(price.shape[1], np.nan)
    for t in range(price.shape[0]):
        x = price[t]
        prev = np.where(np.isnan(prev), x, alpha * x + (1 - alpha) * prev)
        prev = np.where(np.isnan(x), np.nan, prev)
        out[t] = prev
    return out


def rolling(x, n, reduce):
    """reduce() over the last n rows, inclusive; NaN until n values exist (or if any is NaN)."""
    out = np.full(x.shape, np.nan)
    if x.shape[0] >= n:
        out[n - 1:] = reduce(sliding_window_view(x, n, axis=0))   # window on the last axis
    return out


def simple_returns(price):
    r = np.full(price.shape, np.nan)
    r[1:] = price[1:] / price[:-1] - 1
    return r
