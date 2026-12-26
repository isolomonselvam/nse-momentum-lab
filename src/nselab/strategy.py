"""The strategy specification and its ranking.

The spec carries the filters as explicit flags, and `describe()` is the only
place a label comes from. A label that contradicts the flags raises: that is
how a strategy ends up being reported as something it never was.
"""
from dataclasses import dataclass, field
import numpy as np

UNFILTERED_WORDS = ("no filter", "unfiltered", "no trend", "regime-free", "no trend filter")


@dataclass
class StrategySpec:
    top_n: int = 10
    fast: int = 21          # skip the most recent month (21 sessions)
    slow: int = 231         # 12 months back
    use_per_stock_trend: bool = True
    use_market_regime: bool = False
    sma_window: int = 200
    label: str = field(default="")

    def describe(self):
        parts = []
        if self.use_per_stock_trend:
            parts.append(f"per-stock {self.sma_window}-day trend filter")
        if self.use_market_regime:
            parts.append("market-level regime switch")
        return " + ".join(parts) if parts else "no filters"

    def validate_label(self):
        low = (self.label or "").lower()
        has_filter = self.use_per_stock_trend or self.use_market_regime
        if has_filter and any(w in low for w in UNFILTERED_WORDS):
            raise ValueError(
                f"label {self.label!r} claims no filters but flags enable "
                f"{self.describe()}")
        if "regime" in low and not self.use_market_regime:
            raise ValueError(
                f"label {self.label!r} mentions the regime switch but it is off")
        return True


def momentum(panel_adj, fast=21, slow=231):
    """12-1 momentum: close 21 sessions ago over close 231 sessions ago.

    Written out explicitly because the first version of this computed
    close_t / close_{t-231}, which includes the most recent month.
    """
    n_d, n_i = panel_adj.shape
    out = np.full((n_d, n_i), np.nan)
    if n_d <= slow:
        return out
    out[slow:] = panel_adj[slow - fast:n_d - fast] / panel_adj[0:n_d - slow] - 1.0
    return out


def sma(panel_adj, window=200):
    out = np.full_like(panel_adj, np.nan)
    for i in range(len(panel_adj)):
        lo = max(0, i - window + 1)
        block = panel_adj[lo:i + 1]
        with np.errstate(invalid="ignore"):
            out[i] = np.nan if block.size == 0 else np.nanmean(block, axis=0)
    return out


def rank(panel_adj, i, universe, spec, mom=None, sma_arr=None):
    """Names to hold after the signal at session i, best first."""
    if mom is None:
        mom = momentum(panel_adj, spec.fast, spec.slow)
    if sma_arr is None:
        sma_arr = sma(panel_adj, spec.sma_window)
    picks = []
    for j in universe:
        p = panel_adj[i, j]
        m = mom[i, j]
        if not (np.isfinite(p) and np.isfinite(m)) or p <= 0 or m <= 0:
            continue
        if spec.use_per_stock_trend:
            s = sma_arr[i, j]
            if not np.isfinite(s) or p <= s:
                continue
        picks.append((j, m))
    picks.sort(key=lambda x: -x[1])
    return [j for j, _ in picks[:spec.top_n]]
