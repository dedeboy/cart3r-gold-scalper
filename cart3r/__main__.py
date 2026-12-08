import time
from .config import SETTINGS
from .mt5_adapter import MT5Adapter
from .strategy import evaluate
from .risk import validate_signal
from .llm import HybridBrain
def main():
    if SETTINGS.live_trading: raise SystemExit("Safety lock: live trading is not implemented in this release.")
    mt=MT5Adapter(SETTINGS);account=mt.connect()
    if account is None: raise SystemExit("No terminal account; log into an Exness or Deriv demo account.")
    print(f"CART3R analysis connected | login={account.login} | server={account.server}")
    brain=HybridBrain(SETTINGS)
    try:
        while True:
            for sym in mt.symbols():
                a,b,c=(mt.rates(sym,tf,SETTINGS.bars) for tf in ("M5","M15","H1"))
                q=mt.quote(sym)
                if a is None or q is None:continue
                sig=evaluate(sym,a,b,c)
                ok,why=validate_signal(sig,q["spread_points"],SETTINGS.max_spread_points,SETTINGS.min_signal_score,0,SETTINGS.max_open_positions,0,SETTINGS.max_daily_loss)
                if sig.action!="HOLD":
                    print(f"{sym} {sig.action} score={sig.score} gate={ok} ({why})")
                    if ok:print(brain.commentary(sig))
            time.sleep(max(5,SETTINGS.scan_seconds))
    except KeyboardInterrupt: print("CART3R stopped")
    finally: mt.close()
if __name__=="__main__":main()
