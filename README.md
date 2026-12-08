# CART3R AI — Multi-Asset MT5 Scalping Framework

Hybrid local/cloud AI research and deterministic MT5 analysis for Exness and Deriv.

## Safety
This release is **analysis-only**. Live order submission is not implemented. `LIVE_TRADING=true` is rejected. No profitability or predictive-accuracy claim is made. Validate on demo accounts and with out-of-sample data.

## Architecture
- Preferred cross-platform market-data path: TickerAll REST API connects separate Exness and Deriv MT5 demo sessions and discovers each account's native symbols.
- Optional Windows-only fallback reads the currently logged-in local MT5 terminal.
- Symbols and broker-native contract specifications are discovered per connected account; no assumed suffixes or hard-coded contract sizes.
- M5 signal engine with M15/H1 trend context; EMA, RSI, MACD and ATR.
- Risk gates check spread and signal score, and fail closed until open-position exposure and daily P&L are available from a verified account-state integration.
- Optional Ollama local LLM; optional OpenAI-compatible cloud LLM fallback. LLM is advisory only.
- Android Termux can run the Python strategy and TickerAll read-only market-data adapter; local MetaTrader5 Python integration remains Windows-only.

## Windows and Termux setup
1. Install Python 3.11+ and run `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env`.
3. Configure a TickerAll API key and each broker's **demo** server, login and password. The adapter explicitly refuses sessions unless TickerAll reports `isDemo: true`.
4. Run `python -m cart3r` and tests with `python -m unittest discover -s tests -v`.
5. On Windows only, the optional local MT5 fallback requires the desktop terminal and MetaTrader5 Python package.

## Hybrid LLM
Ollama local endpoint is optional. Cloud endpoint is optional and OpenAI-compatible. Set environment variables in `.env`; never commit secrets. If both are configured, local is tried first and cloud is fallback. LLM output cannot authorize or place trades.

## Configuration
See `.env.example`. `WATCHLIST=*` scans all symbols listed by each connected broker account. Symbol specifications are read per account; missing price/tick metadata causes the relevant quote or sizing operation to be rejected.

## Not yet implemented
Automated order execution, historical tick backtester, economic calendar integration, persistent trade database, and validated profitability. The initial scaffold deliberately avoids live execution.
