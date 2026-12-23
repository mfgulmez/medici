# Medici

An automated investment tracking, signal generation, and portfolio management system for Turkish financial markets. Built with **Hexagonal (Ports & Adapters) Architecture** on Python 3.11+, with a modern **React 19** dashboard and **Docker Compose** deployment.

> **Named after** the Medici banking dynasty — bringing systematic, data-driven discipline to personal investment management.

## ✨ Key Features

- **Real-time Portfolio Tracking** — Multi-asset portfolio with live valuations from TEFAS, BIST, TCMB, and gold markets
- **Technical Signal Engine** — Rule-based signal generation with 13+ signal types (DIP_BUY, RSI, SMA_CROSSOVER, MACD, Bollinger Bands, Stop-Loss, etc.)
- **Market Regime Detection** — Adaptive Bull/Neutral/Bear regime classification with automatic allocation shifts
- **Backtesting Suite** — Full historical simulation engine with Monte Carlo validation, walk-forward analysis, and strategy optimization
- **KAP Disclosure Analysis** — LLM-powered sentiment analysis of Borsa İstanbul public disclosures (Gemini API)
- **İşBank Integration** — Automated statement sync via email (IMAP), Excel/CSV upload, text paste, and live browser scraping (Playwright)
- **React Dashboard** — Modern SPA built with React 19 + Vite + TailwindCSS 4, featuring interactive charts, dark mode, and animated transitions
- **Email Notifications** — Automated signal alerts, daily portfolio summaries, and weekly performance reports
- **IPO Tracking** — Monitors upcoming IPOs from halkarz.com with regime-gated alert signals
- **Order Execution Management** — OEMS with Taban lockup validation and TEFAS valör compliance
- **Background Task Queue** — Redis-backed arq worker for scheduled data fetching, signal evaluation, and report generation
- **Docker Compose Deployment** — Full-stack containerized setup (Backend + Worker + Frontend + Redis)
- **CI/CD** — GitHub Actions pipelines with Ruff, mypy, pytest, and Codecov

---

## 🏗️ Architecture

The project follows a strict **Hexagonal (Ports & Adapters)** pattern. Every module depends only on `Protocol` interfaces defined in `core/ports.py`, never on concrete implementations. The composition root (`main.py`) is the single place that wires adapters to ports.

```
src/
├── core/            # Shared kernel: Protocol ports, domain models, config, taxonomy, resilience, storage quotas
│   ├── resilience.py    — CircuitBreaker, retry with backoff, StaleCacheEntry
│   └── storage_quota.py — Disk space monitoring, report retention & log rotation
├── market/          # Market data adapters: TEFAS, TCMB, BIST, Gold, IPO, KAP
│   └── adapters/    #   ├── tefas_adapter.py    — Mutual fund NAV data
│                    #   ├── tcmb_adapter.py     — FX rates & policy rate
│                    #   ├── bist_adapter.py     — BIST stock prices (via yfinance)
│                    #   ├── gold_adapter.py     — Gram gold price (TRY)
│                    #   ├── ipo_adapter.py      — Upcoming IPO scraper
│                    #   └── kap_adapter.py      — Public disclosure fetcher
├── portfolio/       # Portfolio management: tracking, valuation, allocation, rebalancing
│   ├── tracker.py       — Holdings & trade CRUD, valör settlement
│   ├── valuator.py      — Real-time portfolio valuation
│   ├── allocator.py     — Confidence-Based Risk Parity + Kelly allocation
│   ├── rebalancer.py    — Drift detection & rebalance order generation
│   ├── risk_manager.py  — Position sizing & risk limits
│   └── covariance.py    — Rolling covariance & correlation utilities
├── signals/         # Signal generation engine
│   ├── engine.py        — Orchestrates all signal rules
│   ├── indicators.py    — Technical indicators (SMA, RSI, ATR, MACD, Bollinger)
│   ├── regime_detector.py — Multi-factor market regime classification
│   ├── kap_analyzer.py  — LLM-powered KAP disclosure analysis (Gemini)
│   └── rules/           — Pluggable signal rules
│       ├── __init__.py      — DipBuyRule, CeilingBreakRule, IPO alerts, StrategyRules factory
│       ├── bollinger_rule.py — Bollinger Band breakout signals
│       ├── macd_rule.py     — MACD crossover signals
│       └── stop_loss_rule.py — Trailing stop-loss, portfolio drawdown, time-based stop
├── backtest/        # Backtesting & optimization suite
│   ├── engine.py        — Full backtest simulation engine
│   ├── simulator.py     — MockStorage & MockMarketService for isolated simulations
│   ├── data_loader.py   — Historical price data loader with SQLite cache
│   ├── metrics.py       — Performance metrics (Sharpe, Alpha, Beta, VaR, Sortino, etc.)
│   ├── plotter.py       — Interactive HTML report generation (Plotly)
│   ├── monte_carlo.py   — Monte Carlo validation (bootstrap & random-weight)
│   ├── optimizer.py     — Grid search & random search strategy optimization
│   ├── walk_forward.py  — Rolling window walk-forward analysis
│   └── models.py        — BacktestConfig, BacktestResult, DailySnapshot, etc.
├── execution/       # Order Execution Management System
│   └── oems.py          — Order validation (Taban lockup, TEFAS valör rules)
├── sync/            # İşBank statement synchronization
│   ├── coordinator.py   — Orchestrates all sync pipelines
│   ├── email_parser.py  — IMAP email + PDF/XML trade confirmation parser
│   ├── excel_parser.py  — Excel/CSV statement file parser
│   ├── text_parser.py   — Copy-paste text parser (İş Bankası UI output)
│   ├── browser_sync.py  — Live Playwright browser scraper (CDP/Stealth mode)
│   ├── reconciler.py    — Bank ↔ local portfolio reconciliation engine
│   └── models.py        — ParsedHolding, ParsedPortfolio, ParsedTrade, etc.
├── notifications/   # Email notification system
│   ├── service.py       — NotificationService (signal alerts, daily/weekly reports)
│   ├── adapters/        — EmailAdapter (SMTP/Gmail)
│   └── templates/       — Jinja2 HTML email templates
├── persistence/     # Data storage layer
│   ├── adapters/
│   │   └── sqlite_adapter.py — SQLite implementation of all StoragePort protocols
│   ├── repository.py   — Repository pattern facade
│   └── migrations/      — Schema migration files (001_initial through 014_universe_membership)
├── dashboard/       # FastAPI REST API & legacy static UI
│   ├── server.py        — FastAPI application factory with auth & CORS middleware
│   ├── api.py           — API router aggregation
│   ├── deps.py          — Dependency injection (FastAPI Depends)
│   ├── schemas.py       — Pydantic response models
│   ├── routes/          — API route modules
│   │   ├── portfolio.py — Portfolio endpoints
│   │   ├── signals.py   — Signal & rebalance endpoints
│   │   ├── market.py    — Market data endpoints
│   │   ├── backtest.py  — Backtest & optimize endpoints
│   │   ├── kap.py       — KAP disclosure endpoints
│   │   └── sync.py      — Statement sync endpoints
│   └── static/          — Legacy SPA (HTML + vanilla JS)
├── dashboard-client/  # Modern React 19 SPA (Vite + TailwindCSS 4)
│   ├── src/
│   │   ├── pages/       — Dashboard, Backtest, NotFound
│   │   ├── components/  — Dashboard widgets, modals, backtest, layout, UI primitives
│   │   ├── hooks/       — useBacktest, useDashboardData, useSync
│   │   ├── services/    — Axios API client
│   │   ├── stores/      — Zustand state management
│   │   └── lib/         — Utility functions
│   └── vite.config.js   — Dev proxy to FastAPI backend
├── services/        # Application services (orchestration layer)
│   ├── backtest.py      — BacktestService & BacktestResultStore (JSON persistence)
│   ├── signals.py       — SignalApplicationService (signal + rebalance orchestration)
│   └── market.py        — MarketQueryService (aggregated market data)
├── worker.py        # arq background worker (Redis-backed cron jobs)
└── scripts/         # Utility & diagnostic scripts
    ├── backfill_history.py  — Historical price data backfill
    ├── inspect_db.py        — Database inspection tool
    ├── dump_isbank_dom.py   — İşBank DOM diagnostic dumper
    └── ...                  — Various maintenance & debug scripts
```

### Core Domain Models

| Model | Description |
|:---|:---|
| `Holding` | Asset position (code, type, quantity, cost basis, purchase date) |
| `Trade` | Executed trade record (BUY/SELL with price, date, notes) |
| `Signal` | Trading signal (13+ types, confidence score, action recommendation) |
| `Order` | Validated execution order with status tracking |
| `PricePoint` | Historical price data point (date, price, high, low) |
| `PortfolioSnapshot` | Point-in-time portfolio state for historical tracking |
| `KAPDisclosure` | Processed KAP public disclosure with sentiment & impact score |
| `AllocationTarget` | Asset allocation target with regime-specific weights |

### Supported Asset Types

`MONEY_MARKET` · `EQUITY` · `FOREIGN_EQUITY` · `FIXED_INCOME` · `GOLD` · `DEPOSIT` · `CASH` · `IPO` · `CURRENCY` · `TEFAS_FUND` · `BES_FUND`

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+ & [pnpm](https://pnpm.io/) 12+ (for the monorepo & React dashboard)
- (Optional) Docker & Docker Compose — for containerized deployment
- (Optional) Google Chrome — for İşBank browser sync
- (Optional) Gmail App Password — for email notifications & IMAP sync
- (Optional) Gemini API Key — for KAP disclosure analysis

### 1. Install Dependencies

**Backend** (using [uv](https://docs.astral.sh/uv/)):

```bash
git clone <repository-url>
cd investment

# Install uv (if not installed)
pip install uv

# Create venv and install all dependencies
uv sync --all-extras --dev
```

**Frontend & Monorepo** (using [pnpm](https://pnpm.io/)):

```bash
pnpm install
```

Or via the root script:

```bash
pnpm run install:all
```

### 2. Configure Environment

Copy and edit the environment file:

```bash
cp .env.example .env
```

| Variable | Description |
|:---|:---|
| `SMTP_PASSWORD` | Gmail App Password for sending notifications |
| `IMAP_PASSWORD` | Gmail App Password for email statement sync |
| `GEMINI_API_KEY` | Google Gemini API key for KAP disclosure analysis |
| `DASHBOARD_PASSWORD` | Password for dashboard login (optional) |
| `ISBANK_CUSTOMER_ID` | İşBank customer ID for browser sync |
| `ISBANK_PASSWORD` | İşBank password for browser sync |

Edit `config/settings.json` for detailed configuration (auto-created on first run):

```jsonc
{
  "portfolio": {
    "initial_capital": "3200",
    "active_regime": "NEUTRAL",
    "rebalance_drift_threshold": 0.07
  },
  "signals": {
    "dip_buy_atr_multiplier": 2.0,
    "profit_take_atr_multiplier": 3.0,
    "rsi_oversold": 30,
    "rsi_overbought": 70
  },
  "notifications": {
    "email_to": "your-email@gmail.com",
    "email_from": "your-app-email@gmail.com"
  }
}
```

### 3. Run (Development)

**Option A: Full-stack dev with hot-reload** (recommended)

```bash
npm run dev
```

This runs both the FastAPI backend and the Vite React frontend concurrently (via `concurrently`). The React dev server at `http://localhost:5173` proxies API calls to the backend at `http://localhost:8000`.

**Option B: Backend only** (legacy static UI)

```bash
python main.py
```

Open `http://localhost:8000` in your browser.

### 4. Run with Docker Compose

```bash
docker compose up --build
```

This starts four services:

| Service | Port | Description |
|:---|:---:|:---|
| `backend` | 8000 | FastAPI API server |
| `frontend` | 5173 | Vite React dev server |
| `worker` | — | arq background task worker |
| `redis` | 6379 | Redis for task queue |

### 5. Run Scheduler (Standalone)

For standalone operation without Docker/Redis:

```bash
# Continuous mode (runs in background with scheduled tasks)
python scheduler.py

# Single-shot mode (for Windows Task Scheduler integration)
python scheduler.py --once

# Include daily portfolio report
python scheduler.py --once --daily-report
```

### 6. Set Up Windows Task Scheduler (Optional)

```powershell
# Create a daily task at 18:30
schtasks /create /tn "Medici" /tr "path\to\venv\Scripts\python.exe path\to\scheduler.py --once --daily-report" /sc daily /st 18:30
```

---

## 📊 Investment Strategy

### Market Regime System

Medici uses a **multi-factor market regime detector** that classifies the market into three states. Each regime has its own optimal asset allocation:

| Regime | Money Market | Equity | Foreign Equity | Fixed Income | Gold | IPO |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| 🐂 **BULL** | 15% (TIV) | 45% (TTE+TIE) | 25% (YAY) | — | — | 15% |
| ⚖️ **NEUTRAL** | 30% (TIV) | 30% (TIE) | 20% (AFA) | — | 10% (GLD) | 10% |
| 🐻 **BEAR** | 50% (TIV) | 15% (AYA) | — | 15% (IPV) | 15% (GLD) | 5% |

### Signal Types

| Signal | Action | Description |
|:---|:---:|:---|
| `DIP_BUY` | BUY | ATR-based dip detection (price drops > N × ATR) |
| `PROFIT_TAKE` | SELL | ATR-based profit taking (gains > N × ATR) |
| `SMA_CROSSOVER` | BUY/SELL | Golden cross / Death cross (SMA-20 vs SMA-50) |
| `RSI` | BUY/SELL | RSI oversold (< 30) / overbought (> 70) signals |
| `MACD_CROSSOVER` | BUY/SELL | MACD line crossing signal line |
| `BOLLINGER_BAND` | BUY/SELL | Price touching/breaking Bollinger Bands |
| `CEILING_BREAK` | BUY | Price breaking new 52-week highs |
| `HIGH_VOLATILITY` | SELL | Abnormal volatility spike detection |
| `STOP_LOSS` | SELL | Trailing stop-loss, drawdown, and time-based stops |
| `REBALANCE` | BUY/SELL | Portfolio drift exceeds threshold (default: 7%) |
| `IPO_ALERT` | BUY | Upcoming IPO detected with regime-gated confidence |
| `KAP_ALERT` | BUY/SELL | KAP disclosure sentiment analysis (Gemini LLM) |
| `RATE_CUT` | BUY | Central bank rate cut opportunity |

### Capital Allocation

Signals are converted to orders using **Confidence-Based Risk Parity** with Kelly Criterion position sizing:

1. Signal confidence (0–100) determines base allocation weight
2. Kelly fraction from 30-day price history determines optimal bet size
3. Rolling covariance & correlation penalties reduce concentration risk
4. Position sizes are capped by risk manager limits

---

## 🔧 API Reference

### Portfolio

| Method | Endpoint | Description |
|:---|:---|:---|
| `GET` | `/api/portfolio` | Current portfolio summary with live valuations |
| `GET` | `/api/performance?days=30` | Portfolio performance history for charting |
| `GET` | `/api/balance` | Current cash balance |
| `POST` | `/api/trades` | Log a manual trade |
| `GET` | `/api/rebalance` | Check drift & get rebalance orders |

### Market Data

| Method | Endpoint | Description |
|:---|:---|:---|
| `GET` | `/api/market` | FX rates (USD, EUR), gold price, policy rate |
| `GET` | `/api/market/all` | Full market overview (TEFAS, BIST, IPOs, etc.) |
| `GET` | `/api/market/fund/{code}` | Individual fund detail & historical NAV |
| `GET` | `/api/market/bist` | BIST stock data & financial ratios |
| `GET` | `/api/market/history?asset={code}&date={YYYY-MM-DD}` | Historical price lookup |

### Signals

| Method | Endpoint | Description |
|:---|:---|:---|
| `GET` | `/api/signals` | Active trading signals + rebalance recommendations |

### KAP Disclosures

| Method | Endpoint | Description |
|:---|:---|:---|
| `GET` | `/api/kap/disclosures` | Processed KAP disclosures with sentiment analysis |
| `POST` | `/api/kap/check` | Manually trigger KAP disclosure check |
| `GET` | `/api/kap/raw?code={TICKER}` | Raw KAP data for a specific stock code |
| `GET` | `/api/kap/raw/codes` | All stock codes with available KAP data |

### Sync (İşBank Integration)

| Method | Endpoint | Description |
|:---|:---|:---|
| `POST` | `/api/sync/email` | Trigger email statement sync (IMAP) |
| `POST` | `/api/sync/upload` | Upload Excel/CSV statement file |
| `POST` | `/api/sync/paste` | Submit copy-pasted İşBank text |
| `POST` | `/api/sync/browser` | Launch live browser scraper (Playwright) |
| `GET` | `/api/sync/pending` | View pending trades awaiting approval |
| `POST` | `/api/sync/approve/{id}` | Approve a pending trade |
| `GET` | `/api/sync/status` | Current sync status |
| `GET` | `/api/sync/history` | Sync log history |

### Backtesting

| Method | Endpoint | Description |
|:---|:---|:---|
| `POST` | `/api/backtest/run` | Run backtest simulation |
| `POST` | `/api/optimize/run` | Run strategy parameter optimization |
| `GET` | `/api/backtest/report/{name}` | Serve generated HTML report |
| `GET` | `/api/backtest/history` | List saved backtest results |
| `GET` | `/api/backtest/result/{id}` | Retrieve a specific backtest result |
| `GET` | `/api/backtest/export/csv` | Export trade log as CSV download |

---

## 📈 Backtesting Suite

The backtesting system provides a comprehensive simulation environment:

### Core Engine
- Full historical simulation with real TEFAS NAV data
- Configurable parameters: ATR multipliers, RSI thresholds, Kelly sizing
- Cash yield accrual (money market equivalent return)
- Slippage and commission modeling
- Lookahead bias protection (MockMarketService enforces date boundaries)

### Performance Metrics
Sharpe Ratio · Sortino Ratio · Calmar Ratio · Max Drawdown · Alpha · Beta · CAPM Regression · Value at Risk (VaR) · Information Ratio · Tracking Error · Win Rate · Profit Factor

### Monte Carlo Validation
- Bootstrap resampling of daily returns
- Random weight sensitivity analysis
- Confidence interval estimation for Sharpe ratios
- Overfitting detection

### Walk-Forward Analysis
- Rolling window out-of-sample testing
- Multiple Turkish market presets (standard, crisis, recovery)
- Out-of-sample vs in-sample performance comparison

### Strategy Optimizer
- Grid search and random search over parameter space
- Stability analysis around optimal parameters
- Multi-objective optimization (Sharpe, Sortino, Calmar)
- Parameter sensitivity heatmaps

### Report Generation
- Interactive HTML reports with Plotly charts
- Equity curve, drawdown, monthly return heatmap
- Trade log with cost breakdown
- KPI cards with key performance metrics

### Result Persistence
- Backtest results saved as JSON files with summary metadata
- Result comparison with metric deltas
- CSV export of trade logs

---

## 🖥️ Dashboard

### React SPA (Primary)

The modern dashboard is built with:

| Technology | Purpose |
|:---|:---|
| **React 19** | UI framework |
| **Vite 8** | Build tool & dev server |
| **TailwindCSS 4** | Utility-first styling |
| **TanStack React Query** | Server state management with persistence |
| **Zustand** | Client state management |
| **Framer Motion** | Animations & transitions |
| **Chart.js + react-chartjs-2** | Portfolio & performance charts |
| **Lightweight Charts** | TradingView-style financial charts |
| **Radix UI** | Accessible dialog & tab primitives |
| **Lucide React** | Icons |
| **React Hook Form + Zod** | Form validation |
| **React Router** | Client-side routing |
| **Sonner** | Toast notifications |
| **Axios** | HTTP client |

#### Pages

| Page | Components |
|:---|:---|
| **Dashboard** | PortfolioOverview, HoldingsTable, MarketOverview, ActiveSignals, KapDisclosures, TradeHistoryTable |
| **Backtest** | BacktestForm, BacktestHistoryList, StandardResults, OptimizerResults, ComparisonResults |

#### Modals

BalanceModal · BistDetailModal · FundDetailModal · IpoDetailModal · KapDetailModal · SignalDetailModal · SyncModal · TradeModal

### Legacy SPA

A lightweight HTML + vanilla JS + Chart.js dashboard served directly by FastAPI at `http://localhost:8000`. Still functional but superseded by the React client.

---

## 🔄 İşBank Sync Pipelines

Medici supports four methods to synchronize your İşBank portfolio:

| Method | Source | How It Works |
|:---|:---|:---|
| **Email Sync** | Gmail IMAP | Fetches unread İşBank trade confirmation PDFs/XMLs |
| **Excel Upload** | File upload | Parses `.xlsx` / `.csv` statement exports |
| **Text Paste** | Copy-paste | Parses raw text from İşBank web interface |
| **Browser Scraper** | Live Chrome | Playwright-based automation with 2FA support (CDP/Stealth) |

All sync methods feed into the **Reconciliation Engine** which:
1. Compares parsed bank data against local database state
2. Identifies new holdings, closed positions, and quantity differences
3. Generates pending trades for user approval
4. Applies approved changes atomically

---

## ⏰ Background Worker

### arq + Redis (Docker / Production)

The `worker.py` module runs as a separate process using [arq](https://arq-docs.helpmanual.io/) with Redis as the message broker:

| Task | Schedule |
|:---|:---|
| Fetch & cache market prices | Every 15 minutes |
| Take portfolio snapshot | Every hour |
| Evaluate trading signals | Every 30 minutes |
| Check KAP disclosures | Every 5 minutes |
| Check rebalance drift | Daily at 18:35 |
| Send daily report | Daily at 19:00 |
| Send weekly report | Sundays at 20:00 |

### Standalone Scheduler

For non-Docker setups, `scheduler.py` provides the same scheduling via the `schedule` library, running in-process without Redis.

---

## 🧪 Testing

The project has a comprehensive test suite organized into three tiers:

```bash
# Unit tests (pure logic, no external dependencies)
uv run pytest tests/unit/ -v

# Integration tests (real SQLite, API contract validation)
uv run pytest tests/integration/ -v

# All tests with coverage report
uv run pytest --cov=src tests/

# Performance tests (Locust load testing)
locust -f tests/performance/locustfile.py
```

### Test Structure

| Tier | Location | Files | Scope |
|:---|:---|:---:|:---|
| Unit | `tests/unit/` | 194 | Signal rules, indicators, portfolio, adapters, parsers, backtest, config, API routes |
| Integration | `tests/integration/` | 30 | SQLite adapter, API contracts, portfolio workflow, KAP workflow, intraday & optimizer |
| Chaos | `tests/chaos/` | 1 | Circuit breaker, SQLite WAL locks, API 429/500 retries, storage quota retention |
| Performance | `tests/performance/` | 1 | Locust load test simulating dashboard users |

### Test Coverage Areas
- Signal rules & engine evaluation
- Portfolio allocation & rebalancing (including edge cases)
- Technical indicators (SMA, RSI, ATR, MACD, Bollinger)
- Market adapter responses (TEFAS, TCMB, BIST, Gold, IPO)
- Statement parsers (Email, Excel, Text, Browser)
- Reconciliation & sync coordinator (including recovery scenarios)
- Dashboard API endpoints & error handling
- Backtest engine, metrics, Monte Carlo, walk-forward, optimizer
- Configuration loading & validation
- KAP disclosure pipeline
- Lookahead bias detection
- Covariance & correlation utilities
- Result store persistence & comparison

---

## 🔁 CI/CD & DevSecOps

The repository uses GitHub Actions for Continuous Integration (CI) and Continuous Deployment (CD), heavily focused on 2026 DevSecOps standards.

### CI Pipeline (`.github/workflows/ci.yml`)
Runs on push/PR to `main` and `develop` branches:
1. **Code Quality & Tests**:
   - **Format & Lint** — `ruff format --check` & `ruff check`
   - **Test & Coverage** — `pytest` with coverage uploaded to Codecov
2. **Shift-Left Security**:
   - **SAST** — Runs **Semgrep** to detect logic flaws and hardcoded secrets in the Python codebase.
   - **SCA & Container Scanning** — Builds the Docker image locally and scans it with **Trivy** to detect vulnerable OS packages and Python dependencies (CVEs).

### CD & Release Pipeline (`.github/workflows/cd.yml`)
Triggered automatically when a new release tag (e.g., `v1.0.0`) is pushed, or manually via `workflow_dispatch`:
1. **Automated Builds** — Builds the multi-stage Docker image via Docker Buildx.
2. **Container Registry** — Pushes the tagged image to the GitHub Container Registry (GHCR).
3. **Artifact Integrity**:
   - **SBOM Generation** — Uses **Syft** to generate a Software Bill of Materials.
   - **Cryptographic Signing** — Uses **Cosign** (keyless signing via OIDC) to sign the published Docker images, ensuring provenance.

### 🛡️ Hardening & Fault Tolerance Architecture

The Medici platform incorporates multi-layer security and resilience mechanisms:
- **Cryptographic Authentication**: Per-user salted `scrypt` password hashing (with legacy HMAC-SHA256 fallback), dynamic HMAC-SHA256 verification (`data/.session_secret`), opaque session tokens (`secrets.token_urlsafe`), CSRF validation, and IP-bound login rate limiting (5 attempts per 5 minutes).
- **Security Headers & CORS**: Strict CORS method/header scoping and HTTP headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Content-Security-Policy`).
- **Database Concurrency**: SQLite configured in `WAL` mode with a 5-second `busy_timeout` and automatic retry decorator (`@sqlite_retry`) for lock contention resilience.
- **Circuit Breakers & Rate Limiters**: Adaptive `CircuitBreaker` context managers wrap external APIs (TEFAS, TCMB, BIST, Gold) with stale-cache fallback options. Gemini LLM calls use a `TokenBucketRateLimiter`, header-based key transmission (`x-goog-api-key`), prompt injection sanitization, and JSON Schema validation.
- **Log Hygiene & Cleanup**: Log filters dynamically strip credential strings; an `atexit` hook guarantees headless Chrome process termination.
- **Immutability & Least Privilege**: Python base images pinned to SHA digests, non-root execution (`USER appuser`) with `/usr/sbin/nologin` shell, and Python stdlib health checks.
- **Shift-Left Security & Artifact Signing**: Custom Semgrep rules (`.semgrep/medici-rules.yml`), Trivy container vulnerability scanning, SPDX SBOM generation via Syft, and Cosign OIDC image signing.

---

## 🛠️ Data & Storage

- **Database**: SQLite (`data/medici.db`) via `sqlite3` / SQLAlchemy with auto-migration
- **Schema**: Core tables (`holdings`, `trades`, `signals`, `price_snapshots`, `portfolio_snapshots`, `cash_balance`, `pending_trades`, `sync_log`, `users`, `model_portfolios`, `universe_membership`, etc.) plus KAP tables
- **Migrations**: 14 versioned SQL files (`001_initial.sql` through `014_universe_membership.sql`)
- **Historical Cache**: SQLite-backed price data cache for backtesting
- **Market Cache**: In-memory TTL cache for live market data (configurable TTL)
- **Backtest Store**: JSON-based result persistence under `data/reports/`
- **KAP Data Lake**: Raw KAP disclosures stored under `data/raw/kap/`

---

## 📦 Dependencies

### Backend (Python)

| Category | Packages |
|:---|:---|
| **HTTP & Scraping** | `httpx`, `beautifulsoup4`, `defusedxml` |
| **Market Data** | `pytefas`, `isyatirimhisse`, `yfinance` |
| **Data & Optimization** | `pandas`, `scipy`, `optuna`, `openpyxl`, `pdfplumber` |
| **Web & Serialization** | `fastapi`, `uvicorn`, `python-multipart`, `jinja2`, `pyhumps`, `sqlalchemy` |
| **Browser Automation** | `playwright`, `playwright-stealth` |
| **Visualization** | `plotly` |
| **Task Queue** | `arq`, `redis` |
| **Configuration** | `python-dotenv`, `filelock` |
| **Dev / Testing** | `pytest`, `pytest-cov`, `pytest-mock`, `pytest-xdist`, `pytest-asyncio`, `locust`, `jsonschema`, `ruff`, `mypy` |

**Python 3.11+** required. Package management via [uv](https://docs.astral.sh/uv/) (`pyproject.toml` + `uv.lock`).

### Frontend (Node.js)

| Category | Packages |
|:---|:---|
| **Framework** | React 19, React Router 7, React DOM 19 |
| **Build** | Vite 8, `@vitejs/plugin-react` |
| **Styling** | TailwindCSS 4, `tailwind-merge`, `clsx` |
| **State** | TanStack React Query 5 (with persistence), Zustand 5 |
| **Charts** | Chart.js 4, `react-chartjs-2`, `lightweight-charts` 5 |
| **UI Components** | Radix UI (Dialog, Tabs), Lucide React, Sonner |
| **Forms** | React Hook Form 7, `@hookform/resolvers`, Zod 4 |
| **Animation** | Framer Motion 13 |
| **HTTP** | Axios |
| **Testing** | Vitest, Testing Library, Playwright |
| **Linting** | OxLint |

**Node.js 20+** required.

---

## 📁 Project Structure

```
investment/
├── main.py              # Composition root — wires all dependencies
├── scheduler.py         # Standalone scheduled task runner (continuous / single-shot)
├── run_backtest.py      # Standalone backtest runner (CLI)
├── Dockerfile           # Multi-stage Python backend image
├── docker-compose.yml   # Full-stack: Backend + Worker + Frontend + Redis
├── package.json         # Monorepo scripts (pnpm + Turborepo + concurrently)
├── pnpm-workspace.yaml  # pnpm workspace definition & security overrides
├── pnpm-lock.yaml       # Locked JS/TS workspace dependencies
├── turbo.json           # Turborepo task pipeline configuration
├── pyproject.toml       # Python project metadata, dependencies & tool config
├── uv.lock              # Locked Python dependency versions
├── .env.example         # Environment variable template
├── .github/
│   └── workflows/       # CI/CD: ci.yml (lint, test, SAST/Trivy) & cd.yml (GHCR, SBOM, Cosign)
├── config/
│   └── settings.json    # Application configuration (auto-created)
├── data/
│   ├── medici.db        # SQLite database (local, gitignored)
│   ├── reports/         # Generated backtest reports (local, gitignored)
│   └── raw/kap/         # Raw KAP disclosure data lake (local, gitignored)
├── packages/            # Shared & mobile workspace packages
│   ├── shared/          #   Shared Zod schemas & Zustand stores
│   └── mobile/          #   Expo / React Native mobile app
├── src/                 # Application source code (14 modules)
│   ├── core/            #   Shared kernel (ports, models, config, taxonomy)
│   ├── market/          #   Market data adapters
│   ├── portfolio/       #   Portfolio management
│   ├── signals/         #   Signal generation engine
│   ├── backtest/        #   Backtesting suite
│   ├── execution/       #   Order execution (OEMS)
│   ├── sync/            #   İşBank statement sync
│   ├── notifications/   #   Email notifications
│   ├── persistence/     #   SQLite storage & migrations
│   ├── dashboard/       #   FastAPI REST API & legacy static UI
│   ├── dashboard-client/#   React 19 SPA (Vite + TailwindCSS 4)
│   ├── services/        #   Application service layer
│   ├── scripts/         #   Utility & diagnostic scripts
│   └── worker.py        #   arq background worker
├── tests/               # Test suite
│   ├── unit/            # 194 unit test files (incl. API tests)
│   ├── integration/     # 30 integration test files
│   ├── chaos/           # Resilience & fault-injection tests
│   ├── performance/     # Locust load tests
│   ├── fixtures/        # Test data fixtures
│   └── conftest.py      # Shared pytest fixtures
└── scripts/             # Standalone operational scripts
    └── sync_historical_kaps.py
```

---

## ⚠️ Disclaimer

This system is for **educational and personal use only**. It generates **decision-support signals**, not automated trades. All trades must be executed manually via İşCep or İş Bankası İnternet Şubesi. Past performance does not guarantee future results. The developers assume no liability for financial losses.
