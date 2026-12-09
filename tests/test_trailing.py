import unittest

from cart3r.trailing import calculate_hybrid_trailing, pip_size_for_symbol
from cart3r.config import SETTINGS


class HybridTrailingTests(unittest.TestCase):
    def test_selected_demo_trailing_defaults(self):
        self.assertEqual(SETTINGS.trailing_activation_pips, 10.0)
        self.assertEqual(SETTINGS.trailing_distance_pips, 10.0)
        self.assertEqual(SETTINGS.trailing_step_pips, 2.0)
        self.assertFalse(SETTINGS.demo_auto_execution)
        self.assertFalse(SETTINGS.live_trading)

    def setUp(self):
        self.spec = {
            "specSource": "broker", "digits": 5, "point": 0.00001,
            "tickSize": 0.00001, "stopLevel": 0, "freezeLevel": 0,
        }

    def test_standard_fx_pip_inference(self):
        self.assertAlmostEqual(pip_size_for_symbol("EURUSD", self.spec), 0.0001)

    def test_non_fx_requires_explicit_pip_unit(self):
        self.assertIsNone(pip_size_for_symbol("XAUUSD", self.spec))
        self.assertAlmostEqual(
            pip_size_for_symbol("XAUUSD", self.spec, {"XAUUSD": 0.1}), 0.1
        )

    def test_buy_waits_until_ten_pips(self):
        position = {"ticket": 1, "side": "BUY", "entryPrice": 1.10000, "stopLoss": 1.09000}
        quote = {"bid": 1.10009, "ask": 1.10011}
        result = calculate_hybrid_trailing(position, quote, self.spec, 0.0002, 0.0001)
        self.assertFalse(result.eligible)
        self.assertIn("activation", result.reason)

    def test_buy_moves_stop_after_activation(self):
        position = {"ticket": 1, "side": "BUY", "entryPrice": 1.10000, "stopLoss": 1.09000}
        quote = {"bid": 1.10120, "ask": 1.10122}
        result = calculate_hybrid_trailing(position, quote, self.spec, 0.0002, 0.0001)
        self.assertTrue(result.should_modify)
        self.assertGreater(result.new_stop, position["stopLoss"])
        self.assertLess(result.new_stop, quote["bid"])
        self.assertGreaterEqual(result.new_stop, position["entryPrice"])

    def test_existing_stop_never_loosened(self):
        position = {"ticket": 1, "side": "BUY", "entryPrice": 1.10000, "stopLoss": 1.10100}
        quote = {"bid": 1.10150, "ask": 1.10152}
        result = calculate_hybrid_trailing(position, quote, self.spec, 0.0002, 0.0001)
        self.assertFalse(result.should_modify)

    def test_trailing_step_blocks_tiny_improvement(self):
        position = {"ticket": 1, "side": "BUY", "entryPrice": 1.10000, "stopLoss": 1.10080}
        quote = {"bid": 1.10190, "ask": 1.10192}
        result = calculate_hybrid_trailing(position, quote, self.spec, 0.0002, 0.0001)
        self.assertFalse(result.should_modify)

    def test_sell_stop_trails_downward_without_loosen(self):
        position = {"ticket": 2, "side": "SELL", "entryPrice": 1.10000, "stopLoss": 1.11000}
        quote = {"bid": 1.09870, "ask": 1.09872}
        result = calculate_hybrid_trailing(position, quote, self.spec, 0.0002, 0.0001)
        self.assertTrue(result.should_modify)
        self.assertLess(result.new_stop, position["stopLoss"])
        self.assertGreater(result.new_stop, quote["ask"])


if __name__ == "__main__":
    unittest.main()
