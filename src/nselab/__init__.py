"""nselab - a small, testable NSE equity backtest kit.

Everything here is deliberately boring: numpy arrays, explicit index
arithmetic, and no hidden state. The point of the package is that each rule
can be pointed at a test that would fail if the rule changed.
"""
from .panel import Panel
from .corporate_actions import classify_event, detect_adjustments, apply_adjustments
from .universe import liquidity_universe
from .market import equal_weight_index
from .strategy import StrategySpec, momentum, rank
from .backtest import run
from .metrics import summarise

__all__ = [
    "Panel", "classify_event", "detect_adjustments", "apply_adjustments",
    "liquidity_universe", "equal_weight_index", "StrategySpec", "momentum",
    "rank", "run", "summarise",
]
