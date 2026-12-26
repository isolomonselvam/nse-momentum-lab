"""Rebalance mechanics and the cost model.

Conventions, all of which a reader should be able to check:
- the signal is taken on the session's close and executed at the NEXT session's
  prices (never the same close),
- whole shares only, equal rupee value per name,
- a trade is skipped when the delta is under `min_trade_frac` of the position,
- costs are charged on the traded delta only, never on the whole book.
"""
import numpy as np
from .strategy import momentum, sma, rank


class Result:
    def __init__(self, equity, cost_paid, holdings, turnover_paid):
        self.equity = equity
        self.cost_paid = cost_paid
        self.holdings = holdings
        self.turnover_paid = turnover_paid


def run(panel_adj, spec, universe_fn, market_regime=None,
        cost_bps_round_trip=27.0, capital=200000.0,
        min_trade_frac=0.02, start_idx=250, rebalance_idx=None, buy_and_hold=False):
    """Run one strategy. `universe_fn(i)` returns the eligible name indices on date i."""
    close = panel_adj
    n_d = close.shape[0]
    half = cost_bps_round_trip / 10000.0 / 2.0
    mom = momentum(close, spec.fast, spec.slow)
    sma_arr = sma(close, spec.sma_window)
    if rebalance_idx is None:
        rebalance_idx = set(range(1, n_d))

    cash = capital
    qty = {}
    avg = {}
    equity = np.zeros(n_d)
    cost_paid = 0.0
    turnover_paid = 0.0
    holdings = {}
    pending = None

    for i in range(n_d):
        if pending is not None:
            for j in list(qty):
                if j not in pending:
                    p = close[i, j]
                    p = avg[j] if not np.isfinite(p) else p
                    fee = qty[j] * p * half
                    cash += qty[j] * p - fee
                    cost_paid += fee
                    turnover_paid += qty[j] * p
                    del qty[j]
                    del avg[j]
            if pending:
                total = cash + sum(q * (close[i, j] if np.isfinite(close[i, j]) else avg[j])
                                   for j, q in qty.items())
                # size net of costs so the last name is not starved of cash by
                # the fees on the earlier ones
                per = total / len(pending) / (1.0 + half)
                for j in pending:
                    p = close[i, j]
                    if not np.isfinite(p):
                        continue
                    target = int(per / p)
                    cur = qty.get(j, 0)
                    delta = target - cur
                    if abs(delta * p) <= min_trade_frac * per:
                        continue
                    if delta > 0 and cash >= delta * p * (1 + half):
                        fee = delta * p * half
                        cash -= delta * p + fee
                        cost_paid += fee
                        turnover_paid += delta * p
                        avg[j] = (avg.get(j, 0.0) * cur + delta * p) / (cur + delta)
                        qty[j] = cur + delta
                    elif delta < 0:
                        fee = (-delta) * p * half
                        cash += (-delta) * p - fee
                        cost_paid += fee
                        turnover_paid += (-delta) * p
                        qty[j] = cur + delta
                        if qty[j] <= 0:
                            qty.pop(j)
                            avg.pop(j, None)
            pending = None

        equity[i] = cash + sum(q * (close[i, j] if np.isfinite(close[i, j]) else avg[j])
                               for j, q in qty.items())
        holdings[i] = dict(qty)

        if i in rebalance_idx and i >= start_idx:
            if market_regime is not None and not buy_and_hold and not market_regime[i]:
                pending = []
            else:
                universe = universe_fn(i)
                if buy_and_hold:
                    pending = [j for j in universe if np.isfinite(close[i, j])]
                else:
                    pending = rank(close, i, universe, spec, mom=mom, sma_arr=sma_arr)
    return Result(equity, cost_paid, holdings, turnover_paid)
