"""Daily portfolio returns from end-of-day weights (paper, section 4).

The weight set at day t's close earns day t+1's return. What is not invested earns
the 1-month T-bill; exposure above 100% is borrowed at the same rate.
"""
import numpy as np


def portfolio_returns(weights, asset_returns, rf):
    held = weights[:-1]
    invested = (held * np.nan_to_num(asset_returns[1:])).sum(axis=1)
    cash = (1 - held.sum(axis=1)) * rf[1:]
    return np.concatenate([[0.0], invested + cash])
