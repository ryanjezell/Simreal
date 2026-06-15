# Market Pilot Simulator

Market Pilot Simulator is a simulation-first trading system with a Python backend and a React/TypeScript/Tailwind dashboard. It is designed to keep producing visible decision activity in every session, even when Alpaca credentials are missing, the data API is slow, or market signals are weak.

## What is included

- Python trading engine with deterministic public strategies: RSI, MACD, VWAP, moving average crossover, Bollinger Bands, momentum, mean reversion, and breakout.
- Paper trading engine with cash, equity, long/short positions, realized/unrealized PnL, fractional sizing, and fees.
- Live simulation and backtest modes using the same decision engine.
- Alpaca paper data integration with automatic synthetic market fallback.
- React dashboard with dark fintech UI, trade feed, active positions, equity curve, strategy toggles, and full decision logs.
- Docker Compose setup and local build scripts.
- Validation script that checks the mandatory anti-bug requirements.

## Quick start with Docker

From the project root:

```powershell
docker compose up --build
```

Then open:

- Frontend: http://localhost:5173
- Backend health: http://localhost:8000/health

The backend starts in an idle (not running) state. A live simulation session begins only when the user presses Start in the dashboard (or calls POST /api/session/start, /api/session/reset, or /api/backtest/run). If Alpaca keys are absent or Alpaca is unavailable, the engine uses the built-in synthetic market generator automatically.

## Build the ZIP

Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_zip.ps1
```

macOS/Linux:

```bash
bash ./scripts/build_zip.sh
```

Both commands create `dist/MARKET_PILOT_SIMULATOR.zip`.

## Run locally without Docker

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Frontend, in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

## Alpaca configuration

Copy `.env.example` to `.env` or set environment variables before starting the backend:

```text
ALPACA_API_KEY=your_key
ALPACA_SECRET_KEY=your_secret
ALPACA_PAPER=true
ALPACA_DATA_FEED=iex
```

Only paper/simulation behavior is implemented. The engine never sends live brokerage orders.

## Mandatory behavior guarantees

The code explicitly enforces these rules:

1. No silent trade rejection: every rejected order returns and displays a rejection reason, and counts as a decision event.
2. Valid configuration: a `$500` account with `10%` position sizing allows a `$50` max position. There are no hidden trade minimums unless the user sets `min_trade_notional`.
3. Simulation activity: evaluation intervals are capped at 10 seconds; every cycle records a decision event.
4. Time scale adjustment: 10-minute sessions evaluate frequently, 1-hour sessions evaluate at medium cadence, and longer sessions use normal cadence while respecting the 10-second decision guarantee.
5. Debug-first logging: every decision event includes market snapshot, indicators, signal values, threshold comparisons, action, and reason.

Run the built-in self validation:

```powershell
python -B .\scripts\self_validate.py
```
