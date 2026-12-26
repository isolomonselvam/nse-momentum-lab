"""Corporate action detection, by evidence rather than by shape.

The lesson this module encodes: a round ratio is not evidence of a split.
A penny stock moving from 5 paise to 10 paise is a circuit move, and reading
it as a 2:1 bonus divides the whole history by two and manufactures a loss.
Three pieces of evidence are required before a move is treated as an action:

1. Only a fall can be a split or bonus. Consolidations exist but are rare and
   are not inferred here.
2. Market-wide stress days are exempt. A crash is not a bonus.
3. The traded quantity must be consistent with the new share count. After a
   1:1 bonus the number of shares doubles, so the day's traded quantity should
   jump by a comparable factor.
"""
import numpy as np

# Ratios a real split or bonus produces: 1:1 = 2, 1:2 = 3, 1:5 = 6 ...
_NICE = [1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 10.0, 11.0, 20.0]


def _nice_ratio(factor, tol=0.015):
    for n in _NICE:
        if abs(factor / n - 1.0) < tol:
            return n
    return None


def classify_event(prev_close, close, market_return, prev_volume, volume):
    """Return (factor, reason). factor is the price divisor, or None if not an action.

    prev_close/close are the raw closes around the move. market_return is the
    cross-sectional median return on the day. prev_volume/volume are the traded
    quantities either side.
    """
    if not (np.isfinite(prev_close) and np.isfinite(close)) or prev_close <= 0:
        return None, "missing"
    q = close / prev_close
    if q >= 0.75:
        return None, "not a fall"
    if np.isfinite(market_return) and market_return <= -0.03:
        return None, "market-wide stress day"
    factor = 1.0 / q
    nice = _nice_ratio(factor)
    if nice is None:
        return None, "ratio is not a known action"
    if np.isfinite(prev_volume) and np.isfinite(volume) and prev_volume > 0:
        vol_ratio = volume / prev_volume
        if vol_ratio < 0.5 * nice:
            return None, "traded quantity does not support the share count change"
    return nice, "split or bonus"


def detect_adjustments(panel, market_returns=None, stress_returns=None):
    """Scan every series for corporate actions. Returns a list of (isin, index, factor).

    A day counts as market-wide stress only when the decline is broad, not when
    one stock fell: breadth is the number of names down more than 5%, and it must
    clear both an absolute floor and a share of the panel.
    """
    close = panel.close
    n_d, n_i = close.shape
    if market_returns is None:
        with np.errstate(invalid="ignore", divide="ignore"):
            r = close[1:] / close[:-1] - 1.0
        market_returns = np.concatenate([[0.0], np.nanmedian(r, axis=1)])
        falling = np.concatenate([[0], np.nansum(r < -0.05, axis=1)])
        breadth = max(20, int(0.10 * n_i))
        stress_returns = (market_returns <= -0.03) & (falling >= breadth)
    out = []
    for j in range(n_i):
        for i in range(1, n_d):
            if not np.isfinite(close[i, j]) or not np.isfinite(close[i - 1, j]):
                continue
            q = close[i, j] / close[i - 1, j]
            if q > 0.75 or q <= 0:
                continue
            # only a broad, evidence-backed stress day is passed through;
            # a single stock falling is not a market event
            mr = -1.0 if (stress_returns is not None and stress_returns[i]) else 0.0
            factor, _ = classify_event(close[i - 1, j], close[i, j], mr,
                                       panel.turnover[i - 1, j], panel.turnover[i, j])
            if factor:
                out.append((panel.isins[j], i, factor))
    return out


def apply_adjustments(panel, adjustments):
    """Return a copy of the close array with history before each event divided by its factor."""
    adj = panel.close.copy()
    by_isin = {}
    for isin, i, factor in adjustments:
        by_isin.setdefault(isin, []).append((i, factor))
    for isin, events in by_isin.items():
        j = panel.isins.index(isin)
        for i, factor in sorted(events):
            adj[:i, j] = adj[:i, j] / factor
    return adj
