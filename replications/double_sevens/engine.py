"""I-073 Double 7's: the trade rule, its exits and fills, and the judged statistics (PLAN.md). Arrays in, numbers out.

Bars are numpy arrays of one market, oldest first. A trade is (i, j): signal bar i (entry), signal bar j (exit).
Fills turn a trade into a return:
    close:     close[j] / close[i] - 1                      (the book)
    next_open: open[j+1] / open[i+1] - 1                    (judged on Lines 1 and 3; a trade with j last is dropped)
    worst:     low[j] / high[i] - 1                         (every entry at the signal bar's high, every exit at the low)
"""
import numpy as np


def sma(x, n):
    """Simple moving average of the last n values, today included; NaN before n values exist."""
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        c = np.cumsum(np.insert(x, 0, 0.0))
        out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def rolling_min(x, n):
    """Lowest of the last n values, today included; NaN before n values exist."""
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = np.lib.stride_tricks.sliding_window_view(x, n).min(axis=1)
    return out


def rolling_max(x, n):
    return -rolling_min(-np.asarray(x, float), n)


TIE = 1e-9          # adding dividends moves equal closes apart in the 16th digit; this keeps them equal


def at_low(close, n=7):
    """Bars where the close is at or below each of the last n closes (today included)."""
    return np.asarray(close, float) <= rolling_min(close, n) * (1 + TIE)


def at_high(close, n=7):
    """Bars where the close is at or above each of the last n closes (today included)."""
    return np.asarray(close, float) >= rolling_max(close, n) * (1 - TIE)


def wilder_rsi(close, n=2):
    """Wilder's RSI, seeded with the plain average of the first n changes; NaN before that."""
    close = np.asarray(close, float)
    d = np.diff(close)
    out = np.full(len(close), np.nan)
    if len(d) < n:
        return out
    up, dn = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    g, l = up[:n].mean(), dn[:n].mean()
    for k in range(n, len(d) + 1):
        if k > n:
            g, l = (g * (n - 1) + up[k - 1]) / n, (l * (n - 1) + dn[k - 1]) / n
        out[k] = 100.0 if l == 0 else 100 - 100 / (1 + g / l)
    return out


def atr(high, low, close, n=20):
    """Average true range: the simple average of the last n true ranges."""
    high, low, close = (np.asarray(a, float) for a in (high, low, close))
    prev = np.insert(close[:-1], 0, np.nan)
    tr = np.nanmax(np.vstack([high - low, np.abs(high - prev), np.abs(low - prev)]), axis=0)
    return sma(tr, n)


def entries_ok(close, trend, n=7):
    """Bars at an n-day closing low while `trend` is True."""
    return np.asarray(trend, bool) & at_low(close, n)


def book_exit_flags(close, n=7):
    """Bars at an n-day closing high."""
    return at_high(close, n)


def first_after(flags, i, last=None):
    """First index k > i with flags[k]; None when there is none (by `last`, inclusive, when given)."""
    hits = np.flatnonzero(flags[i + 1:(None if last is None else last + 1)])
    return int(i + 1 + hits[0]) if len(hits) else None


def run(entry, exit_at):
    """One position at a time: enter on the first entry bar while flat; exit at exit_at(i) (an index > i, or None
    when the trade is still open at the last bar, which is then left out). No new entry on the exit bar."""
    entry = np.asarray(entry, bool)
    out, i = [], 0
    while True:
        hits = np.flatnonzero(entry[i:])
        if not len(hits):
            return out
        i = int(i + hits[0])
        j = exit_at(i)
        if j is None:
            return out
        out.append((i, j))
        i = j + 1


def trades(close, trend, n_in=7, n_out=7):
    """Double N: enter on an n_in-day closing low in trend, leave on the first later n_out-day closing high."""
    flags = book_exit_flags(close, n_out)
    return run(entries_ok(close, trend, n_in), lambda i: first_after(flags, i))


def returns(trades_, bars, fill, cost_side=0.0):
    """One net return per trade (cost charged on both sides); next_open drops a trade whose exit bar is the last."""
    o, h, l, c = bars["open"], bars["high"], bars["low"], bars["close"]
    out = []
    for i, j in trades_:
        if fill == "close":
            r = c[j] / c[i] - 1
        elif fill == "next_open":
            if j + 1 >= len(o):
                continue
            r = o[j + 1] / o[i + 1] - 1
        elif fill == "worst":
            r = l[j] / h[i] - 1
        else:
            raise ValueError(fill)
        out.append(r - 2 * cost_side)
    return np.array(out)


def baseline(bars, trend, h, fill, keep=None):
    """Every trend day's return over h bars, filled as the trades are (gross: the trades carry the cost).
    close: close[d+h]/close[d] - 1 · next_open: open[d+1+h]/open[d+1] - 1. `keep` limits the days (a bool mask)."""
    trend = np.asarray(trend, bool) if keep is None else np.asarray(trend, bool) & np.asarray(keep, bool)
    days = np.flatnonzero(trend)
    if fill == "close":
        c = bars["close"]
        days = days[days + h < len(c)]
        return c[days + h] / c[days] - 1
    if fill == "next_open":
        o = bars["open"]
        days = days[days + 1 + h < len(o)]
        return o[days + 1 + h] / o[days + 1] - 1
    raise ValueError(fill)


def welch_t(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float((a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def overlapping_welch_t(net, base, days, h):
    """welch_t with the yardstick's overlap counted: stretches of `h` bars that begin on nearby `days` (bar numbers)
    share most of their days, so together they say less than as many separate ones."""
    net, base = np.asarray(net, float), np.asarray(base, float)
    u = np.zeros(int(days[-1] - days[0]) + 1)
    u[np.asarray(days) - days[0]] = base - base.mean()
    shared = (u * u).sum() + 2 * sum((u[k:] * u[:-k]).sum() for k in range(1, h))
    return float((net.mean() - base.mean()) / np.sqrt(net.var(ddof=1) / len(net) + shared / len(base) ** 2))


TRADEABLE_EDGE, MIN_TRADES = 0.002, 30


def verdict(edge, tstat, n, bar):
    """The verdict lines in PLAN.md."""
    if n < MIN_TRADES:
        return "too few trades"
    if edge >= TRADEABLE_EDGE and tstat >= bar:
        return "Tradeable"
    return "Marginal" if edge > 0 else "Avoid"


def clustered_t(excess, groups):
    """t of the mean of `excess` with a cluster-robust standard error (CR1: clusters summed, G/(G-1) corrected).

    Trades that share a cluster (an entry week) count as one draw, not as many."""
    e = np.asarray(excess, float)
    g = np.asarray(groups)
    u = e - e.mean()
    labels, idx = np.unique(g, return_inverse=True)
    sums = np.bincount(idx, weights=u)
    G, n = len(labels), len(e)
    var = (sums ** 2).sum() / n ** 2 * G / (G - 1)
    return float(e.mean() / np.sqrt(var))


def overlap_t(excess, dates, months=3):
    """t of the mean of `excess` when trades of the same month, and of the next `months` months, can move together
    (monthly sums, Newey-West weights). The strictest count used here: many trades in one month are about one draw."""
    e = np.asarray(excess, float)
    m = np.asarray(dates).astype("datetime64[M]").astype(int)
    sums = np.bincount(m - m.min(), weights=e - e.mean())
    var = (sums ** 2).sum() + 2 * sum((1 - k / (months + 1)) * (sums[k:] * sums[:-k]).sum() for k in range(1, months + 1))
    return float(e.mean() * len(e) / np.sqrt(var))


def iso_week(dates):
    """'YYYY-Www' of each date (numpy datetime64[D] or datetime.date)."""
    import datetime as _dt
    out = []
    for d in dates:
        if not isinstance(d, _dt.date):
            d = d.astype("datetime64[D]").astype(object)
        y, w, _ = d.isocalendar()
        out.append(f"{y}-W{w:02d}")
    return np.array(out)
