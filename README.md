# AeroSense

[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-14+-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-D71F00?style=flat&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org)
[![React](https://img.shields.io/badge/React-18.2-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev)
[![Vite](https://img.shields.io/badge/Vite-5.1-646CFF?style=flat&logo=vite&logoColor=white)](https://vitejs.dev)
[![Pytest](https://img.shields.io/badge/Tests-336%20Passed-brightgreen?style=flat&logo=pytest&logoColor=white)](https://pytest.org)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Real-time environmental intelligence, statistical anomaly detection, time-series forecasting, and actionable health insights platform.**

---

## 📌 Problem & Solution

* **The Problem**: Atmospheric pollution ($\text{PM}_{2.5}$, $\text{PM}_{10}$, $\text{NO}_2$, $\text{O}_3$) poses acute health hazards, yet raw telemetry remains siloed from weather conditions. Standard monitoring systems lack automated outlier detection, short-term trajectory forecasting, and actionable public guidance.
* **The Solution**: **AeroSense** is an end-to-end environmental platform that continuously ingests air quality and meteorological telemetry, computes rolling statistical baselines, detects $Z$-score anomalies, projects deterministic short-term trends, and synthesizes multi-layer predictive intelligence into plain-language health advisories.

---

## ✨ Key Features

- **🌐 Live Telemetry & Geocoding**: Real-time multi-pollutant and meteorological data ingestion via OpenWeather APIs across monitored metropolitan centers (Nashik, Mumbai, Pune, Delhi, Bengaluru) and global query search.
- **🔍 Statistical Anomaly Detection**: Automated $Z$-score outlier engine ($|z| \ge 2.0$) categorizing atmospheric events across four severity tiers (`low`, `medium`, `high`, `critical`) with relational event persistence.
- **📈 OLS Trend Forecasting**: Deterministic Ordinary Least Squares linear regression projecting short-term parameter trajectories with uncertainty bounds and zero-clamp safety guards.
- **🧠 Predictive Intelligence Synthesis**: Multi-service engine consolidating recent anomalies, live observations, and forecast slopes to assess atmospheric condition (`improving`, `worsening`, `stable`), primary risk tier, narrative outlook, and health advisories.
- **⏱️ Automated Ingestion Scheduler**: Concurrency-protected background task execution with configurable intervals, heartbeat tracking, and health telemetry.
- **💻 Modern Glassmorphic Dashboard**: Fast, responsive dark-mode React interface featuring live telemetry cards, interactive SVG trend charts, anomaly event feeds, and predictive summaries.

---

## 🏗️ System Architecture

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        React Frontend (Vite)                           │
│  - DashboardHeader    - LocationSelector     - MetricCards (PM/AQI/Wx) │
│  - AlertsList         - PredictiveIntelCard  - TrendCharts (SVG)       │
│  - AnomaliesList      - HistoricalStats      - Live Search Bar         │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / REST APIs
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend Engine                          │
│                                                                        │
│  ┌──────────────────────┐  ┌────────────────────┐  ┌────────────────┐ │
│  │ Environmental Routes │  │ Dashboard Routes   │  │ Trend & Stats  │ │
│  └──────────┬───────────┘  └──────────┬─────────┘  └───────┬────────┘ │
│             │                         │                    │          │
│  ┌──────────▼───────────┐  ┌──────────▼─────────┐  ┌───────▼────────┐ │
│  │ Anomaly Engine (Z)   │  │ OLS Forecast Engine│  │ Predictive Svc │ │
│  └──────────┬───────────┘  └──────────┬─────────┘  └───────┬────────┘ │
│             │                         │                    │          │
│  ┌──────────▼─────────────────────────▼────────────────────▼────────┐ │
│  │ Background Ingestion Scheduler (APScheduler & Thread Locks)      │ │
│  └────────────────────────────────────┬─────────────────────────────┘ │
└───────────────────────────────────────┼────────────────────────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    ▼                                       ▼
     ┌────────────────────────────┐          ┌────────────────────────────┐
     │   PostgreSQL 14+ Database  │          │   OpenWeather APIs         │
     │  - environmental_readings  │          │  - Air Pollution API       │
     │  - environmental_anomalies │          │  - Current Weather API     │
     │  - Alembic Migrations      │          │  - Geocoding API           │
     └────────────────────────────┘          └────────────────────────────┘
```

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Python-dotenv |
| **Data & ORM** | PostgreSQL 14+, SQLAlchemy 2.0, Psycopg 3, Alembic |
| **Background Tasks** | Asyncio, Threading Locks, APScheduler |
| **Frontend** | React 18, Vite 5, Vanilla CSS (Design Tokens & Glassmorphism), Lucide React |
| **Testing & QA** | Pytest, TestClient, AnyIO |

---

## 📸 Demo & Dashboard Preview

```text
┌──────────────────────────────────────────────────────────────────────────┐
│  AeroSense  [ Nashik ▼ ]   [ Live Search City... ]        ● System Live  │
├──────────────────────────────────────────────────────────────────────────┤
│  [ PM2.5: 14.2 µg/m³ ]  [ AQI: 2 (Fair) ]  [ Temp: 24.5 °C ]  [ Wind ]   │
├──────────────────────────────────────────────────────────────────────────┤
│  Predictive Intelligence                                                 │
│  Condition: Improving | Risk: Moderate | Outlook: Steady PM2.5 decline   │
├──────────────────────────────────────────────────────────────────────────┤
│  Interactive Historical Trend (24h)            Recent Anomalies Feed     │
│  [ ~~~ SVG Multi-Series Trend Chart ~~~ ]     [ ! ] PM10 Spike (+2.8σ)   │
└──────────────────────────────────────────────────────────────────────────┘
```
*(Deploy the local setup below to explore the live interactive interface)*

---

## 🚀 Local Setup Instructions

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** & **npm**
- **PostgreSQL 14+** (configured with local or cloud instance)

### 1. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your OPENWEATHER_API_KEY and DATABASE_URL

# Apply database migrations
alembic upgrade head

# Start FastAPI development server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start Vite development server
npm run dev
```
Open `http://localhost:5173` in your browser to access the dashboard.

---

## 🔌 Key API Capabilities

| Category | Endpoints / Description |
| :--- | :--- |
| **Live Telemetry** | `GET /api/v1/data/{city}`, `GET /api/v1/locations` — Real-time air quality, pollutants, and weather. |
| **Live Global Search**| `GET /api/v1/dashboard/live?q={city}` — On-demand geocoding and live environmental dashboard. |
| **History & Baselines**| `GET /api/v1/history/{city}`, `GET /api/v1/analytics/{city}`, `GET /api/v1/trends/{city}` — Time-series observations, moving percentiles, and chronological trend series. |
| **Anomaly Intelligence**| `POST /api/v1/anomalies/{city}/detect`, `GET /api/v1/anomalies/{city}/stored`, `GET /api/v1/anomalies/{city}/insights` — Statistical deviation detection, event history, and dominant pollutant identification. |
| **Predictive Insights**| `GET /api/v1/forecast/{city}`, `GET /api/v1/predictive-insights/{city}` — OLS trajectory projections, risk scores, atmospheric outlook, and health advisories. |
| **System Diagnostics** | `GET /health`, `GET /api/v1/database/health`, `GET /api/v1/scheduler/health` — Service lifecycle, DB connection pooling, and background job status. |

---

## 🧪 Testing & Verification

Comprehensive automated test suite covering unit functionality, mathematical algorithms, API routes, and database integration:

```bash
cd backend
.\venv\Scripts\pytest -v -m "integration or not integration"
```

- **Backend Test Suite**: **336 / 336 tests passed** (100% pass rate)
  - Unit tests: 289 passed
  - Database & integration tests: 47 passed
- **Frontend Production Build**: `npm run build` completed cleanly (0 errors, 187 kB JS bundle).
- **Security & Hygiene**: Zero secrets tracked, parameter masking in logs, duplicate ingestion guards, and SQL injection protection via SQLAlchemy ORM.

---

## 🔮 Future Scope

1. **Multi-Variate Machine Learning Models**: Introduce non-linear models (e.g. XGBoost / LSTM) combining regional meteorological forecasts with historical traffic patterns for 72-hour forecast horizons.
2. **Spatial GIS Heatmap Interpolation**: Implement Inverse Distance Weighting (IDW) to render continuous geographic air quality heatmaps between sensor nodes.
3. **Automated Notification Webhooks**: Add user-configurable webhook and email alert subscriptions triggered by critical anomaly detections.

---

## 👤 Author

**Kartik Indusane**
- GitHub: [@kartikindusane05-droid](https://github.com/kartikindusane05-droid)
- Repository: [AeroSense](https://github.com/kartikindusane05-droid/AeroSense)

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
