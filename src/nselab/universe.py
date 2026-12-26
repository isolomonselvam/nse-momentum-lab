"""Point-in-time universe, defined only on data available at the time."""
import numpy as np


def liquidity_universe(panel, i, n=100, min_history=126, clean_window=126):
    """Indices of the n most-traded names on date i.

    Ranking is by trailing mean traded value, which is the liquidity screen we
    actually used. It is NOT historical index membership: no free source
    provides that, and this is the honest substitute.

    A name is ineligible if it has fewer than min_history sessions of data, or
    if it had an unexplained move of more than 25% within the last
    clean_window sessions (an unresolved corporate action poisons returns).
    """
    close = panel.close
    lo = max(0, i - clean_window + 1)
    window = close[lo:i + 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.abs(window[1:] / window[:-1] - 1.0)
    dirty = np.nansum(np.nan_to_num(r, nan=0.0) > 0.25, axis=0) > 0
    history = np.sum(np.isfinite(close[:i + 1]), axis=0)
    adv = np.nanmean(np.where(np.isfinite(panel.turnover[max(0, i - 125):i + 1]),
                              panel.turnover[max(0, i - 125):i + 1], np.nan), axis=0)
    eligible = np.where(np.isfinite(adv) & (history >= min_history) & (~dirty))[0]
    if len(eligible) <= n:
        return list(eligible)
    order = eligible[np.argsort(-adv[eligible])]
    return list(order[:n])
