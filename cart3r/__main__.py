import time
from .config import SETTINGS
from .tickerall_adapter import TickerAllAdapter
from .strategy import evaluate
from .indicators import enrich
from .risk import adaptive_risk_fraction, estimate_volume, validate_account_state
from .daily_guard import DailyEquityGuard
from .llm import HybridBrain
from .position_manager import manage_open_positions


def _make_order(signal, quote, spec):
    digits = spec.get("digits")
    point = spec.get("point")
    tick_size = spec.get("tickSize")
    tick_value_account = spec.get("tickValueAccount")
    if any(v is None for v in (digits, point, tick_size, tick_value_account)):
        raise ValueError("Broker price/tick-value metadata missing")
    if spec.get("specSource") != "broker":
        raise ValueError("Broker contract specification is not authoritative")
    bid, ask = quote.get("bid"), quote.get("ask")
    if bid is None or ask is None:
        raise ValueError("Live bid/ask unavailable")
    distance_sl = abs(signal.entry - signal.stop_loss)
    distance_tp = abs(signal.take_profit - signal.entry)
    if distance_sl <= 0 or distance_tp <= 0:
        raise ValueError("Signal stop/target invalid")
    entry = ask if signal.action == "BUY" else bid
    if signal.action == "BUY":
        sl, tp = entry - distance_sl, entry + distance_tp
    else:
        sl, tp = entry + distance_sl, entry - distance_tp
    sl, tp = round(sl, int(digits)), round(tp, int(digits))
    stop_level = float(spec.get("stopLevel") or 0) * float(point)
    if signal.action == "BUY" and (bid - sl < stop_level or tp - ask < stop_level):
        raise ValueError("Broker stop-level constraint not satisfied")
    if signal.action == "SELL" and (sl - ask < stop_level or bid - tp < stop_level):
        raise ValueError("Broker stop-level constraint not satisfied")
    return entry, sl, tp, distance_sl


def scan_account(name, account_id, adapter, brain, guard):
    snapshot = adapter.account_snapshot(account_id)
    if snapshot.get("status") != "online" or snapshot.get("isDemo") is not True:
        print(f"[{name}] HALT: account offline or not confirmed demo")
        return
    account = snapshot.get("account") or {}
    equity = account.get("equity")
    drawdown = guard.drawdown_fraction(account_id, equity)
    positions = snapshot.get("positions")
    if not isinstance(positions, list):
        print(f"[{name}] HALT: positions unavailable")
        return
    open_symbols = {p.get("symbol") for p in positions}
    open_count = len(positions)
    symbols = adapter.symbols(account_id)
    specs = adapter.specs(account_id)
    # Manage existing CART3R positions before considering new entries.
    manage_open_positions(name, account_id, adapter, snapshot, specs, SETTINGS)
    print(f"[{name}] online DEMO | equity={equity} {account.get('currency')} | positions={open_count} | symbols={len(symbols)}")
    for symbol in symbols:
        if symbol not in specs or symbol in open_symbols:
            continue
        try:
            spec = specs[symbol]
            m5, m15, h1 = (adapter.rates(account_id, symbol, tf, SETTINGS.bars)
                           for tf in ("M5", "M15", "H1"))
            if m5 is None or m15 is None or h1 is None:
                continue
            quote = adapter.quote(account_id, symbol)
            if not quote or quote.get("bid") is None or quote.get("ask") is None:
                continue
            point = float(spec.get("point") or 0)
            if point <= 0:
                continue
            spread_points = (quote["ask"] - quote["bid"]) / point
            if spread_points > SETTINGS.max_spread_points:
                continue
            signal = evaluate(symbol, m5, m15, h1)
            if signal.action == "HOLD" or signal.score < SETTINGS.min_signal_score:
                continue
            ok, reason = validate_account_state(snapshot, SETTINGS.max_open_positions,
                                                drawdown, SETTINGS.max_daily_loss)
            if not ok:
                print(f"[{name}] {symbol}: BLOCKED — {reason}")
                continue
            enriched = enrich(m5).dropna()
            atr_series = enriched["atr"].tail(50).tolist()
            current_atr = float(enriched.iloc[-1]["atr"])
            risk_fraction = adaptive_risk_fraction(
                signal.score, current_atr, float(signal.entry), atr_series,
                float(equity), float(equity) / (1.0 - drawdown) if drawdown < 1 else float(equity),
                SETTINGS.min_risk, SETTINGS.max_risk, SETTINGS.max_daily_loss)
            if risk_fraction <= 0:
                print(f"[{name}] {symbol}: BLOCKED — adaptive risk returned zero")
                continue
            entry, sl, tp, stop_distance = _make_order(signal, quote, spec)
            volume = estimate_volume(
                float(equity), risk_fraction, stop_distance, float(spec["tickSize"]),
                float(spec["tickValueAccount"]), float(spec["volumeMin"]),
                float(spec["volumeMax"]), float(spec["volumeStep"]))
            print(f"[{name}] DEMO CANDIDATE {symbol} {signal.action} score={signal.score} "
                  f"risk={risk_fraction:.3%} volume={volume} entry≈{entry} SL={sl} TP={tp}")
            print(brain.commentary(signal))
            if SETTINGS.demo_auto_execution:
                result = adapter.place_market_order(account_id, symbol, signal.action, volume, sl, tp)
                print(f"[{name}] DEMO ORDER RESPONSE: {result}")
                open_symbols.add(symbol)
                snapshot["positions"].append({"symbol": symbol})
                open_count += 1
                if open_count >= SETTINGS.max_open_positions:
                    print(f"[{name}] position cap reached; ending account scan")
                    break
        except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
            print(f"[{name}] {symbol}: safely skipped — {exc}")
        except Exception as exc:
            print(f"[{name}] {symbol}: API/market error — {exc}")


def main():
    if SETTINGS.live_trading:
        raise SystemExit("HARD SAFETY LOCK: live trading is prohibited in this build.")
    if not SETTINGS.tickerall_key:
        raise SystemExit("TickerAll is required for the cross-platform Exness/Deriv build.")
    adapter = TickerAllAdapter(SETTINGS)
    guard = DailyEquityGuard()
    brain = HybridBrain(SETTINGS)
    accounts = adapter.connect()
    print("CART3R AI autonomous strategy initialized in DEMO-ONLY mode.")
    print("Demo order submission:", "ENABLED" if SETTINGS.demo_auto_execution else "DISABLED (dry-run)")
    print(f"Hybrid trailing: activation=+{SETTINGS.trailing_activation_pips:g} pips | "
          f"distance={SETTINGS.trailing_distance_pips:g} pips | "
          f"step={SETTINGS.trailing_step_pips:g} pips | ATR multiplier={SETTINGS.trailing_atr_multiplier:g}")
    try:
        while True:
            for broker_name, account_id in accounts.items():
                scan_account(broker_name, account_id, adapter, brain, guard)
            time.sleep(max(30, SETTINGS.scan_seconds))
    except KeyboardInterrupt:
        print("CART3R AI stopped.")
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
