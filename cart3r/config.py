from dataclasses import dataclass
import os
from dotenv import load_dotenv
load_dotenv()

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
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "")
    cloud_url: str = os.getenv("CLOUD_LLM_BASE_URL", "").rstrip("/")
    cloud_key: str = os.getenv("CLOUD_LLM_API_KEY", "")
    cloud_model: str = os.getenv("CLOUD_LLM_MODEL", "")
    llm_timeout: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "12"))

SETTINGS = Settings()
