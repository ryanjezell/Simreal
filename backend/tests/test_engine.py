import unittest

from app.config import EngineConfig
from app.engine.data import SyntheticMarketDataGenerator
from app.engine.decision import DecisionEngine
from app.engine.models import OrderIntent
from app.engine.portfolio import PaperPortfolio
from app.engine.strategies import StrategyEngine


class EngineValidationTests(unittest.TestCase):
    def test_small_account_position_size_is_allowed(self):
        config = EngineConfig(starting_capital=500, position_size_pct=0.10, fee_bps=0)
        self.assertEqual(config.max_position_notional(500), 50)
        portfolio = PaperPortfolio(500, fee_bps=0)
        accepted, trade, reason = portfolio.submit_order(OrderIntent("BUY", "SPY", 0.1, 50, 500, "validation"))
        self.assertTrue(accepted, reason)
        self.assertIsNotNone(trade)

    def test_every_cycle_creates_decision_event(self):
        config = EngineConfig(starting_capital=500, position_size_pct=0.10, fee_bps=0)
        portfolio = PaperPortfolio(500, fee_bps=0)
        engine = DecisionEngine(config, portfolio)
        snapshot = SyntheticMarketDataGenerator(seed=1).next_snapshot("SPY")
        event = engine.evaluate(snapshot)
        self.assertEqual(event.cycle, 1)
        self.assertTrue(event.reason)
        self.assertIn(event.decision_type, {"trade", "rejected", "no_trade"})

    def test_rejections_are_explicit(self):
        portfolio = PaperPortfolio(1, fee_bps=0)
        accepted, trade, reason = portfolio.submit_order(OrderIntent("BUY", "SPY", 1, 100, 100, "too large"))
        self.assertFalse(accepted)
        self.assertIsNone(trade)
        self.assertIn("Rejected", reason)

    def test_threshold_relaxes_after_no_trade_window(self):
        config = EngineConfig(no_trade_relax_after_cycles=20, relaxation_step_pct=0.15)
        engine = StrategyEngine(config)
        base, base_factor = engine.effective_threshold(0)
        relaxed, relaxed_factor = engine.effective_threshold(20)
        self.assertLess(relaxed, base)
        self.assertGreater(relaxed_factor, base_factor)

    def test_decision_interval_never_exceeds_ten_seconds(self):
        for minutes in [10, 60, 240, 1440]:
            config = EngineConfig(session_duration_minutes=minutes)
            self.assertLessEqual(config.cycle_interval_seconds, 10.0)


if __name__ == "__main__":
    unittest.main()
