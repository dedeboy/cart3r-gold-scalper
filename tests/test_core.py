import unittest
from cart3r.risk import (
    adaptive_risk_fraction, estimate_volume, validate_account_state
)

class RiskTests(unittest.TestCase):
    def test_adaptive_risk_is_bounded(self):
        atrs=[0.001]*50
        risk=adaptive_risk_fraction(90,0.001,1.1,atrs,1000,1000)
        self.assertGreaterEqual(risk,0.001)
        self.assertLessEqual(risk,0.005)

    def test_higher_volatility_reduces_risk(self):
        atrs=[0.001]*50
        calm=adaptive_risk_fraction(90,0.001,1.1,atrs,1000,1000)
        volatile=adaptive_risk_fraction(90,0.003,1.1,atrs,1000,1000)
        self.assertLess(volatile,calm)

    def test_daily_loss_limit_disables_risk(self):
        self.assertEqual(adaptive_risk_fraction(90,0.001,1.1,[0.001]*50,980,1000),0.0)

    def test_missing_tick_value_is_rejected(self):
        with self.assertRaises(ValueError):
            estimate_volume(1000,0.005,0.01,0.00001,None,0.01,10,0.01)

    def test_volume_uses_account_currency_tick_value(self):
        lots=estimate_volume(1000,0.005,0.001,0.00001,1.0,0.01,10,0.01)
        self.assertAlmostEqual(lots,0.05)

    def test_live_or_unknown_account_is_rejected(self):
        base={"status":"online","account":{"equity":1000,"balance":1000},"positions":[]}
        self.assertFalse(validate_account_state(base,3,0.0,0.02)[0])
        live={**base,"isDemo":False}
        self.assertFalse(validate_account_state(live,3,0.0,0.02)[0])

    def test_demo_account_passes_basic_gates(self):
        snap={"status":"online","isDemo":True,
              "account":{"equity":1000,"balance":1000},"positions":[]}
        self.assertTrue(validate_account_state(snap,3,0.0,0.02)[0])

if __name__=="__main__":
    unittest.main()
