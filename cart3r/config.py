from dataclasses import dataclass
import os
from dotenv import load_dotenv
load_dotenv()
@dataclass(frozen=True)
class Settings:
    mt5_path:str=os.getenv("MT5_PATH","")
    watchlist:str=os.getenv("WATCHLIST","*")
    bars:int=int(os.getenv("BARS","300"))
    scan_seconds:int=int(os.getenv("SCAN_SECONDS","30"))
    max_spread_points:float=float(os.getenv("MAX_SPREAD_POINTS","35"))
    min_signal_score:int=int(os.getenv("MIN_SIGNAL_SCORE","75"))
    max_risk_per_trade:float=float(os.getenv("MAX_RISK_PER_TRADE","0.0025"))
    max_daily_loss:float=float(os.getenv("MAX_DAILY_LOSS","0.02"))
    max_open_positions:int=int(os.getenv("MAX_OPEN_POSITIONS","3"))
    live_trading:bool=os.getenv("LIVE_TRADING","false").lower()=="true"
    ollama_url:str=os.getenv("OLLAMA_URL","http://127.0.0.1:11434")
    ollama_model:str=os.getenv("OLLAMA_MODEL","")
    cloud_url:str=os.getenv("CLOUD_LLM_BASE_URL","").rstrip("/")
    cloud_key:str=os.getenv("CLOUD_LLM_API_KEY","")
    cloud_model:str=os.getenv("CLOUD_LLM_MODEL","")
    llm_timeout:int=int(os.getenv("LLM_TIMEOUT_SECONDS","12"))
SETTINGS=Settings()
