import unittest
import pandas as pd
from cart3r.indicators import enrich
from cart3r.risk import estimate_volume,validate_signal
from cart3r.strategy import Signal
class Tests(unittest.TestCase):
 def test_indicators(self):
  d=pd.DataFrame({"close":[1+i*.001 for i in range(250)],"high":[1.01+i*.001 for i in range(250)],"low":[.99+i*.001 for i in range(250)]})
  x=enrich(d);self.assertIn("ema200",x);self.assertIn("atr",x)
 def test_missing_tick_metadata_rejected(self):
  with self.assertRaises(ValueError):estimate_volume(100,.01,.1,0,1,.01,10,.01)
 def test_unknown_account_state_fails_closed(self):
  s=Signal("EURUSD","BUY",90,1,.9,1.2,[])
  self.assertFalse(validate_signal(s,1,20,70,None,2,None,.02)[0])
 def test_hold_rejected(self):
  s=Signal("EURUSD","HOLD",0,1,.9,1.2,[])
  self.assertFalse(validate_signal(s,1,20,70,0,2,0,.02)[0])
if __name__=="__main__":unittest.main()
