"""Demo-only position manager for CART3R-owned positions."""
from .indicators import enrich
from .trailing import calculate_hybrid_trailing, pip_size_for_symbol


def manage_open_positions(name, account_id, adapter, snapshot, specs, settings):
    if not settings.trailing_enabled:
        return
    positions = snapshot.get("positions")
    if not isinstance(positions, list):
        print(f"[{name}] TRAILING HALT: position state unavailable")
        return
    for position in positions:
        # Never manage manual trades or another EA's positions.
        if not str(position.get("comment") or "").startswith("CART3R-AI"):
            continue
        symbol = position.get("symbol")
        spec = specs.get(symbol)
        if not spec or spec.get("specSource") != "broker":
            print(f"[{name}] {symbol}: trailing skipped — authoritative broker specs unavailable")
            continue
        pip_size = pip_size_for_symbol(symbol, spec, settings.trailing_pip_sizes)
        if pip_size is None:
            print(f"[{name}] {symbol}: trailing skipped — configure TRAILING_PIP_SIZES for this asset")
            continue
        try:
            m5 = adapter.rates(account_id, symbol, "M5", settings.bars)
            if m5 is None:
                continue
            enriched = enrich(m5).dropna()
            if enriched.empty:
                continue
            atr = float(enriched.iloc[-1]["atr"])
            quote = adapter.quote(account_id, symbol)
            decision = calculate_hybrid_trailing(
                position, quote, spec, atr, pip_size,
                activation_pips=settings.trailing_activation_pips,
                fixed_distance_pips=settings.trailing_distance_pips,
                step_pips=settings.trailing_step_pips,
                atr_multiplier=settings.trailing_atr_multiplier,
                max_distance_pips=settings.trailing_max_distance_pips,
            )
            if not decision.should_modify:
                print(f"[{name}] {symbol} ticket={position.get('ticket')}: {decision.reason}")
                continue
            action = "DEMO MODIFY" if settings.demo_auto_execution else "DRY-RUN MODIFY"
            print(f"[{name}] {action} {symbol} ticket={position.get('ticket')} "
                  f"profit={decision.profit_pips:.1f} pips "
                  f"distance={decision.distance_pips:.1f} pips "
                  f"SL={decision.new_stop}")
            if settings.demo_auto_execution:
                result = adapter.modify_position_stop(account_id, position["ticket"], decision.new_stop)
                print(f"[{name}] DEMO TRAILING RESPONSE: {result}")
        except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
            print(f"[{name}] {symbol}: trailing safely skipped — {exc}")
        except Exception as exc:
            print(f"[{name}] {symbol}: trailing API/market error — {exc}")
