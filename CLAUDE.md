# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AlphaNatt Terminal is a quantitative trading analytics platform with three main components:
- **Backend**: FastAPI REST API serving trading signals and analytics
- **Frontend**: Next.js 15 React dashboard with interactive charts
- **Cron**: Daily update jobs for data synchronization and model updates

## Common Commands

### Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
python main.py                    # Starts uvicorn on 0.0.0.0:8000
```

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev                       # Development server on :3000
npm run build                     # Production build
npm run lint                      # ESLint
```

### Cron Jobs
```bash
cd cron
pip install -r requirements.txt
python run_all_updates.py         # Run all daily updates
python daily_sync_ohlc.py         # Sync CoinGecko OHLC database
```

## Architecture

### Backend API Routes (`backend/routers/`)

| Route | Endpoint | Purpose |
|-------|----------|---------|
| emrs | `/api/emrs` | Extended Majors Rotation Strategy signals |
| dca | `/api/dca` | Dollar-Cost Averaging with Z-score valuation |
| fair_value | `/api/fair-value` | M2 Money Supply regression model |
| composite_fair_value | `/api/composite-fair-value` | Multi-model ensemble valuation |
| liquidation | `/api/liquidation` | Liquidation heatmap (CoinGlass-style) |
| seasonality | `/api/seasonality` | Bitcoin monthly/weekly patterns |
| metrics | `/api/metrics` | On-chain indicators (MVRV, SOPR, etc.) |
| iv_heatmap | `/api/iv-heatmap` | Deribit options IV surface |
| vwap_momentum | `/api/vwap-momentum` | Market-cap weighted momentum |

### Data Layer (`backend/coingecko_client.py`)

CoinGeckoDB is the unified price data source:
- SQLite database (`coingecko.db`) stores OHLC candles
- Supports 5m, 1h, and daily granularities
- Auto-syncs with incremental updates (tracks last sync timestamp)
- Rate limited to 500 req/min (CoinGecko API limit)
- Use `get_db()` singleton for access in routers

Key methods:
- `get_ohlc(coin, gran, days)` - Get cached OHLC, auto-fetches missing data
- `sync_coin(coin, granularities, full_history)` - Sync historical data
- `fetch_data(coin, gran, from_ts, to_ts)` - Direct API fetch

### Frontend Structure (`frontend/src/`)

- `app/` - Next.js App Router pages (one folder per route)
- `components/` - Reusable React components (Navbar, ChartGate, AuthGate)
- `config/` - Configuration files
- `types/` - TypeScript type definitions

Charts use Plotly.js (`react-plotly.js`) for interactive visualizations.

### Cron Jobs (`cron/`)

`run_all_updates.py` orchestrates daily updates at 00:01 UTC:
1. EMRS backtest signal generation
2. Composite Fair Value model update
3. CoinGecko OHLC database sync

First run does full history backfill; subsequent runs are incremental.

## External APIs

- **CoinGecko Pro**: OHLC price data (requires `COINGECKO_API_KEY`)
- **Deribit**: Options implied volatility (public endpoint)
- **yfinance**: S&P 500 and Gold prices
- **Google Sheets**: M2 money supply data
- **BGeometrics**: On-chain indicators

## Environment Variables

Required in `.env`:
```
COINGECKO_API_KEY=your_api_key
GITHUB_TOKEN=your_token  # For cron jobs writing to repo
```

## Deployment

All services deploy to Railway via Docker:
- Backend: Port 8000
- Frontend: Next.js container
- Cron: Runs daily at 00:01 UTC
