# Hidaya Quant Partners

## Overview
An AI-driven quantitative trading research platform (a KASS Ventures creation) that uses machine learning to predict next-day stock price direction and backtest BUY/SELL strategies. Features yfinance market data, FinBERT news sentiment, scikit-learn ML models, walk-forward validation, dual-standard Shariah compliance (MSCI and AAOIFI), and a real-time paper trading system with 3 autonomous strategies.

## Architecture
- **Frontend**: Next.js (TypeScript + Tailwind CSS) on port 5000
- **Backend API**: Python Flask on port 5001
- **Database**: PostgreSQL (via DATABASE_URL)
- Next.js proxies `/api/*` requests to the Flask backend via rewrites in `next.config.ts`

## Project Structure

### Frontend (Next.js)
- `src/app/layout.tsx` — Root layout with metadata
- `src/app/page.tsx` — Landing page with hero, feature cards, and about section (public route)
- `src/app/dashboard/page.tsx` — Research dashboard with guided 3-step setup flow, then tabbed results (Research, News, Picks)
- `src/app/paper-trading/page.tsx` — Paper trading dev dashboard (admin only) with strategy cards, portfolio chart, trade log
- `src/app/globals.css` — Global styles with CSS variables for theming
- `src/components/Header.tsx` — Top bar with branding, nav links (Home, Dashboard, Dev for admins)
- `src/components/AnalysisSetup.tsx` — Guided 3-step setup: Pick Stocks, Configure Analysis, Run
- `src/components/TabBar.tsx` — Tab navigation component
- `src/components/ResearchTab.tsx` — Research & Analysis results
- `src/components/NewsTab.tsx` — News & Sentiment
- `src/components/PicksTab.tsx` — Today's Picks sidebar

### Backend (Flask API)
- `api_server.py` — Flask API server (port 5001) with endpoints:
  - `GET /api/health` — Health check
  - `GET /api/tickers/popular` — Popular ticker list
  - `POST /api/research/run` — Full research pipeline
  - `POST /api/news/sentiment` — FinBERT sentiment analysis
  - `POST /api/picks/rank` — Rank tickers with timing recommendations
  - `POST /api/shariah/screen` — Shariah compliance screening
  - `GET /api/paper-trading/status` — All 3 simulations' current state
  - `GET /api/paper-trading/trades` — Trade log (filterable by strategy)
  - `GET /api/paper-trading/snapshots` — Portfolio value history for charting
  - `POST /api/paper-trading/control` — Start/stop/reset simulations

### Paper Trading System
- `paper_trader.py` — Core trading engine with:
  - 3 strategies: Day Trades Top 10, All Categories, AI Best Performer
  - $1,000 initial capital each
  - 1-minute tick interval during market hours (9:30 AM – 4:00 PM ET, Mon–Fri)
  - AI-driven position sizing based on confidence scores
  - Transaction costs (0.1%) and slippage (0.05%)
  - Stop loss (-3%) and take profit (+5%)
  - Background thread auto-starts with API server
  - Model snapshot save/load by git commit hash
- **Database Tables**: simulations, positions, trade_log, portfolio_snapshots, model_snapshots
- **Simulation Period**: March 9–13, 2026

### Python Modules (Core Logic)
- `picks.py` — Today's Picks analysis engine
- `data_loader.py` — yfinance OHLCV data downloads
- `news_loader.py` — yfinance news + FinBERT sentiment scoring
- `features.py` — 17 quantitative features per ticker
- `model.py` — ML model catalog (RandomForest, GradientBoosting, LogisticRegression)
- `strategy.py` — BUY/SELL signal generation
- `backtest.py` — Coordinated portfolio backtest
- `research.py` — Multi-model research pipeline
- `shariah.py` — Shariah compliance screening (MSCI + AAOIFI)

### Config Files
- `next.config.ts` — Next.js config with API rewrites and allowedDevOrigins
- `tsconfig.json` — TypeScript configuration
- `postcss.config.mjs` — PostCSS with Tailwind CSS v4

## Authentication (Clerk)
- **Clerk** (@clerk/nextjs) handles sign-in/sign-up
- `src/middleware.ts` — Protects all routes except /sign-in, /sign-up, /api/health, /api/webhooks
- Admin emails: tahir.altalib@gmail.com, musabsyed0@gmail.com (ADMIN_EMAILS env var)
- Admin role stored in Clerk publicMetadata.role = "admin"
- Header shows "Admin" badge + "Dev" link for admin users
- Required secrets: NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY, CLERK_SECRET_KEY

## Tech Stack
- **Next.js 16** + React 19 + TypeScript — frontend
- **Tailwind CSS v4** — styling
- **Clerk** — authentication
- **Recharts** — charting library
- **Lucide React** — icons
- **Flask + flask-cors** — Python API backend
- **PostgreSQL + psycopg2** — database for paper trading
- **yfinance** — market data
- **scikit-learn** — ML models
- **transformers + torch** — FinBERT sentiment analysis

## Workflows
- `Start application` — `bash start.sh` (builds Next.js then runs production server on port 5000)
- `API Server` — `python api_server.py` (console, port 5001)

## Deployment (Split Architecture)

### Vercel (Frontend — Free Tier)
- Deploy the Next.js frontend from the GitHub repo
- Set these environment variables in Vercel:
  - `NEXT_PUBLIC_API_URL` — Your Render backend URL (e.g., `https://shariah-screener-api.onrender.com`)
  - `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` — Clerk publishable key
  - `CLERK_SECRET_KEY` — Clerk secret key
- When `NEXT_PUBLIC_API_URL` is set, frontend calls the backend directly
- When not set (local dev), calls go through Next.js rewrites to `localhost:5001`

### Render (Backend — Free Tier)
- Deploy from the same GitHub repo
- Uses `render.yaml` for configuration
- Build command: `pip install -r render_requirements.txt`
- Start command: `gunicorn api_server:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
- Set these environment variables in Render:
  - `DATABASE_URL` — PostgreSQL connection string
  - `CORS_ORIGINS` — Comma-separated allowed origins (e.g., `https://your-app.vercel.app`)
- Free tier spins down after 15 min idle (cold start ~30-60s on first request)

### Deployment Files
- `vercel.json` — Vercel build configuration
- `render.yaml` — Render service configuration
- `render_requirements.txt` — Python dependencies for Render (separate from pyproject.toml)
- `.env.example` — Template for all required environment variables
- `src/lib/api.ts` — API URL helper (reads NEXT_PUBLIC_API_URL)

### GitHub Repository
- https://github.com/tahiraltalib07-max/shariah_screener_kass

## Important Notes
- Next.js runs in **production mode** (build + start) to avoid OOM kills in dev mode
- Code changes require restarting the "Start application" workflow to trigger a rebuild
- `SignedIn` component does NOT exist in installed @clerk/nextjs version — use `isLoaded && user` pattern
- `start.sh` has auto-restart loop in case the server exits
- Short timeframes (1mo, 3mo) may not have enough data for ML training — 1 Year or more recommended
- Research pipeline takes 1-3 minutes depending on ticker count
- Picks analysis takes 2-5 minutes for full 45-ticker scan
- Paper trader auto-starts with API server, creates simulations on first run
- Picks cache: `.cache/picks_YYYY-MM-DD.json` (weekend-aware, uses Friday's date on Sat/Sun)

## Key Constraints
- MAX_TICKERS = 10 for research pipeline
- DEFAULT_PICKS_TICKERS = 45 tickers for Today's Picks
- All table indexes start from 1
- Trade recommendations + Shariah compliance render FIRST before charts
- FinBERT label order: {0: 'positive', 1: 'negative', 2: 'neutral'}
