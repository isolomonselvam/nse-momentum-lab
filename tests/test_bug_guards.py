"""One test per bug found on 2026-12-26. Each names the bug it guards against.

If any of these ever fails, the corresponding bug is back.
"""
import unittest
import numpy as np

from nselab.panel import Panel
from nselab.strategy import StrategySpec, momentum, rank
from nselab.backtest import run
from nselab.market import equal_weight_index
from nselab.corporate_actions import classify_event, detect_adjustments, apply_adjustments


def make_panel(close, turnover=None):
    n_d, n_i = close.shape
    dates = [f"d{i:05d}" for i in range(n_d)]
    isins = [f"INE{i:09d}" for i in range(n_i)]
    if turnover is None:
        turnover = np.full_like(close, 1e7)
    return Panel(dates, isins, np.asarray(close, dtype=float), np.asarray(turnover, dtype=float))


class TestBaselineAppliesNoFilters(unittest.TestCase):
    """BUG 1: a baseline was run with the strategy's trend filter applied to it,
    so the 'honest benchmark' was market-timed and understated the market."""

    def test_buy_and_hold_holds_names_that_every_filter_would_reject(self):
        # 400 sessions, 3 names, all in a steady decline: below the 200-day
        # average and with negative momentum, so every filter rejects them.
        n = 400
        # identical prices across names so whole-share rounding cannot leave a
        # name unbought; every name is in a steady decline
        close = np.array([[100.0 - 0.1 * i for _ in range(3)] for i in range(n)])
        panel = make_panel(close)
        universe = lambda i: [0, 1, 2]

        bh = run(close, StrategySpec(top_n=10, use_per_stock_trend=False), universe,
                 buy_and_hold=True, start_idx=0, rebalance_idx={0})
        self.assertEqual(len(bh.holdings[2]), 3,
                         "buy and hold must hold everything, filters are not allowed")

        filtered = run(close, StrategySpec(top_n=10, use_per_stock_trend=True), universe,
                       start_idx=0, rebalance_idx={0})
        self.assertEqual(len(filtered.holdings[2]), 0,
                         "the filtered strategy should reject a declining market")


class TestMarketProxyIndexedByTime(unittest.TestCase):
    """BUG 2: the market proxy was computed across stocks instead of across
    time, which produced a noise signal and a regime filter that did nothing."""

    def test_proxy_has_one_value_per_date(self):
        n, m = 300, 4
        rng = np.random.default_rng(7)
        close = 100 * np.cumprod(1 + rng.normal(0, 0.02, size=(n, m)), axis=0)
        panel = make_panel(close)
        mask = np.ones_like(close, dtype=bool)

        index = equal_weight_index(panel, mask)

        self.assertEqual(index.shape, (n,),
                         "the proxy must be indexed by time; a shape of (n_stocks,) "
                         "means the returns were taken across stocks")

    def test_proxy_equals_mean_of_daily_returns(self):
        close = np.array([[100.0, 100.0], [110.0, 100.0], [121.0, 100.0]])
        panel = make_panel(close)
        index = equal_weight_index(panel, np.ones_like(close, dtype=bool))
        # day 2: mean of (+10%, 0%) = +5%; day 3: mean of (+10%, 0%) = +5%
        self.assertAlmostEqual(index[-1], 1.05 * 1.05, places=10)


class TestEngineReceivesAdjustedPrices(unittest.TestCase):
    """BUG 3: the engine was handed the raw close array after the corporate
    action adjustment had been computed, so splits were never applied."""

    def setUp(self):
        n = 260
        price = np.full(n, 100.0)
        price[200:] = 50.0              # a 1:1 bonus at session 200
        turnover = np.full(n, 1e7)
        turnover[200:] = 2.4e7          # traded quantity roughly doubles
        self.panel = make_panel(price.reshape(-1, 1), turnover.reshape(-1, 1))

    def test_detector_finds_the_bonus(self):
        adj = detect_adjustments(self.panel)
        self.assertEqual(len(adj), 1)
        self.assertAlmostEqual(adj[0][2], 2.0)

    def test_adjusted_series_is_continuous(self):
        adjusted = apply_adjustments(self.panel, detect_adjustments(self.panel))
        returns = np.diff(adjusted[:, 0]) / adjusted[:-1, 0]
        self.assertLess(np.abs(returns).max(), 0.01,
                        "after adjustment no single day may move the series")

    def test_engine_on_adjusted_prices_keeps_the_money(self):
        adjusted = apply_adjustments(self.panel, detect_adjustments(self.panel))
        universe = lambda i: [0]
        spec = StrategySpec(top_n=1, use_per_stock_trend=False)
        ok = run(adjusted, spec, universe, buy_and_hold=True, start_idx=0,
                 rebalance_idx={0}, cost_bps_round_trip=0)
        raw = run(self.panel.close, spec, universe, buy_and_hold=True, start_idx=0,
                  rebalance_idx={0}, cost_bps_round_trip=0)
        self.assertAlmostEqual(ok.equity[-1], 200000, delta=2000)
        self.assertLess(raw.equity[-1], 120000,
                        "running on the raw array halves the book, which is the bug")


class TestMomentumWindow(unittest.TestCase):
    """BUG 4: momentum used close_t / close_{t-231} (12-0) instead of
    close_{t-21} / close_{t-231} (12-1), while the label said 12-1."""

    def test_skips_the_most_recent_month(self):
        n = 300
        price = np.full((n, 1), 100.0)
        price[278] = 150.0    # 21 sessions before the end
        price[68] = 100.0     # 231 sessions before the end
        price[299] = 400.0    # today: must NOT enter the calculation
        mom = momentum(price, fast=21, slow=231)
        self.assertAlmostEqual(mom[299, 0], 0.5, places=10,
                               msg="12-1 momentum must ignore the most recent month")
        self.assertNotAlmostEqual(mom[299, 0], 3.0, places=2,
                                  msg="that value is 12-0 momentum, which is the bug")


class TestLabelMatchesFlags(unittest.TestCase):
    """BUG 5: a row labelled 'no trend filter' was produced by code that applied
    a per-stock trend filter, and the difference was worth 4 to 6 points a year."""

    def test_label_claiming_no_filters_while_filtered_raises(self):
        spec = StrategySpec(use_per_stock_trend=True, label="momentum, no trend filter")
        with self.assertRaises(ValueError):
            spec.validate_label()

    def test_label_claiming_no_filters_and_unfiltered_passes(self):
        spec = StrategySpec(use_per_stock_trend=False, use_market_regime=False,
                            label="momentum, no trend filter")
        self.assertTrue(spec.validate_label())

    def test_describe_reports_every_active_filter(self):
        spec = StrategySpec(use_per_stock_trend=True, use_market_regime=True)
        text = spec.describe()
        self.assertIn("per-stock", text)
        self.assertIn("regime", text)

    def test_regime_label_without_regime_flag_raises(self):
        spec = StrategySpec(use_market_regime=False, label="momentum with regime switch")
        with self.assertRaises(ValueError):
            spec.validate_label()


if __name__ == "__main__":
    unittest.main()
