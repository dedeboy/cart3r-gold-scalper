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

## Termux: first-time clone
Run these commands in the Termux app, one block at a time. This gets the repository onto your Android device; it does not connect a broker or place trades.

1. Update Termux packages and install Git, Python and the Nano editor:

```bash
pkg update -y && pkg upgrade -y
pkg install git python nano -y
```

2. Go to your Termux home directory and clone the public repository:

```bash
cd ~
git clone https://github.com/dedeboy/cart3r-gold-scalper.git
```

3. Enter the cloned project folder:

```bash
cd ~/cart3r-gold-scalper
```

4. Verify that you are on the `main` branch and inspect the files:

```bash
git branch --show-current
ls -la
```

The branch command should print `main`. If Git reports that the destination folder already exists, do not delete it blindly; inspect it with `ls -la ~/cart3r-gold-scalper` first. If any command fails, stop and resolve that error before continuing.

## Windows / Termux setup
1. Install Python 3.11+ (Termux: `pkg install python`).
2. Clone this repository and install dependencies: `python -m pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`.
4. Add a TickerAll API key and Deriv **demo** server, login and password locally in `.env`. Never paste secrets into chat or commit `.env`.
5. Keep `DEMO_AUTO_EXECUTION=false` while testing. Run `python -m cart3r`.
6. Run unit tests: `python -m unittest discover -s tests -v`.

## Adaptive risk
The risk controller scales the configured maximum risk down as ATR rises above its recent median, as the signal score weakens, and as equity falls below the persisted UTC-day starting baseline. It never exceeds `MAX_RISK` and refuses a candidate when the daily loss ceiling is reached. Default limits: 0.10% minimum, 0.50% maximum, 2% daily equity drawdown and 3 concurrent positions.

The daily equity baseline is first captured the first time CART3R sees each account on a UTC calendar day and is persisted in `state/risk_state.sqlite3`. On a first-ever install started partway through a day, this is a start-of-bot baseline, not a reconstruction of losses from earlier that day. For controlled validation, start the demo run at the beginning of a UTC day and retain the state database; the system fails closed if the baseline or account equity is unavailable.

## Hybrid trailing stop (demo-only)
- Activation: +10 pips in open profit.
- Fixed baseline distance: 10 pips behind the live exit-side quote.
- Trailing step: the proposed stop must improve by at least 2 pips before a modification is sent.
- Adaptive layer: ATR(14) on M5 can widen the trailing distance to 1.5 × ATR, capped at 30 pips. It never loosens an existing stop.
- Broker stopLevel / freezeLevel and tick-size rounding are checked before a modification.
- Only positions whose comment starts with CART3R-AI are managed; manual and other-EA positions are ignored.
- Conventional 6-letter FX pairs infer pip size from broker digits. Metals, indices, crypto and energy symbols require explicit price-unit overrides in TRAILING_PIP_SIZES; do not assume XAUUSD or an index has a universal pip size.
- When DEMO_AUTO_EXECUTION=false, trailing decisions are printed as dry-run proposals. When true, the documented TickerAll PATCH position endpoint is used, but only after the session is confirmed demo.
- The trailing calculator is deterministic risk code. The LLM cannot set, approve, or loosen stops.

Example: `TRAILING_PIP_SIZES=XAUUSD:0.1,US30:1,BTCUSD:1` is illustrative only. Confirm each symbol's intended pip convention against the broker before using it.

## Hybrid LLM
Set `OLLAMA_MODEL` for local Ollama commentary. Optionally set `CLOUD_LLM_BASE_URL`, `CLOUD_LLM_API_KEY` and `CLOUD_LLM_MODEL` for an OpenAI-compatible cloud endpoint. Local is tried first. Do not send broker passwords, API keys or account identifiers to an LLM.

## Important limitations
This is not a claim of predictive accuracy or profitability. No real broker session has been connected or validated from this development environment. Backtesting on real tick/spread/commission data, forward demo validation, robust news/session filters, portfolio correlation limits, order lifecycle reconciliation, monitoring/alerts and fault-injection testing remain required before enabling demo order submission. Scalping carries substantial loss risk, especially around spread widening, slippage and market gaps.
