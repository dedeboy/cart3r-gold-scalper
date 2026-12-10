from dataclasses import dataclass, field
import os
from dotenv import load_dotenv
load_dotenv()


def _parse_pip_overrides(raw):
    """Parse SYMBOL:PRICE_UNIT pairs; units are price distance per pip."""
    parsed = {}
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError("TRAILING_PIP_SIZES entries must use SYMBOL:PRICE_UNIT")
        symbol, value = item.split(":", 1)
        size = float(value)
        if not symbol.strip() or size <= 0:
            raise ValueError("Trailing pip-size overrides must be positive")
        parsed[symbol.strip()] = size
    return parsed


@dataclass(frozen=True)
class Settings:
    tickerall_key: str = os.getenv("TICKERALL_API_KEY", "")
    exness_server: str = os.getenv("EXNESS_SERVER", "")
    exness_login: str = os.getenv("EXNESS_LOGIN", "")
    exness_password: str = os.getenv("EXNESS_PASSWORD", "")
    deriv_server: str = os.getenv("DERIV_SERVER", "")
    deriv_login: str = os.getenv("DERIV_LOGIN", "")
    deriv_password: str = os.getenv("DERIV_PASSWORD", "")
    watchlist: str = os.getenv("WATCHLIST", "*")
    bars: int = int(os.getenv("BARS", "300"))
    scan_seconds: int = int(os.getenv("SCAN_SECONDS", "60"))
    max_spread_points: float = float(os.getenv("MAX_SPREAD_POINTS", "35"))
    min_signal_score: int = int(os.getenv("MIN_SIGNAL_SCORE", "75"))
    min_risk: float = float(os.getenv("MIN_RISK", "0.001"))
    max_risk: float = float(os.getenv("MAX_RISK", "0.005"))
    max_daily_loss: float = float(os.getenv("MAX_DAILY_LOSS", "0.02"))
    max_open_positions: int = int(os.getenv("MAX_OPEN_POSITIONS", "3"))
    demo_auto_execution: bool = os.getenv("DEMO_AUTO_EXECUTION", "false").lower() == "true"
    live_trading: bool = os.getenv("LIVE_TRADING", "false").lower() == "true"
    trailing_enabled: bool = os.getenv("TRAILING_ENABLED", "true").lower() == "true"
    trailing_activation_pips: float = float(os.getenv("TRAILING_ACTIVATION_PIPS", "10"))
    trailing_distance_pips: float = float(os.getenv("TRAILING_DISTANCE_PIPS", "10"))
    trailing_step_pips: float = float(os.getenv("TRAILING_STEP_PIPS", "2"))
    trailing_atr_multiplier: float = float(os.getenv("TRAILING_ATR_MULTIPLIER", "1.5"))
    trailing_max_distance_pips: float = float(os.getenv("TRAILING_MAX_DISTANCE_PIPS", "30"))
    trailing_pip_sizes: dict = field(default_factory=lambda: _parse_pip_overrides(os.getenv("TRAILING_PIP_SIZES", "")))
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "")
    cloud_url: str = os.getenv("CLOUD_LLM_BASE_URL", "").rstrip("/")
    cloud_key: str = os.getenv("CLOUD_LLM_API_KEY", "")
    cloud_model: str = os.getenv("CLOUD_LLM_MODEL", "")
    llm_timeout: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "12"))


SETTINGS = Settings()
