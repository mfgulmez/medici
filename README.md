# Investment Tracker — Automated System

An automated investment tracking and signal generation system for Turkish markets, built with a **Modular Monolith + Hexagonal (Ports & Adapters)** architecture.

## 🏗️ Architecture

```
src/
├── core/          # Shared kernel: ports (Protocol interfaces), models, config
├── market/        # Market data: TEFAS funds, TCMB FX/rates, gold prices
├── portfolio/     # Portfolio management: tracking, valuation, rebalancing
├── signals/       # Signal generation: technical indicators, strategy rules
├── notifications/ # Email alerts: daily reports, signal notifications
├── dashboard/     # Web UI: FastAPI server, Chart.js dashboard
└── persistence/   # Storage: SQLite adapter, repository pattern
```

Every module depends only on **Protocol interfaces** (`core/ports.py`), never on concrete implementations. The composition root (`main.py`) is the only place that wires adapters to ports.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd c:\Users\mfgul\investment
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure

Edit `config/settings.json` (created automatically on first run with defaults):

```json
{
  "notifications": {
    "email_to": "your-email@gmail.com",
    "email_from": "your-app-email@gmail.com",
    "smtp_password": "your-gmail-app-password"
  }
}
```

> **Gmail App Password**: Go to Google Account → Security → 2-Step Verification → App passwords → Generate.

### 3. Run Dashboard

```bash
python main.py
```

Open `http://localhost:8000` in your browser.

### 4. Run Scheduler

```bash
# Continuous mode (runs in background)
python scheduler.py

# Single-shot mode (for Windows Task Scheduler)
python scheduler.py --once
```

### 5. Set Up Windows Task Scheduler (Optional)

```powershell
# Create a daily task that runs at 18:30
schtasks /create /tn "InvestmentTracker" /tr "c:\Users\mfgul\investment\venv\Scripts\python.exe c:\Users\mfgul\investment\scheduler.py --once --daily-report" /sc daily /st 18:30
```

## 📊 Strategy

**Barbell Strategy** — 75% safe yield (money market fund) + 25% asymmetric upside (BIST equity fund).

| Asset | Weight | Product |
|:---|:---|:---|
| Money Market Fund | 75% | İş Portföy Para Piyasası Fonu (IPB) |
| BIST Equity Fund | 25% | Hisse Yoğun Yatırım Fonu / DJIST |

## 🔧 API Endpoints

| Method | Endpoint | Description |
|:---|:---|:---|
| GET | `/api/portfolio` | Current portfolio summary |
| GET | `/api/performance?days=30` | Performance history |
| GET | `/api/signals` | Active trading signals |
| GET | `/api/market` | Current market data |
| POST | `/api/trades` | Log a manual trade |
| GET | `/api/rebalance` | Check rebalance status |

## 🧪 Testing

```bash
pytest tests/unit/ -v          # Pure logic tests
pytest tests/integration/ -v   # Tests with real adapters
pytest --cov=src tests/        # Coverage report
```

## ⚠️ Disclaimer

This system is for educational purposes only. It generates **decision-support signals**, not automated trades. All trades must be executed manually via İşCep. Past performance does not guarantee future results.
