# CART3R AI — Multi-Asset MT5 Scalping Framework

Hybrid local/cloud AI research and deterministic MT5 analysis for Exness and Deriv.

## Safety
This release is **analysis-only**. Live order submission is not implemented. `LIVE_TRADING=true` is rejected. No profitability or predictive-accuracy claim is made. Validate on demo accounts and with out-of-sample data.

## Architecture
- Preferred cross-platform market-data path: TickerAll REST API connects separate Exness and Deriv MT5 demo sessions and discovers each account's native symbols.
- Optional Windows-only fallback reads the currently logged-in local MT5 terminal.
- Symbols are discovered from that terminal; no assumed suffixes or hard-coded contract sizes.
- M5 signal engine with M15/H1 trend context; EMA, RSI, MACD and ATR.
- Risk gates check spread, signal score, open-position ceiling and daily-loss ceiling.
- Optional Ollama local LLM; optional OpenAI-compatible cloud LLM fallback. LLM is advisory only.
- Termux supports research/tests/signal processing. MT5 Python integration requires Windows and desktop MT5; Android execution requires a separately secured remote bridge (not included).

## Windows setup
1. Install Python 3.11+ and MetaTrader 5 desktop. Log in to an Exness or Deriv **demo** account.
2. Clone repo; create venv; install `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`; keep `LIVE_TRADING=false`.
4. Run `python -m cart3r`.
5. Run `python -m unittest discover -s tests -v`.

## Termux / Windows
Install Python and dependencies on either platform. Configure a TickerAll API key plus each broker's demo server, login and password in `.env`. The adapter requests a TickerAll session and explicitly refuses an account unless TickerAll reports `isDemo: true`. The local MetaTrader5 fallback is Windows-only.

## Hybrid LLM
Ollama local endpoint is optional. Cloud endpoint is optional and OpenAI-compatible. Set environment variables in `.env`; never commit secrets. If both are configured, local is tried first and cloud is fallback. LLM output cannot authorize or place trades.

## Configuration
See `.env.example`. `WATCHLIST=*` scans all symbols available in the logged-in terminal. Broker contract metadata is read per symbol. Missing metadata causes sizing rejection.

## Not yet implemented
Order execution, automated order execution, historical tick backtester, economic calendar integration, persistent trade database, and validated profitability. The initial scaffold deliberately avoids live execution.
