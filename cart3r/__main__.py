import time
from .config import SETTINGS
from .strategy import evaluate
from .risk import validate_signal
from .llm import HybridBrain

def scan_account(name, account_id, adapter, brain):
    symbols = adapter.symbols(account_id) if hasattr(adapter, "specs") else adapter.symbols()
    specs = adapter.specs(account_id) if hasattr(adapter, "specs") else None
    for symbol in symbols:
        if specs is not None and symbol not in specs:
            continue
        if specs is None:
            m5, m15, h1 = (adapter.rates(symbol, tf, SETTINGS.bars) for tf in ("M5", "M15", "H1"))
            quote = adapter.quote(symbol)
        else:
            m5, m15, h1 = (adapter.rates(account_id, symbol, tf, SETTINGS.bars) for tf in ("M5", "M15", "H1"))
            quote = adapter.quote(account_id, symbol, specs[symbol])
        if m5 is None or quote is None:
            continue
        signal = evaluate(symbol, m5, m15, h1)
        ok, why = validate_signal(signal, quote["spread_points"], SETTINGS.max_spread_points,
                                  SETTINGS.min_signal_score, None, SETTINGS.max_open_positions,
                                  None, SETTINGS.max_daily_loss)
        if signal.action != "HOLD":
            print(f"[{name}] {symbol} {signal.action} score={signal.score} gate={ok} ({why})")
            if ok:
                print(brain.commentary(signal))

def main():
    if SETTINGS.live_trading:
        raise SystemExit("Safety lock: live trading is not implemented in this release.")
    brain = HybridBrain(SETTINGS)
    if SETTINGS.tickerall_key:
        from .tickerall_adapter import TickerAllAdapter
        adapter = TickerAllAdapter(SETTINGS)
        accounts = adapter.connect()
        print("CART3R connected to TickerAll demo sessions:", ", ".join(accounts))
        try:
            while True:
                for name, account_id in accounts.items():
                    scan_account(name, account_id, adapter, brain)
                time.sleep(max(10, SETTINGS.scan_seconds))
        except KeyboardInterrupt:
            print("CART3R stopped")
        finally:
            adapter.close()
    else:
        from .mt5_adapter import MT5Adapter
        adapter = MT5Adapter(SETTINGS)
        account = adapter.connect()
        if account is None:
            raise SystemExit("No terminal account; log into an Exness or Deriv demo account.")
        print(f"CART3R local MT5 analysis | login={account.login} | server={account.server}")
        try:
            while True:
                scan_account("local-mt5", None, adapter, brain)
                time.sleep(max(10, SETTINGS.scan_seconds))
        except KeyboardInterrupt:
            print("CART3R stopped")
        finally:
            adapter.close()

if __name__ == "__main__":
    main()
