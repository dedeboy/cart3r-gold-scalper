# CART3R AI — Hybrid Multi-Asset MT5 Scalping Framework

CART3R is a research and demo-trading framework for Exness MT5 and Deriv MT5. It uses a deterministic strategy/risk layer with optional local Ollama and cloud LLM commentary.

## Safety and execution state
- **Live trading is hard-disabled.** Setting `LIVE_TRADING=true` causes startup to stop.
- Only sessions positively reported by TickerAll as `isDemo: true` are accepted.
- `DEMO_AUTO_EXECUTION=false` is the default: the bot scans, scores and sizes demo candidates without submitting orders.
- After backtesting and supervised demo validation, `DEMO_AUTO_EXECUTION=true` can enable autonomous orders on confirmed demo accounts only. A full-access TickerAll API key is required for order writes; a read-only key is recommended for dry-run analysis.
- Live accounts are rejected regardless of the LLM output or execution setting. Live trading requires a separate future code change and explicit authorization; this release contains no live-trading path.

## Architecture
- TickerAll REST integration: broker sessions, account equity/positions, native symbol catalog, contract specifications, candles, quotes and (opt-in) demo market orders.
- Multi-timeframe M5/M15/H1 trend/momentum strategy using EMA, RSI, MACD and ATR.
- Hybrid AI Brain: local Ollama first, cloud OpenAI-compatible fallback. LLM commentary is advisory and cannot approve trades, change risk or submit orders.
- Adaptive deterministic risk: 0.10%–0.50% configured bounds, adjusted downward for elevated ATR volatility, weaker signal confidence and equity drawdown. Sizing uses broker `tickValueAccount`, tick size and lot constraints; missing or non-authoritative metadata rejects the candidate.
- Risk gates: demo-account confirmation, online account state, equity, known open positions, daily drawdown limit, open-position cap, spread ceiling and broker stop-level checks.
- Android Termux and Windows are supported through TickerAll; local MetaTrader5 Python fallback is Windows-only.

## Windows / Termux setup
1. Install Python 3.11+ (Termux: `pkg install python`).
2. Clone this repository and install dependencies: `python -m pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Add a TickerAll API key and Exness/Deriv **demo** server, login and password. Never commit `.env`.
5. Keep `DEMO_AUTO_EXECUTION=false` while testing. Run `python -m cart3r`.
6. Run unit tests: `python -m unittest discover -s tests -v`.

## Adaptive risk
The risk controller scales the configured maximum risk down as ATR rises above its recent median, as the signal score weakens, and as equity falls below the persisted UTC-day starting baseline. It never exceeds `MAX_RISK` and refuses a candidate when the daily loss ceiling is reached. Default limits: 0.10% minimum, 0.50% maximum, 2% daily equity drawdown and 3 concurrent positions.

The daily equity baseline is first captured the first time CART3R sees each account on a UTC calendar day and is persisted in `state/risk_state.sqlite3`. On a first-ever install started partway through a day, this is a start-of-bot baseline, not a reconstruction of losses from earlier that day. For controlled validation, start the demo run at the beginning of a UTC day and retain the state database; the system fails closed if the baseline or account equity is unavailable.

## Hybrid LLM
Set `OLLAMA_MODEL` for local Ollama commentary. Optionally set `CLOUD_LLM_BASE_URL`, `CLOUD_LLM_API_KEY` and `CLOUD_LLM_MODEL` for an OpenAI-compatible cloud endpoint. Local is tried first. Do not send broker passwords, API keys or account identifiers to an LLM.

## Important limitations
This is not a claim of predictive accuracy or profitability. No real broker session has been connected or validated from this development environment. Backtesting on real tick/spread/commission data, forward demo validation, robust news/session filters, portfolio correlation limits, order lifecycle reconciliation, monitoring/alerts and fault-injection testing remain required before enabling demo order submission. Scalping carries substantial loss risk, especially around spread widening, slippage and market gaps.
