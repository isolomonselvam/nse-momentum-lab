"""The market proxy.

This must be indexed by TIME. The first version of this code computed the
proxy across stocks instead of across time, which produced a signal that was
noise and a regime filter that did nothing sensible.
"""
import numpy as np


def equal_weight_index(panel, mask):
    """Equal-weight price index of the names flagged in `mask`.

    mask: boolean array (n_dates, n_isins). Returns an array of length n_dates,
    one value per date, starting at 1.0. Each day's return is the mean return
    of the flagged names that traded both days.
    """
    close = panel.close
    n_d = close.shape[0]
    index = np.ones(n_d, dtype=np.float64)
    for i in range(1, n_d):
        with np.errstate(invalid="ignore", divide="ignore"):
            r = close[i] / close[i - 1] - 1.0
        ok = mask[i] & np.isfinite(r)
        index[i] = index[i - 1] * (1.0 + (r[ok].mean() if ok.any() else 0.0))
    return index
