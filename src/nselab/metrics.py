"""Return, drawdown and Sharpe on a daily equity curve."""
import numpy as np


def summarise(equity, start=None, risk_free=0.06):
    eq = np.asarray(equity, dtype=float)
    if start is not None:
        eq = eq[start:]
    r = eq[1:] / eq[:-1] - 1.0
    r = r[np.isfinite(r)]
    n = len(eq)
    if n < 2:
        return {}
    years = (n - 1) / 252.0
    cagr = (eq[-1] / eq[0]) ** (1 / years) - 1
    vol = r.std() * np.sqrt(252)
    peak = np.maximum.accumulate(eq)
    maxdd = float((eq / peak - 1).min())
    return {
        "cagr_pct": round(float(cagr) * 100, 2),
        "vol_pct": round(float(vol) * 100, 2),
        "sharpe": round(float((r.mean() * 252 - risk_free) / vol), 2) if vol > 0 else None,
        "max_dd_pct": round(maxdd * 100, 2),
        "years": round(years, 2),
    }
