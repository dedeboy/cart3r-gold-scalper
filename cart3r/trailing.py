"""Hybrid fixed/volatility-adaptive trailing stop engine.

All distances are expressed in broker price units after conversion from pips.
The LLM is deliberately not allowed to choose or loosen protective stops.
"""
from dataclasses import dataclass
from math import ceil, floor


@dataclass(frozen=True)
class TrailingDecision:
    eligible: bool
    should_modify: bool
    new_stop: float | None
    reason: str
    profit_pips: float = 0.0
    distance_pips: float = 0.0


def pip_size_for_symbol(symbol, spec, overrides=None):
    """Return a configured pip size. Infer only conventional 6-letter FX pairs."""
    overrides = overrides or {}
    if symbol in overrides:
        value = float(overrides[symbol])
        if value <= 0:
            raise ValueError(f"Invalid pip-size override for {symbol}")
        return value
    digits = spec.get("digits")
    point = spec.get("point")
    if digits is None or point is None or float(point) <= 0:
        return None
    compact = "".join(ch for ch in symbol if ch.isalpha()).upper()
    # Infer only recognizable fiat currency pairs; metals and CFDs need overrides.
    currencies = {
        "USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD",
        "SEK", "NOK", "DKK", "SGD", "HKD", "CNH", "CNY", "MXN",
        "ZAR", "TRY", "PLN", "CZK", "HUF", "ILS", "THB", "RUB",
        "BRL", "KRW", "INR", "AED", "SAR", "TWD",
    }
    pair = compact[:6]
    is_fiat_pair = len(pair) == 6 and pair[:3] in currencies and pair[3:] in currencies
    if is_fiat_pair and int(digits) in (3, 5):
        return float(point) * 10.0
    if is_fiat_pair and int(digits) in (2, 4):
        return float(point)
    # Metals, indices, crypto and energies need an explicit broker-symbol pip unit.
    return None


def _round_to_tick(price, tick_size, digits, side):
    units = price / tick_size
    # Round a BUY stop down and a SELL stop up so rounding never makes it tighter
    # than the requested distance or crosses the market.
    rounded = floor(units + 1e-10) * tick_size if side == "BUY" else ceil(units - 1e-10) * tick_size
    return round(rounded, int(digits))


def calculate_hybrid_trailing(position, quote, spec, atr, pip_size,
                              activation_pips=10.0, fixed_distance_pips=10.0,
                              step_pips=2.0, atr_multiplier=1.5,
                              max_distance_pips=30.0):
    """Calculate a one-way stop improvement; does not call a broker."""
    side = str(position.get("side", "")).upper()
    if side not in ("BUY", "SELL"):
        return TrailingDecision(False, False, None, "Unknown position side")
    entry = position.get("entryPrice")
    ticket = position.get("ticket")
    bid, ask = quote.get("bid"), quote.get("ask")
    point, tick_size, digits = spec.get("point"), spec.get("tickSize"), spec.get("digits")
    if any(v is None for v in (entry, ticket, bid, ask, point, tick_size, digits, pip_size, atr)):
        return TrailingDecision(False, False, None, "Missing position, quote or broker metadata")
    entry, bid, ask = map(float, (entry, bid, ask))
    pip_size, atr = float(pip_size), float(atr)
    point, tick_size = float(point), float(tick_size)
    if min(pip_size, atr, point, tick_size) <= 0 or bid <= 0 or ask < bid:
        return TrailingDecision(False, False, None, "Invalid price geometry")
    market = bid if side == "BUY" else ask
    favourable_move = market - entry if side == "BUY" else entry - market
    profit_pips = favourable_move / pip_size
    if profit_pips < activation_pips:
        return TrailingDecision(False, False, None, "Waiting for +10-pip activation", profit_pips)
    # Hybrid: 10-pip fixed floor, widened only when ATR requires more room.
    distance_pips = min(max_distance_pips, max(fixed_distance_pips, atr * atr_multiplier / pip_size))
    raw_stop = market - distance_pips * pip_size if side == "BUY" else market + distance_pips * pip_size
    # Once activation is reached, do not trail on the losing side of entry.
    raw_stop = max(raw_stop, entry) if side == "BUY" else min(raw_stop, entry)
    stop_level = float(spec.get("stopLevel") or 0) * point
    freeze_level = float(spec.get("freezeLevel") or 0) * point
    min_gap = max(stop_level, freeze_level)
    if side == "BUY":
        raw_stop = min(raw_stop, bid - min_gap)
    else:
        raw_stop = max(raw_stop, ask + min_gap)
    new_stop = _round_to_tick(raw_stop, tick_size, digits, side)
    old_stop = float(position.get("stopLoss") or 0)
    # Never remove or loosen an existing protective stop.
    if old_stop > 0:
        improvement = new_stop - old_stop if side == "BUY" else old_stop - new_stop
        if improvement < step_pips * pip_size:
            return TrailingDecision(True, False, None, "Improvement is smaller than trailing step",
                                    profit_pips, distance_pips)
    # A stop must remain on the protective side of the live exit quote.
    if (side == "BUY" and new_stop >= bid) or (side == "SELL" and new_stop <= ask):
        return TrailingDecision(True, False, None, "Candidate stop is not safely beyond market",
                                profit_pips, distance_pips)
    return TrailingDecision(True, True, new_stop, "Hybrid trailing stop improvement",
                            profit_pips, distance_pips)
