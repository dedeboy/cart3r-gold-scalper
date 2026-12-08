"""Deterministic risk controls. The LLM cannot change any value in this module."""
from dataclasses import dataclass
from math import floor

@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str
    risk_fraction: float = 0.0
    volume: float = 0.0

def adaptive_risk_fraction(score, atr, price, atr_history, equity, day_start_equity,
                           min_risk=0.001, max_risk=0.005, daily_loss_limit=0.02):
    """Volatility/confidence/drawdown-scaled risk, capped to configured limits."""
    if equity <= 0 or day_start_equity <= 0 or price <= 0 or atr <= 0:
        raise ValueError("Equity, baseline, price and ATR must be positive")
    if not 0 < min_risk <= max_risk <= 0.01:
        raise ValueError("Risk bounds must satisfy 0 < min <= max <= 1%")
    if not 0 < daily_loss_limit <= 0.05:
        raise ValueError("Daily loss limit must be in (0, 5%]")
    if score < 75:
        return 0.0
    drawdown = max(0.0, (day_start_equity - equity) / day_start_equity)
    if drawdown >= daily_loss_limit:
        return 0.0
    valid = [float(v) for v in atr_history if v and v > 0]
    if len(valid) < 20:
        raise ValueError("At least 20 valid ATR observations are required")
    ordered = sorted(valid[-50:])
    median_atr = ordered[len(ordered)//2]
    if median_atr <= 0:
        raise ValueError("Invalid ATR baseline")
    volatility_ratio = atr / median_atr
    volatility_factor = max(0.35, min(1.0, 1.0 / max(1.0, volatility_ratio)))
    confidence_factor = max(0.5, min(1.0, (score - 65) / 30))
    drawdown_factor = max(0.0, 1.0 - drawdown / daily_loss_limit)
    raw = max_risk * volatility_factor * confidence_factor * drawdown_factor
    if raw <= 0:
        return 0.0
    return max(min_risk, min(max_risk, raw))

def estimate_volume(equity, risk_fraction, stop_distance, tick_size, tick_value_account,
                    volume_min, volume_max, volume_step):
    """Use account-currency tick value. Unknown broker fields must be rejected."""
    vals = (equity, risk_fraction, stop_distance, tick_size, tick_value_account,
            volume_min, volume_max, volume_step)
    if any(v is None for v in vals):
        raise ValueError("Missing broker risk metadata")
    if min(vals) <= 0 or volume_max < volume_min:
        raise ValueError("Invalid broker/risk metadata")
    loss_per_lot = (stop_distance / tick_size) * tick_value_account
    raw = equity * risk_fraction / loss_per_lot
    stepped = floor(raw / volume_step + 1e-12) * volume_step
    if stepped < volume_min:
        raise ValueError("Risk-sized volume below broker minimum; reject trade")
    return round(min(stepped, volume_max), 8)

def validate_account_state(snapshot, max_positions, daily_loss_fraction, daily_loss_limit):
    if not snapshot or snapshot.get("status") != "online":
        return False, "Broker account is not online"
    account = snapshot.get("account") or {}
    if snapshot.get("isDemo") is not True:
        return False, "Non-demo account refused"
    if account.get("equity") is None or account.get("balance") is None:
        return False, "Account equity/balance unavailable"
    positions = snapshot.get("positions")
    if not isinstance(positions, list):
        return False, "Open-position state unavailable"
    if len(positions) >= max_positions:
        return False, "Maximum open positions reached"
    if daily_loss_fraction is None:
        return False, "Daily loss baseline unavailable"
    if daily_loss_fraction >= daily_loss_limit:
        return False, "Daily loss limit reached"
    return True, "Account risk gates passed"
