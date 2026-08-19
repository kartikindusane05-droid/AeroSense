# AeroSense — Intelligent Air Quality Monitoring, Anomaly Detection & Forecasting System

AeroSense is a real-time environmental intelligence platform that monitors air quality, analyzes atmospheric anomalies, projects short-term pollution trajectories, and delivers actionable health advisories.

---

## 📋 Executive Overview & System Guide

### 1. Problem Statement
Atmospheric air pollution—specifically particulate matter ($\text{PM}_{2.5}$, $\text{PM}_{10}$), ground-level ozone ($\text{O}_3$), and nitrogen dioxide ($\text{NO}_2$)—poses severe health risks and drives acute respiratory episodes. Traditional monitoring systems suffer from:
- **Telemetry Silos**: Air quality metrics and meteorological data (temperature, humidity, wind speed) are rarely correlated in real time.
- **Delayed Detection**: Acute pollution spikes and statistical outliers pass unnoticed without automated baseline tracking.
- **Lack of Actionable Foresight**: Raw numerical values fail to provide short-term trajectory forecasts or human-readable health guidance.

---

### 2. Project Solution
AeroSense delivers an integrated, end-to-end environmental intelligence architecture:
1. **Real-Time Telemetry**: Dynamically collects air pollution and weather metrics via OpenWeather APIs across monitored Indian metropolitan centers (Nashik, Mumbai, Pune, Delhi, Bengaluru) and global query locations.
2. **Resilient Ingestion & Persistence**: Stores time-series observations in PostgreSQL via SQLAlchemy 2.0 with composite index optimization.
3. **Statistical Analytics & Baseline Computation**: Calculates rolling sample baselines (mean, variance, standard deviation, percentiles).
4. **Z-Score Anomaly Engine**: Identifies statistically significant deviations ($|z| \ge 2.0$) and categorizes anomaly severity (`low`, `medium`, `high`, `critical`).
5. **Explainable OLS Forecasting**: Extrapolates short-term metric trends using Ordinary Least Squares linear regression.
6. **Predictive Intelligence Synthesis**: Combines recent anomaly patterns, current observations, and forecast slopes into a unified condition assessment (`improving`, `worsening`, `stable`), primary risk identification, narrative outlook, and health recommendations—with zero external API calls during synthesis.
7. **Interactive Dashboard**: Modern glassmorphic React interface featuring live telemetry, interactive SVG charts, anomaly feeds, and predictive intelligence cards.

---

### 3. Key Features

- **🌐 Live Telemetry & Geocoding**: Direct OpenWeather telemetry ingestion for monitored cities and on-demand worldwide geocoding.
- **⏱️ Automated Ingestion Scheduler**: Concurrency-protected background collection with interval validation and health reporting.
- **📊 Real-Time Analytics & Trends**: High-performance statistical aggregation and time-series extraction for chart rendering.
- **🚨 Intelligent Alerts & AQI Classification**: Dual-threshold air quality warnings and EPA/CPCB AQI category insights.
- **🔍 Outlier Detection & Anomaly Persistence**: Automated $Z$-score statistical outlier detection and relational anomaly event logging.
- **📈 OLS Trend Forecasting**: Deterministic time-series forecasting with slope, delta, and horizon projections.
- **🧠 Predictive Intelligence**: Multi-service synthesis engine delivering holistic condition, risk, outlook, and recommendations.
- **💻 Responsive Web Dashboard**: Dark-mode glassmorphic interface with loading skeletons, error states, and live search.

---

### 4. System Architecture

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        React Frontend (Vite)                           │
│  - DashboardHeader    - LocationSelector     - MetricCards (PM/AQI/Wx) │
│  - AlertsList         - PredictiveIntelCard  - TrendCharts (SVG)       │
│  - AnomaliesList      - HistoricalStats      - Live Search Bar         │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / JSON API
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend Engine                          │
│                                                                        │
│  ┌──────────────────────┐  ┌────────────────────┐  ┌────────────────┐ │
│  │ Environmental Routes │  │ Dashboard Routes   │  │ Trend & Stats  │ │
│  │ /api/v1/data         │  │ /api/v1/dashboard  │  │ /api/v1/trends │ │
│  └──────────┬───────────┘  └──────────┬─────────┘  └───────┬────────┘ │
│             │                         │                    │          │
│  ┌──────────▼───────────┐  ┌──────────▼─────────┐  ┌───────▼────────┐ │
│  │ Anomaly Engine       │  │ OLS Forecast Engine│  │ Predictive Svc │ │
│  │ /api/v1/anomalies    │  │ /api/v1/forecast   │  │ /predictive-ins│ │
│  └──────────┬───────────┘  └──────────┬─────────┘  └───────┬────────┘ │
│             │                         │                    │          │
│  ┌──────────▼─────────────────────────▼────────────────────▼────────┐ │
│  │ Background Scheduler & Collection Job (APScheduler / Custom)      │ │
│  └────────────────────────────────────┬─────────────────────────────┘ │
└───────────────────────────────────────┼────────────────────────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    ▼                                       ▼
     ┌────────────────────────────┐          ┌────────────────────────────┐
     │   PostgreSQL 14+ Database  │          │   OpenWeather APIs         │
     │  - environmental_readings  │          │  - Air Pollution API       │
     │  - environmental_anomalies │          │  - Current Weather API     │
     │  - Alembic Version Control │          │  - Geocoding API           │
     └────────────────────────────┘          └────────────────────────────┘
```

---

### 5. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend Framework** | Python 3.11+, FastAPI, Uvicorn, Starlette |
| **Data & ORM Layer** | PostgreSQL 14+, SQLAlchemy 2.0, Psycopg 3, Alembic |
| **Data Validation** | Pydantic v2, Python-dotenv |
| **Background Tasks** | Asyncio, Threading Locks, APScheduler |
| **Frontend Framework** | React 18, Vite 5, Vanilla CSS Design System |
| **Iconography & UI** | Lucide React |
| **Testing & QA** | Pytest, AnyIO, TestClient (FastAPI) |

---

### 6. API Endpoint Overview

| Endpoint | Method | Tag | Description |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | General | Root service operational check |
| `/health` | `GET` | Health | Core backend and scheduler health check |
| `/api/v1/locations` | `GET` | Locations | Retrieve pre-configured monitored cities |
| `/api/v1/data/{location}` | `GET` | Live Data | Real-time OpenWeather air quality and weather |
| `/api/v1/dashboard/{location}` | `GET` | Dashboard | Consolidated historical dashboard payload |
| `/api/v1/dashboard/live?q={city}` | `GET` | Dashboard | On-demand live dashboard for any global city |
| `/api/v1/history/{location}` | `GET` | History | Paginated historical time-series readings |
| `/api/v1/analytics/{location}` | `GET` | Analytics | Statistical baselines (mean, min, max, std, p25-p75) |
| `/api/v1/trends/{location}` | `GET` | Trends | Sequential time-series points for charting |
| `/api/v1/alerts/{location}` | `GET` | Alerts | Active particulate matter threshold alerts |
| `/api/v1/aqi-insights/{location}` | `GET` | Insights | AQI classification, description, and health advice |
| `/api/v1/anomalies/{location}/detect` | `POST` | Anomalies | Run Z-score detection on recent observations |
| `/api/v1/anomalies/{location}/stored` | `GET` | Anomalies | Retrieve persisted statistical anomaly events |
| `/api/v1/anomalies/{location}/insights` | `GET` | Anomalies | Anomaly frequency trends and dominant metrics |
| `/api/v1/forecast/{location}` | `GET` | Forecast | OLS linear trend time-series projections |
| `/api/v1/predictive-insights/{location}` | `GET` | Predictive | Holistic condition, risk, outlook, & recommendations |
| `/api/v1/database/health` | `GET` | Database | PostgreSQL connection status check (`SELECT 1`) |
| `/api/v1/scheduler/health` | `GET` | Scheduler | Background automated collection execution status |

---

### 7. Database Architecture

#### Schema Definition (`environmental_readings`)
- **Primary Key**: `id` (Integer, Autoincrement)
- **Location Fields**: `location_name` (VARCHAR), `country` (VARCHAR), `latitude`, `longitude`
- **Timestamp**: `timestamp` (TIMESTAMPTZ, UTC)
- **Air Quality Columns**: `pm25`, `pm10`, `no2`, `o3`, `co`, `so2`, `aqi`
- **Weather Columns**: `temperature`, `humidity`, `wind_speed`, `pressure`
- **Indexes**: Composite B-tree index on `(location_name, timestamp DESC)`

#### Schema Definition (`environmental_anomalies`)
- **Primary Key**: `id` (Integer, Autoincrement)
- **Foreign Key**: `reading_id` $\rightarrow$ `environmental_readings.id` (CASCADE DELETE)
- **Event Metadata**: `location_name`, `timestamp` (TIMESTAMPTZ), `metric`, `unit`
- **Statistical Values**: `observed_value`, `baseline_mean`, `deviation`, `z_score`
- **Classification**: `severity` (`low`, `medium`, `high`, `critical`), `message`
- **Indexes**: Composite B-tree index on `(location_name, timestamp DESC)`

---

### 8. Anomaly Detection & Forecasting Approach

#### Statistical Anomaly Detection ($Z$-Score Outlier Model)
1. **Baseline Extraction**: Queries the last $N$ historical readings (default: 50) for a given location.
2. **Mean & Standard Deviation**:
   $$\mu = \frac{1}{N} \sum_{i=1}^{N} x_i, \quad \sigma = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (x_i - \mu)^2}$$
3. **Z-Score Transformation**:
   $$z = \frac{x_{\text{observed}} - \mu}{\sigma}$$
4. **Severity Tier Classification**:
   - **Low**: $|z| < 2.0$ (Normal variance)
   - **Medium**: $2.0 \le |z| < 3.0$ (Moderate deviation)
   - **High**: $3.0 \le |z| < 4.0$ (Significant anomaly)
   - **Critical**: $|z| \ge 4.0$ (Extreme outlier / emergency spike)

#### Ordinary Least Squares (OLS) Time-Series Forecasting
1. **Time Mapping**: Maps historical timestamps $t_i$ to relative seconds $X_i = t_i - t_0$.
2. **Closed-Form Linear Trend Solution**:
   $$\text{Slope } (\beta) = \frac{\sum (X_i - \bar{X})(Y_i - \bar{Y})}{\sum (X_i - \bar{X})^2}, \quad \text{Intercept } (\alpha) = \bar{Y} - \beta \bar{X}$$
3. **Horizon Extrapolation**:
   $$\hat{Y}_{N+k} = \alpha + \beta X_{N+k}, \quad \text{where } X_{N+k} = X_N + k \cdot \Delta t$$
4. **Zero-Clamp Guard**: Enforces non-negativity for pollutant concentrations ($\max(0.0, \hat{Y})$).

---

### 9. Predictive Environmental Intelligence

The `PredictiveInsightsService` synthesizes three distinct layers:
1. **Latest Reading Snapshot**: Real-time observed values and AQI.
2. **Anomaly Intelligence**: Recent anomaly count, dominant anomalous metric, and event frequency trend (`increasing`, `decreasing`, `stable`).
3. **Short-Term Forecasts**: Trajectory slopes and delta for $\text{PM}_{2.5}$ and Temperature.

**Outputs**:
- **Overall Condition**: `improving` (pollutants decreasing), `worsening` (pollutants rising), or `stable`.
- **Primary Risk Assessment**: Identifies the single most urgent atmospheric threat.
- **Risk Severity**: `low`, `moderate`, `high`, or `critical`.
- **Human Outlook**: Contextual narrative describing future atmospheric progression.
- **Actionable Recommendation**: Targeted guidance for general public and sensitive populations.

---

### 10. Local Setup Instructions

#### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- PostgreSQL 14+ (optional for live-only mode; required for history & forecasting)

#### Backend Setup
```bash
cd backend

# 1. Create and activate virtual environment
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env with your OPENWEATHER_API_KEY and DATABASE_URL

# 4. Run database migrations
alembic upgrade head

# 5. Start the FastAPI development server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### Frontend Setup
```bash
cd frontend

# 1. Install dependencies
npm install

# 2. Configure environment (optional, defaults to http://127.0.0.1:8000)
cp .env.example .env

# 3. Start Vite development server
npm run dev
```

---

### 11. Production & Deployment Configuration

- **Environment Variables**: Managed strictly through server environments (`ENVIRONMENT=production`, `AEROSENSE_ALLOWED_ORIGINS=https://your-domain.com`).
- **Production Server**: Run with Uvicorn / Gunicorn multi-worker setup:
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
  ```
- **Frontend Production Bundle**:
  ```bash
  npm run build
  ```
  Deploy `frontend/dist/` to Nginx, Caddy, Vercel, or AWS S3/CloudFront.
- **Health Monitoring**: Monitor `/health`, `/api/v1/database/health`, and `/api/v1/scheduler/health`.

---

### 12. Testing & Verification Results

- **Backend Unit Tests**: **281 / 281 passed** (100% pass rate).
- **PostgreSQL Integration Tests**: **44 / 44 passed** (100% pass rate).
- **Total Test Suite**: **325 / 325 tests passed**.
- **Frontend Build**: Zero bundling or lint errors; production bundle verified at 184 kB JS / 23 kB CSS.
- **Security & Hygiene**: Zero credential exposure, masked database logs, duplicate reading protection, and production-safe exception handling.

---

---

## 🌐 Phase 2C — Environmental Data API

### Service Architecture & Integration
The environmental data layer connects modular OpenWeather services via a unified `DataCollector`:

```text
FastAPI Router (/api/v1/data/{location})
          │
          ▼
    DataCollector
    ├──► AirQualityService  ──► OpenWeather Air Pollution API
    └──► WeatherService     ──► OpenWeather Current Weather API
```

- **Live Data**: Every request dynamically fetches real-time metrics directly from OpenWeather.
- **No Historical DB**: Database storage (PostgreSQL/SQLAlchemy) is intentionally excluded at this phase.

### Available Endpoints

#### 1. `GET /api/v1/locations`
Returns all pre-configured monitored locations without calling external APIs.

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/locations
```

**Example Response:**
```json
[
  {
    "name": "Nashik",
    "country": "India",
    "latitude": 20.0059,
    "longitude": 73.7898
  },
  {
    "name": "Mumbai",
    "country": "India",
    "latitude": 19.076,
    "longitude": 72.8777
  },
  {
    "name": "Pune",
    "country": "India",
    "latitude": 18.5204,
    "longitude": 73.8567
  },
  {
    "name": "Delhi",
    "country": "India",
    "latitude": 28.6139,
    "longitude": 77.209
  },
  {
    "name": "Bengaluru",
    "country": "India",
    "latitude": 12.9716,
    "longitude": 77.5946
  }
]
```

#### 2. `GET /api/v1/data/{location}`
Retrieves current environmental metrics for a specified location name (case-insensitive, e.g., `/api/v1/data/nashik`).

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/data/nashik
```

**Example Response:**
```json
{
  "location": {
    "name": "Nashik",
    "country": "India",
    "latitude": 20.0059,
    "longitude": 73.7898
  },
  "air_quality": {
    "timestamp": "2026-08-12T18:25:59Z",
    "latitude": 20.0059,
    "longitude": 73.7898,
    "pm25": 10.29,
    "pm10": 18.47,
    "no2": 9.93,
    "o3": 17.87,
    "co": 204.04,
    "so2": 7.75,
    "aqi": 2
  },
  "weather": {
    "timestamp": "2026-08-12T18:26:00Z",
    "latitude": 20.0059,
    "longitude": 73.7898,
    "temperature": 23.24,
    "humidity": 89.0,
    "wind_speed": 5.18,
    "pressure": 1009.0
  }
}
```

### Error Handling

| Status Code | Cause | Detail Message |
| :--- | :--- | :--- |
| `404 Not Found` | Unknown or unmonitored location requested | `Monitored location '{location}' not found.` |
| `500 Internal Error` | Missing or invalid OpenWeather API key configuration | `External service API key configuration error.` |
| `502 Bad Gateway` | Invalid JSON or response schema from OpenWeather | `Invalid response payload received from external environmental service.` |
| `503 Service Unavailable` | Network connection failure or OpenWeather HTTP 5xx | `External environmental service is currently unavailable.` |
| `504 Gateway Timeout` | HTTP request to OpenWeather timed out | `Timeout requesting external environmental data.` |

---

## 🗄️ Phase 3B — PostgreSQL Historical Data Schema

### Table Structure (`environmental_readings`)

The `environmental_readings` table stores historical air quality and weather observations.

| Column | Type | Constraints / Properties |
| :--- | :--- | :--- |
| `id` | `INTEGER` | Primary Key, Autoincrement |
| `location_name` | `VARCHAR(100)` | NOT NULL |
| `country` | `VARCHAR(100)` | NOT NULL |
| `latitude` | `DOUBLE PRECISION` | NOT NULL, Check: `[-90, 90]` |
| `longitude` | `DOUBLE PRECISION` | NOT NULL, Check: `[-180, 180]` |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, UTC Timezone-Aware |
| `pm25` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `pm10` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `no2` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `o3` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `co` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `so2` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `aqi` | `INTEGER` | Nullable, OpenWeather index `[1, 5]` |
| `temperature` | `DOUBLE PRECISION` | Nullable |
| `humidity` | `DOUBLE PRECISION` | Nullable, Check: `[0, 100]` |
| `wind_speed` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |
| `pressure` | `DOUBLE PRECISION` | Nullable, Check: `>= 0` |

### Indexes

- **Composite Index**: `ix_environmental_readings_location_name_timestamp` on `(location_name, timestamp)` for high-performance time-series queries.

### Alembic Migrations

Migrations are managed with Alembic and configured to read `DATABASE_URL` directly from `backend/.env` without exposing passwords in source control.

To apply database migrations:
```bash
cd backend
alembic upgrade head
```

Current Revision: `50f4ca136ea6_create_environmental_readings_table`

---

## 💾 Phase 3C — Environmental Data Persistence

### Overview

Phase 3C connects live OpenWeather environmental data fetching directly to PostgreSQL storage.

```text
OpenWeather API ──► DataCollector ──► EnvironmentalStorageService ──► EnvironmentalReadingRepository ──► PostgreSQL
```

### Distinction Between Endpoints

| Endpoint | Method | Source | Behavior | Side Effects |
| :--- | :--- | :--- | :--- | :--- |
| `/api/v1/data/{location}` | `GET` | OpenWeather API | Fetches live current data | **Read-Only** (0 DB writes) |
| `/api/v1/data/{location}/collect` | `POST` | OpenWeather API | Fetches & persists reading | **Writes 1 Row** into PostgreSQL |
| `/api/v1/history/{location}` | `GET` | PostgreSQL DB | Queries historical readings | **Read-Only** (0 OpenWeather calls) |
| `/api/v1/history/{location}/latest` | `GET` | PostgreSQL DB | Queries latest stored reading | **Read-Only** (0 OpenWeather calls) |

---

## 📜 Phase 3D — Historical Data Retrieval

### Overview

Phase 3D enables querying previously stored environmental readings from PostgreSQL without invoking external APIs.

```text
FastAPI Router (/api/v1/history/...) ──► EnvironmentalReadingRepository ──► PostgreSQL (index: location_name + timestamp)
```

### Historical Endpoints

#### 1. `GET /api/v1/history/{location}`
Retrieves historical environmental observations stored in PostgreSQL.

* **Query Parameters**:
  * `limit` (`int`, optional, default: `20`, min: `1`, max: `100`): Maximum number of records to return.
  * `start` (`datetime`, optional, ISO 8601 string): Filter readings with `timestamp >= start`. Must include timezone info (e.g. `UTC`).
  * `end` (`datetime`, optional, ISO 8601 string): Filter readings with `timestamp <= end`. Must include timezone info (e.g. `UTC`).

* **Ordering Rules**:
  * **Limit-only queries** (`/api/v1/history/nashik?limit=20`): Returns recent records ordered **newest → oldest** (`timestamp DESC`).
  * **Time-range queries** (`/api/v1/history/nashik?start=...&end=...`): Returns range records ordered **oldest → newest** (`timestamp ASC`).

* **Validation Rules**:
  * Returns HTTP 404 for unmonitored locations.
  * Returns HTTP 400 if `start` or `end` lacks timezone information.
  * Returns HTTP 400 if `start > end`.

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/history/nashik?limit=10"
```

**Example Response:**
```json
{
  "location": "Nashik",
  "count": 2,
  "readings": [
    {
      "id": 4,
      "location_name": "Nashik",
      "country": "India",
      "latitude": 20.0059,
      "longitude": 73.7898,
      "timestamp": "2026-08-13T22:53:00+05:30",
      "pm25": 9.26,
      "pm10": 17.17,
      "no2": 8.95,
      "o3": 21.77,
      "co": 194.18,
      "so2": 8.12,
      "aqi": 1,
      "temperature": 22.3,
      "humidity": 91.0,
      "wind_speed": 6.96,
      "pressure": 1009.0
    }
  ]
}
```

#### 2. `GET /api/v1/history/{location}/latest`
Retrieves the single most recent stored observation for a location from PostgreSQL.

* Returns HTTP 404 if no historical records exist for the location.

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/history/nashik/latest
```

**Example Response:**
```json
{
  "location": "Nashik",
  "reading": {
    "id": 4,
    "location_name": "Nashik",
    "country": "India",
    "latitude": 20.0059,
    "longitude": 73.7898,
    "timestamp": "2026-08-13T22:53:00+05:30",
    "pm25": 9.26,
    "aqi": 1
  }
}
```

---

```text
AeroSense/
├── backend/            # FastAPI Python backend application
│   ├── alembic/        # Alembic database migration environment
│   │   ├── versions/   # Schema revision scripts
│   │   └── env.py      # Alembic migration configuration
│   ├── app/            # Application logic & routes
│   │   ├── __init__.py
│   │   ├── config.py   # Environment settings and secret loading
│   │   ├── database.py # Engine, SessionLocal, Base, get_db, connection check
│   │   ├── locations.py# Monitored locations registry
│   │   ├── main.py     # FastAPI application entry point
│   │   ├── models/     # SQLAlchemy 2.x ORM models
│   │   │   ├── __init__.py
│   │   │   └── environmental_reading.py # EnvironmentalReading model & table constraints
│   │   ├── repositories/ # Data Access & Persistence Layer
│   │   │   ├── __init__.py
│   │   │   └── environmental_reading.py # EnvironmentalReadingRepository (create, latest, recent, range)
│   │   ├── routes/     # API routes
│   │   │   ├── __init__.py
│   │   │   ├── environmental.py # GET live endpoints & POST /collect persistence endpoint
│   │   │   ├── database.py      # GET /api/v1/database/health
│   │   │   └── history.py       # Phase 3D: GET /history/{location} & GET /history/{location}/latest
│   │   ├── schemas/    # Pydantic Response & Serialization Schemas
│   │   │   ├── __init__.py
│   │   │   └── environmental_reading.py # Response models
│   │   └── services/   # Business logic & OpenWeather integration
│   │       ├── __init__.py
│   │       ├── air_quality.py   # AirQualityService & AirQualityData
│   │       ├── weather.py       # WeatherService & WeatherData
│   │       ├── data_collector.py# DataCollector & EnvironmentalRecord
│   │       ├── environmental_storage.py # EnvironmentalStorageService
│   │       └── exceptions.py    # Custom domain exceptions
│   ├── tests/          # Automated test suite
│   │   ├── test_air_quality_service.py
│   │   ├── test_weather_service.py
│   │   ├── test_environmental_api.py
│   │   ├── test_phase1_endpoints.py
│   │   ├── test_database_connection.py
│   │   ├── test_environmental_reading_model.py
│   │   ├── test_environmental_storage.py
│   │   ├── test_history_endpoints.py # Phase 3D unit tests
│   │   ├── test_history_integration.py# Phase 3D integration tests
│   │   └── test_persistence_integration.py
│   ├── alembic.ini     # Alembic configuration file
│   ├── requirements.txt# Python dependencies
│   └── venv/           # Python virtual environment (ignored in git)
├── frontend/           # Vite + React dashboard application
├── data/               # Local dataset & model artifact storage
├── .gitignore          # Git ignore configuration
└── README.md           # Project documentation
```

---

## 🛠️ Getting Started

### Prerequisites
- Python 3.10+
- OpenWeatherMap API Key in `backend/.env`:
  ```env
  OPENWEATHER_API_KEY=your_api_key_here
  ```

---

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Activate virtual environment & install dependencies:
   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Run automated tests:
   ```bash
   pytest tests
   ```

4. Start the FastAPI server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

5. Access API Endpoints:
   - **Root Endpoint:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
   - **Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
   - **Monitored Locations:** [http://127.0.0.1:8000/api/v1/locations](http://127.0.0.1:8000/api/v1/locations)
   - **Nashik Live Environmental Data (Read-Only):** [http://127.0.0.1:8000/api/v1/data/nashik](http://127.0.0.1:8000/api/v1/data/nashik)
   - **Nashik Manual Collect & Store:** [http://127.0.0.1:8000/api/v1/data/nashik/collect](http://127.0.0.1:8000/api/v1/data/nashik/collect) (POST)
   - **Database Health:** [http://127.0.0.1:8000/api/v1/database/health](http://127.0.0.1:8000/api/v1/database/health)
   - **Scheduler Health:** [http://127.0.0.1:8000/api/v1/scheduler/health](http://127.0.0.1:8000/api/v1/scheduler/health)
   - **Interactive Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## ⏱️ Phase 3E-2 — Automated Environmental Data Collection

### Overview

Phase 3E-2 connects the background scheduler (`SchedulerManager`) directly to the environmental data collection pipeline (`collect_environmental_data`).

> ⚠️ **WARNING**: Enabling the scheduler (`AEROSENSE_SCHEDULER_ENABLED=true`) will cause real automated OpenWeather API requests and real PostgreSQL database inserts every `AEROSENSE_COLLECTION_INTERVAL_MINUTES` minutes for all monitored locations.

### Architecture Flow

```text
Scheduler (SchedulerManager)
    ↓
Scheduled Collection Job (collect_environmental_data)
    ↓
Monitored Locations (MONITORED_LOCATIONS: Nashik, Mumbai, Pune, Delhi, Bengaluru)
    ↓
DataCollector (AirQualityService + WeatherService)
    ↓
EnvironmentalStorageService
    ↓
EnvironmentalReadingRepository
    ↓
PostgreSQL (environmental_readings)
```

### Key Behaviors & Guarantees

- **No Code Duplication**: Reuses existing `DataCollector`, `EnvironmentalStorageService`, `EnvironmentalReadingRepository`, and `MONITORED_LOCATIONS`. No HTTP or raw SQL calls are written inside the scheduler job module.
- **Database Session Safety**: Creates a fresh `SessionLocal` database session for each collection cycle, committing each successful location individually and cleanly closing the session in a `finally` block. Connections are never leaked.
- **Failure Isolation**: A network timeout, API key error, or database exception for ONE city does NOT stop collection for other cities. Each failed city is logged safely and skipped while processing continues for remaining cities.
- **Secret Safety**: API keys, PostgreSQL credentials, database connection strings, and HTTP authorization headers are never logged.
- **First Execution Delay**: When started, the scheduler waits for the configured interval before executing the first collection cycle, preventing accidental collection storms upon application startup.
- **Manual vs Automatic Collection**:
  - Manual collection via `POST /api/v1/data/{location}/collect` remains fully operational.
  - Automatic collection processes all cities in `MONITORED_LOCATIONS` on schedule.

### Configuration

In `backend/.env`:
```env
# Enable background automated collection
AEROSENSE_SCHEDULER_ENABLED=false
AEROSENSE_COLLECTION_INTERVAL_MINUTES=30
```

| Variable | Default | Description |
| :--- | :--- | :--- |
| `AEROSENSE_SCHEDULER_ENABLED` | `false` | When `false`, background collection does not run. When `true`, automated collection runs on schedule. |
| `AEROSENSE_COLLECTION_INTERVAL_MINUTES` | `30` | Collection interval in minutes (default 30 min). Must be an integer > 0. |

To temporarily enable the scheduler for testing:
```bash
# 1. Update backend/.env:
AEROSENSE_SCHEDULER_ENABLED=true
AEROSENSE_COLLECTION_INTERVAL_MINUTES=30

# 2. Restart backend server
```
*Note: Always restore `AEROSENSE_SCHEDULER_ENABLED=false` after testing.*

### Scheduler Health Status Endpoint

#### `GET /api/v1/scheduler/health`
Returns configuration and last collection cycle execution metrics (guarded by thread locks):

```json
{
  "enabled": false,
  "running": false,
  "interval_minutes": 30,
  "last_run_at": "2026-08-14T07:00:00.000000+00:00",
  "last_run_success_count": 5,
  "last_run_failure_count": 0
}
```
*Note: `last_run_at`, `last_run_success_count`, and `last_run_failure_count` are `null` before the first collection cycle completes.*

### Key Job Files & Test Suite

| File | Purpose |
| :--- | :--- |
| `app/scheduler/jobs.py` | `collect_environmental_data()` collection job & `CollectionCycleResult` |
| `app/scheduler/scheduler.py` | `SchedulerManager` background daemon thread manager & thread-safe status tracking |
| `app/routes/scheduler.py` | Extended `GET /api/v1/scheduler/health` endpoint |
| `tests/test_collection_job.py` | 14 unit tests covering collection job execution, failure isolation, secret safety, and status tracking |
| `tests/test_collection_integration.py` | 5 integration tests using real PostgreSQL to verify automated persistence and historical API access |
| `tests/test_scheduler.py` | 35 unit tests for scheduler configuration, lifecycle, and health endpoints |
| `tests/test_scheduler_integration.py` | 5 real background thread integration tests |

---

## 📊 Phase 3F-1 — Environmental Analytics Foundation

### Overview

Phase 3F-1 introduces the backend analytics layer (`AnalyticsService`) for calculating aggregate statistical summaries from historical environmental readings stored in PostgreSQL.

### Key Features & Design Guarantees

- **In-Database Aggregation**: Aggregates are computed entirely within PostgreSQL using SQL aggregate functions (`COUNT`, `AVG`, `MIN`, `MAX`) via SQLAlchemy `select()`, avoiding in-memory Python calculations over large historical datasets.
- **Zero External API Calls**: Analytics queries read purely from PostgreSQL — zero HTTP requests to OpenWeather.
- **Pydantic Response Schema**: Strict serialization using `LocationAnalyticsResponse`.
- **Location Validation**:
  - Unmonitored location ➔ `HTTP 404 Not Found`.
  - Monitored location with 0 stored records ➔ `HTTP 200 OK` with `has_data: false`, `reading_count: 0`, and a descriptive message.

### Endpoint: `GET /api/v1/analytics/{location}`

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/analytics/nashik
```

**Example Response (Location with Historical Data):**
```json
{
  "location": "Nashik",
  "has_data": true,
  "reading_count": 9,
  "avg_pm25": 11.62,
  "avg_pm10": 18.47,
  "avg_no2": 9.93,
  "avg_o3": 17.87,
  "avg_co": 204.04,
  "avg_so2": 7.75,
  "avg_temperature": 23.6,
  "avg_humidity": 87.5,
  "avg_wind_speed": 5.18,
  "avg_pressure": 1009.0,
  "min_pm25": 10.29,
  "max_pm25": 12.01,
  "message": null
}
```

**Example Response (Location with No Historical Data):**
```json
{
  "location": "Pune",
  "has_data": false,
  "reading_count": 0,
  "avg_pm25": null,
  "avg_pm10": null,
  "avg_no2": null,
  "avg_o3": null,
  "avg_co": null,
  "avg_so2": null,
  "avg_temperature": null,
  "avg_humidity": null,
  "avg_wind_speed": null,
  "avg_pressure": null,
  "min_pm25": null,
  "max_pm25": null,
  "message": "No historical environmental data available for location 'Pune'."
}
```

### Key Files & Tests

| File | Purpose |
| :--- | :--- |
| `app/schemas/analytics.py` | `LocationAnalyticsResponse` Pydantic model |
| `app/services/analytics.py` | `AnalyticsService` class with in-database SQL aggregation |
| `app/routes/analytics.py` | `GET /api/v1/analytics/{location}` endpoint |
| `tests/test_analytics.py` | Unit tests for service logic, response schemas, 404 behavior, zero API calls |
| `tests/test_analytics_integration.py` | Integration test verifying SQL queries against real PostgreSQL database |

---

## 📈 Phase 3F-2 — Time-Series Environmental Trends

### Overview

Phase 3F-2 adds time-series environmental trend APIs (`GET /api/v1/trends/{location}`) for querying historical observations in chronological order (oldest ➔ newest).

### Key Features & Design Guarantees

- **Column-Selective Aggregation**: Queries PostgreSQL for `timestamp` and only the single specified metric column (e.g. `pm25`), preventing unneeded row data transfers.
- **Chronological Order**: All returned data points are ordered `timestamp ASC` (oldest ➔ newest).
- **Supported Metrics & Units**:
  - `pm25`, `pm10`, `no2`, `o3`, `co`, `so2`: `µg/m³`
  - `aqi`: `index`
  - `temperature`: `°C`
  - `humidity`: `%`
  - `wind_speed`: `m/s`
  - `pressure`: `hPa`
- **Timezone & Limit Validations**:
  - `start` and `end` timestamps require explicit timezone offset (HTTP 400 if naive).
  - Limit is validated and clamped between 1 and 100 (HTTP 400 if out of bounds).
  - `start > end` raises HTTP 400.
  - Unsupported metric raises HTTP 400.
  - Unmonitored location raises HTTP 404.

### Endpoint: `GET /api/v1/trends/{location}`

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/trends/nashik?metric=pm25&limit=50"
```

**Example Response:**
```json
{
  "location": "Nashik",
  "metric": "pm25",
  "unit": "µg/m³",
  "count": 5,
  "data_points": [
    {
      "timestamp": "2026-08-14T06:17:34+00:00",
      "value": 11.23
    },
    {
      "timestamp": "2026-08-14T07:01:31+00:00",
      "value": 12.01
    }
  ]
}
```

**Example Request with Date Filtering:**
```bash
curl "http://127.0.0.1:8000/api/v1/trends/nashik?metric=temperature&start=2026-08-01T00:00:00%2B00:00&end=2026-08-15T00:00:00%2B00:00"
```

### Key Files & Tests

| File | Purpose |
| :--- | :--- |
| `app/schemas/trends.py` | `TrendDataPoint` and `TrendResponse` Pydantic models |
| `app/services/trends.py` | `TrendsService` with column-selective queries & metric unit definitions |
| `app/routes/trends.py` | `GET /api/v1/trends/{location}` endpoint with validation |
| `tests/test_trends.py` | 11 unit tests covering metrics, limit clamping, date filtering, 400/404 handling |
| `tests/test_trends_integration.py` | 2 integration tests running against real PostgreSQL database |

---

## 🛡️ Phase 3F-3 — AQI Insights & Risk Classification

### Overview

Phase 3F-3 adds `GET /api/v1/insights/{location}` for classifying OpenWeather AQI (1–5) into standardized risk categories with clear health descriptions and actionable recommendations.

### AQI Risk Mapping Specification

| AQI Value | Category | Risk Description | Actionable Health Recommendation |
| :--- | :--- | :--- | :--- |
| `1` | **Good** | Air quality is satisfactory, posing little to no health risk. | Ideal conditions for all outdoor activities. |
| `2` | **Fair** | Air quality is acceptable for the general public. | Unusually sensitive individuals should consider limiting prolonged outdoor exertion. |
| `3` | **Moderate** | Air quality is moderate; sensitive groups may experience health effects. | Sensitive groups (children, elderly, asthmatics) should reduce heavy outdoor exertion. |
| `4` | **Poor** | Air quality is poor; general population may begin to experience health effects. | Limit prolonged outdoor exposure and avoid strenuous outdoor activities. |
| `5` | **Very Poor** | Air quality is hazardous; emergency health warnings apply to all individuals. | Avoid all outdoor activities, keep windows closed, and remain indoors. |

### Endpoint: `GET /api/v1/insights/{location}`

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/insights/nashik
```

**Example Response (Location with Stored Reading):**
```json
{
  "location": "Nashik",
  "has_data": true,
  "reading_id": 9,
  "timestamp": "2026-08-14T07:01:31+00:00",
  "aqi": 2,
  "category": "Fair",
  "description": "Air quality is acceptable for the general public.",
  "recommendation": "Unusually sensitive individuals should consider limiting prolonged outdoor exertion.",
  "message": null
}
```

**Example Response (Location with No Stored Reading):**
```json
{
  "location": "Pune",
  "has_data": false,
  "reading_id": null,
  "timestamp": null,
  "aqi": null,
  "category": null,
  "description": null,
  "recommendation": null,
  "message": "No stored historical environmental reading with AQI found for location 'Pune'."
}
```

### Key Files & Tests

| File | Purpose |
| :--- | :--- |
| `app/schemas/aqi_insights.py` | `AQIInsightResponse` Pydantic model |
| `app/services/aqi_insights.py` | `AQIInsightsService` & `AQI_RISK_MAP` mapping table (1-5) |
| `app/routes/aqi_insights.py` | `GET /api/v1/insights/{location}` endpoint with 404 validation |
| `tests/test_aqi_insights.py` | 10 unit tests covering AQI levels 1–5, missing readings, 404 errors, zero API calls |
| `tests/test_aqi_insights_integration.py` | 2 integration tests running against real PostgreSQL database |

---

## 🚨 Phase 3F-4 — Environmental Alerts

### Overview

`AlertsService` evaluates the newest stored `EnvironmentalReading` for a requested location and returns any triggered alerts. It reads **exclusively from PostgreSQL** — the OpenWeather API is never called.

### Alert Thresholds

All thresholds are defined once in `ALERT_THRESHOLDS` inside `backend/app/services/alerts.py`:

| Metric | Warning Threshold | Critical Threshold | Unit | Basis |
| :----- | :---------------- | :----------------- | :--- | :---- |
| PM2.5  | > 25.0            | > 75.0             | µg/m³ | WHO 24-hr mean guideline |
| PM10   | > 50.0            | > 150.0            | µg/m³ | WHO 24-hr mean guideline |
| AQI    | ≥ 3               | ≥ 4                | index (1–5) | OpenWeather AQI scale |

- **Warning** — sensitive groups affected; elevated pollution noted.
- **Critical** — general public health risk; immediate concern.

### Endpoint

#### `GET /api/v1/alerts/{location}`

Detects environmental alerts for a monitored location from the latest PostgreSQL reading.

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/alerts/nashik
```

**Example Response — alerts triggered:**
```json
{
  "location": "Nashik",
  "has_data": true,
  "timestamp": "2026-08-14T08:00:00+00:00",
  "alert_count": 2,
  "alerts": [
    {
      "severity": "critical",
      "metric": "pm25",
      "current_value": 82.5,
      "threshold": 75.0,
      "message": "PM2.5 is critical: current value 82.5 µg/m³ exceeds the critical threshold of 75.0 µg/m³."
    },
    {
      "severity": "warning",
      "metric": "aqi",
      "current_value": 3.0,
      "threshold": 3.0,
      "message": "AQI is warning: current value 3.0 index exceeds the warning threshold of 3.0 index."
    }
  ]
}
```

**Example Response — all conditions normal:**
```json
{
  "location": "Nashik",
  "has_data": true,
  "timestamp": "2026-08-14T08:00:00+00:00",
  "alert_count": 0,
  "alerts": []
}
```

**Example Response — no historical data:**
```json
{
  "location": "Nashik",
  "has_data": false,
  "timestamp": null,
  "alert_count": 0,
  "alerts": [],
  "message": "No historical environmental reading found for location 'Nashik'."
}
```

**Error Response — unknown location (HTTP 404):**
```json
{"detail": "Monitored location 'xyz' not found."}
```

### Key Files & Tests

| File | Purpose |
| :--- | :--- |
| `app/schemas/alerts.py` | `EnvironmentalAlert` & `AlertsResponse` Pydantic models |
| `app/services/alerts.py` | `AlertsService` & `ALERT_THRESHOLDS` (single source of truth) |
| `app/routes/alerts.py` | `GET /api/v1/alerts/{location}` endpoint with 404 validation |
| `tests/test_alerts.py` | 22 unit tests covering all threshold levels, multiple alerts, no-data and 404 cases, zero API calls |
| `tests/test_alerts_integration.py` | 3 integration tests running against real PostgreSQL database |

---

## 📊 Phase 3F-5 — Environmental Dashboard Summary

### Overview

`DashboardSummaryService` is a **pure orchestrator** — it delegates to four already-existing
services and combines their results into a single consolidated response:

```text
GET /api/v1/dashboard/{location}
          │
          ▼
  DashboardSummaryService
  ├──► EnvironmentalReadingRepository  ──► Latest reading snapshot
  ├──► AQIInsightsService              ──► AQI risk category + recommendation
  ├──► AlertsService                   ──► Active alert list
  └──► AnalyticsService                ──► Historical aggregate statistics
```

One SQLAlchemy `Session` is shared across all four calls (one DB connection per request).
No SQL is duplicated. No OpenWeather API calls are ever made.

### Endpoint

#### `GET /api/v1/dashboard/{location}`

Returns a consolidated environmental dashboard summary from the latest PostgreSQL data.

**Example Request:**
```bash
curl http://127.0.0.1:8000/api/v1/dashboard/nashik
```

**Example Response — full data:**
```json
{
  "location": "Nashik",
  "has_data": true,
  "generated_at": "2026-08-14T14:35:00+00:00",
  "latest_reading": {
    "reading_id": 101,
    "timestamp": "2026-08-14T08:00:00+00:00",
    "pm25": 18.5,
    "pm10": 35.0,
    "aqi": 2,
    "temperature": 29.5,
    "humidity": 62.0,
    "wind_speed": 4.1
  },
  "aqi_insight": {
    "aqi": 2,
    "category": "Fair",
    "description": "Air quality is acceptable for the general public.",
    "recommendation": "Unusually sensitive individuals should consider limiting prolonged outdoor exertion."
  },
  "alert_count": 0,
  "alerts": [],
  "historical_stats": {
    "reading_count": 48,
    "avg_pm25": 14.3,
    "avg_pm10": 28.1,
    "avg_temperature": 29.0,
    "avg_humidity": 58.5,
    "min_pm25": 5.0,
    "max_pm25": 35.0
  }
}
```

**Example Response — no historical data:**
```json
{
  "location": "Nashik",
  "has_data": false,
  "generated_at": "2026-08-14T14:35:00+00:00",
  "latest_reading": null,
  "aqi_insight": null,
  "alert_count": 0,
  "alerts": [],
  "historical_stats": null,
  "message": "No historical environmental reading found for location 'Nashik'."
}
```

**Error Response — unknown location (HTTP 404):**
```json
{"detail": "Monitored location 'xyz' not found."}
```

### Key Files & Tests

| File | Purpose |
| :--- | :--- |
| `app/schemas/dashboard.py` | `LatestReadingSnapshot`, `AQIInsightSnapshot`, `AlertSnapshot`, `HistoricalStatsSnapshot`, `DashboardSummaryResponse` Pydantic models |
| `app/services/dashboard.py` | `DashboardSummaryService` — orchestrates four existing services, no SQL duplication |
| `app/routes/dashboard.py` | `GET /api/v1/dashboard/{location}` endpoint with 404 validation |
| `tests/test_dashboard.py` | 15 unit tests: service aggregation, snapshot correctness, alerts surfacing, no-data, 404, zero API calls |
| `tests/test_dashboard_integration.py` | 5 integration tests running against real PostgreSQL database |

---

## 🌐 Phase 3G-1 — Frontend Dashboard Integration

### Overview

The React frontend is now connected to the Phase 3F-5 backend dashboard API.
All environmental data flows through one endpoint; no duplicate calculations exist in React.

### Architecture

```text
App.jsx
  │
  ├── useDashboard (hook)  ──► api/dashboard.js  ──► GET /api/v1/dashboard/{location}
  │
  ├── DashboardHeader     — brand, location name, latest reading timestamp
  ├── LocationSelector    — pill-button switcher for 5 monitored cities
  ├── AlertsList          — warning/critical alerts (hidden when none)
  ├── AQIBadge            — colour-coded AQI risk category + recommendation
  ├── MetricCard ×6       — PM2.5, PM10, AQI, temperature, humidity, wind speed
  └── HistoricalStats     — aggregate averages and PM2.5 min/max
```

### States handled

| State | Trigger | UI |
|---|---|---|
| Loading | Fetching data | Spinning icon, aria-busy |
| Error | Network failure / non-200 | Error panel with Retry button |
| Empty | `has_data: false` | Informative message with hint |
| Data | `has_data: true` | Full dashboard |

### New Files

| File | Purpose |
| :--- | :--- |
| `frontend/src/api/dashboard.js` | `fetchDashboard(location)` — centralised fetch + error normalisation |
| `frontend/src/hooks/useDashboard.js` | `useDashboard(location)` — returns `{ data, loading, error }` |
| `frontend/src/components/DashboardHeader.jsx` | Brand bar + location name + timestamp |
| `frontend/src/components/LocationSelector.jsx` | Pill-button city switcher |
| `frontend/src/components/MetricCard.jsx` | Single metric display with status dot |
| `frontend/src/components/AQIBadge.jsx` | AQI category card (5 colour variants) |
| `frontend/src/components/AlertsList.jsx` | Active alerts with warning/critical styling |
| `frontend/src/components/HistoricalStats.jsx` | Aggregate statistics panel |

### Modified Files

| File | Change |
| :--- | :--- |
| `frontend/src/App.jsx` | Replaced scaffold with full dashboard UI |
| `frontend/src/index.css` | Replaced Phase 1 CSS with complete dashboard stylesheet |

### Build

```
vite build  →  ✔  built in 1.85s
  dist/assets/index.js    157.80 kB  (gzip: 50.30 kB)
  dist/assets/index.css    10.40 kB  (gzip:  2.58 kB)
```

---

## 📈 Phase 3G-2 — Dashboard Visualisations

### Overview

Time-series charts for PM2.5 and temperature are rendered with a hand-built SVG engine — no
new runtime dependencies added. Both charts fetch independently via `useTrend` so a slow chart
never blocks the dashboard data load.

### TrendChart Component (`frontend/src/components/TrendChart.jsx`)

| Feature | Detail |
|---|---|
| Rendering | Pure SVG, responsive via `viewBox` + `preserveAspectRatio` |
| Area fill | Linear gradient (colour → transparent) |
| Y-axis | Auto-scaled to data range with 10% padding; 5 labelled ticks |
| X-axis | Adaptive labels: `HH:MM` for ≤ 48 h spans, `DD Mon` otherwise |
| Threshold lines | Dashed warning (amber) and critical (red) horizontal rules |
| Hover tooltip | Crosshair + value box; flips left when near right edge |
| Data dots | Shown when ≤ 30 points to avoid clutter on dense series |
| States | Loading spinner, error message, empty-data notice — per chart |

### New Files

| File | Purpose |
| :--- | :--- |
| `frontend/src/api/trends.js` | `fetchTrend(location, metric, limit)` |
| `frontend/src/hooks/useTrend.js` | `useTrend(location, metric, limit)` — returns `{data, loading, error}` |
| `frontend/src/components/TrendChart.jsx` | SVG line chart with gradient, thresholds, hover tooltip |

### Modified Files

| File | Change |
| :--- | :--- |
| `frontend/src/App.jsx` | Added `ChartsSection` with PM2.5 + temperature charts |
| `frontend/src/index.css` | Added chart grid, wrapper, state panel, and legend styles |

### Build

```
vite build  →  ✔  built in 1.80s
  dist/assets/index.js    166.48 kB  (gzip: 52.83 kB)
  dist/assets/index.css    11.59 kB  (gzip:  2.76 kB)
```

---

## 🌍 Phase 3G-3 — Dynamic Any-City Support

### Overview

While Phase 2 implemented continuous monitoring for 5 specific cities (saving data to PostgreSQL every 30 minutes), Phase 3G-3 adds **live, on-demand** support for any city worldwide. It uses OpenWeather's Geocoding API to resolve a city name, fetches live environmental data, and passes it through the exact same alert threshold and AQI logic used by the historical dashboard.

### Architecture Highlights

- **Shared Response Schema**: Both the DB-backed dashboard (`GET /api/v1/dashboard/{location}`) and the live dashboard (`GET /api/v1/dashboard/live?q={city}`) return `DashboardSummaryResponse`.
- **Decoupled Evaluation**: The alert detection logic was extracted into a pure function `evaluate_alerts(pm25, pm10, aqi)`. Both `AlertsService` (reading from DB) and the live router (reading from API) inject data into this exact same evaluator.
- **Frontend Graceful Fallback**: The React `ChartsSection` and `HistoricalStats` components recognize when `isLive` is true and display polite empty states, avoiding unnecessary 404s.

### New Files

| File | Purpose |
| :--- | :--- |
| `app/services/geocoding.py` | Fetches lat/lon for a given city string using OpenWeather. |
| `app/routes/live_dashboard.py` | FastAPI route aggregating geocoding, weather, and AQI. |
| `tests/test_geocoding.py` | Unit tests for HTTP timeout, 502, 401 handling on the geocoding service. |
| `tests/test_live_dashboard.py` | API tests for the `/live` route with fully mocked OpenWeather APIs. |

### Modified Files

| File | Change |
| :--- | :--- |
| `app/services/alerts.py` | Extracted `evaluate_alerts` for use outside of DB scope. |
| `app/main.py` | Registered `live_dashboard_router`. Fixed router resolution precedence. |
| `frontend/src/api/dashboard.js` | Updated `fetchDashboard` with an `isLive` proxy parameter. |
| `frontend/src/hooks/useDashboard.js` | Handled `isLive` parameter flow. |
| `frontend/src/components/LocationSelector.jsx` | Appended the CSS/HTML search bar interface. |
| `frontend/src/App.jsx` | Added live-state routing + disabled chart fetching when in live mode. |

---

## 🔍 Phase 4A — Environmental Anomaly Detection Foundation

### Overview

Phase 4A introduces statistical anomaly detection for environmental observations stored in PostgreSQL. It provides a transparent, explainable foundation for identifying air quality pollution spikes, sudden temperature shifts, or humidity irregularities across historical time-series data.

```text
GET /api/v1/anomalies/{location}?metric=pm25&limit=50&threshold=2.0
                        │
                        ▼
         FastAPI Router (anomalies.py)
                        │
                        ▼
       AnomalyDetectionService (anomalies.py)
                        │
                        ▼
    EnvironmentalReadingRepository (environmental_reading.py)
                        │
                        ▼
              PostgreSQL Database
          (environmental_readings table)
```

### Statistical Methodology

Anomaly detection is computed against the sample baseline of recent historical observations:

1. **Baseline Sample Mean ($\mu$)**:
   $$\mu = \frac{1}{N} \sum_{i=1}^{N} x_i$$
2. **Sample Standard Deviation ($\sigma$)** (with Bessel's correction $N-1$):
   $$\sigma = \sqrt{\frac{1}{N - 1} \sum_{i=1}^{N} (x_i - \mu)^2}$$
3. **Z-Score Deviation ($z$)**:
   $$z = \frac{x_i - \mu}{\sigma}$$
4. **Anomaly Classification**:
   An observation is flagged as an anomaly if $|z| \ge \text{threshold}$ (default threshold: $2.0$).
5. **Zero Variance & Insufficient Data Protection**:
   - If all historical values are identical ($\sigma = 0.0$), $z = 0.0$ and no false anomalies are flagged.
   - Requires at least 3 historical observations ($N \ge 3$) for statistical validity; returns `has_data: false` gracefully otherwise.
   - Queries strictly from PostgreSQL; makes **0 OpenWeather API calls**.

### Anomaly Metrics & Severity Tiers

#### Evaluated Metrics

| Metric Key | Display Label | Measurement Unit | Model Column |
| :--- | :--- | :--- | :--- |
| `pm25` | PM2.5 | µg/m³ | `pm25` |
| `pm10` | PM10 | µg/m³ | `pm10` |
| `aqi` | AQI | index (1-5) | `aqi` |
| `temperature` | Temperature | °C | `temperature` |
| `humidity` | Humidity | % | `humidity` |

#### Severity Classification (Single Source of Truth)

| Severity | Absolute Z-Score Cutoff | Interpretation |
| :--- | :--- | :--- |
| **`critical`** | $\|z\| \ge 3.0$ | Extreme outlier ($>3\sigma$ from mean), highly abnormal event |
| **`high`** | $2.5 \le \|z\| < 3.0$ | Major outlier ($2.5\sigma$ to $3.0\sigma$ from mean) |
| **`medium`** | $2.0 \le \|z\| < 2.5$ | Moderate outlier ($2.0\sigma$ to $2.5\sigma$ from mean) |
| **`low`** | $\|z\| < 2.0$ | Mild outlier (applicable when a lower custom threshold is specified) |

---

### Available Endpoint

#### `GET /api/v1/anomalies/{location}`

Retrieves statistical anomaly events and per-metric summary statistics for a monitored location.

**Query Parameters:**
- `metric` (optional): Filter to a specific metric (`pm25`, `pm10`, `aqi`, `temperature`, `humidity`). If omitted, all 5 metrics are evaluated.
- `limit` (optional, default: `50`): Number of recent historical readings to analyze (clamped between 1 and 100).
- `threshold` (optional, default: `2.0`): Custom Z-score cutoff threshold ($> 0$).

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/anomalies/nashik?metric=pm25&limit=50&threshold=2.0"
```

**Example Response (Anomalies Detected):**
```json
{
  "location": "Nashik",
  "has_data": true,
  "reading_count": 48,
  "anomaly_count": 2,
  "threshold_z": 2.0,
  "anomalies": [
    {
      "metric": "pm25",
      "unit": "µg/m³",
      "timestamp": "2026-08-15T18:00:00Z",
      "observed_value": 142.5,
      "baseline": 22.1,
      "deviation": 120.4,
      "z_score": 3.48,
      "severity": "critical",
      "message": "PM2.5 spike: observed 142.5 µg/m³ vs baseline mean 22.1 µg/m³ (z-score: +3.48, severity: critical)."
    },
    {
      "metric": "pm25",
      "unit": "µg/m³",
      "timestamp": "2026-08-15T17:30:00Z",
      "observed_value": 85.0,
      "baseline": 22.1,
      "deviation": 62.9,
      "z_score": 2.15,
      "severity": "medium",
      "message": "PM2.5 spike: observed 85.0 µg/m³ vs baseline mean 22.1 µg/m³ (z-score: +2.15, severity: medium)."
    }
  ],
  "metric_summaries": {
    "pm25": {
      "metric": "pm25",
      "unit": "µg/m³",
      "sample_size": 48,
      "mean": 22.1,
      "std_dev": 34.6,
      "anomalies_detected": 2
    }
  },
  "message": "Successfully analyzed 48 historical readings. Detected 2 anomaly event(s) across 1 evaluated metric(s)."
}
```

**Example Response (Insufficient Data):**
```json
{
  "location": "Bengaluru",
  "has_data": false,
  "reading_count": 1,
  "anomaly_count": 0,
  "threshold_z": 2.0,
  "anomalies": [],
  "metric_summaries": {},
  "message": "Insufficient historical data for anomaly detection: 1 reading(s) found (at least 3 required)."
}
```

**Error Handling:**
| Status Code | Cause | Detail Message |
| :--- | :--- | :--- |
| `404 Not Found` | Unknown location requested | `Monitored location '{location}' not found.` |
| `400 Bad Request` | Invalid metric name | `Unsupported metric '{metric}'. Supported metrics: aqi, humidity, pm10, pm25, temperature.` |
| `400 Bad Request` | Limit out of range ($< 1$ or $> 100$) | `Limit must be between 1 and 100.` |
| `400 Bad Request` | Threshold $\le 0$ or NaN | `Threshold must be a positive number greater than 0.` |

---

### Key Files & Test Suite

| File | Purpose |
| :--- | :--- |
| `app/schemas/anomalies.py` | `AnomalyRecord`, `MetricAnomalySummary`, `AnomalyResponse` Pydantic models |
| `app/services/anomalies.py` | `AnomalyDetectionService` — statistical Z-score engine with single source of truth thresholds |
| `app/routes/anomalies.py` | `GET /api/v1/anomalies/{location}` endpoint with validations and error handling |
| `tests/test_anomalies.py` | 24 unit tests: statistical calculations, zero variance, insufficient data, severity tiers, 400/404 handling, 0 OpenWeather calls |
| `tests/test_anomalies_integration.py` | 3 PostgreSQL integration tests: spike detection from real DB, endpoint verification, cleanups |

---

## 💾 Phase 4B — Anomaly Persistence & Dashboard Integration

### Overview

Phase 4B connects the statistical anomaly detection foundation directly to PostgreSQL database persistence and the React dashboard. Detected environmental anomalies are stored automatically during scheduled collection cycles and displayed in real-time on the frontend UI.

```text
Automated Collection / Manual Collection
                 │
                 ▼
    EnvironmentalStorageService
    ├── 1. Fetch live data (DataCollector)
    ├── 2. Save reading (EnvironmentalReadingRepository)
    └── 3. Detect & Persist Anomalies (AnomalyDetectionService + EnvironmentalAnomalyRepository)
                 │
                 ▼
         PostgreSQL Database
      (environmental_anomalies table)
                 ▲
                 │
GET /api/v1/anomalies/{location}/stored
                 │
                 ▼
         FastAPI Backend
                 ▲
                 │
      React Frontend Dashboard
        (AnomaliesList Component)
```

### Table Structure (`environmental_anomalies`)

| Column | Type | Constraints / Properties |
| :--- | :--- | :--- |
| `id` | `INTEGER` | Primary Key, Autoincrement |
| `location_name` | `VARCHAR(100)` | NOT NULL |
| `country` | `VARCHAR(100)` | NOT NULL |
| `metric` | `VARCHAR(50)` | NOT NULL (`pm25`, `pm10`, `aqi`, `temperature`, `humidity`) |
| `unit` | `VARCHAR(20)` | NOT NULL (`µg/m³`, `°C`, `%`, `index`) |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, UTC Timezone-Aware |
| `observed_value` | `DOUBLE PRECISION` | NOT NULL |
| `baseline` | `DOUBLE PRECISION` | NOT NULL (Sample Mean Baseline) |
| `deviation` | `DOUBLE PRECISION` | NOT NULL (Observed - Baseline) |
| `z_score` | `DOUBLE PRECISION` | NOT NULL (Z-Score Deviation) |
| `severity` | `VARCHAR(20)` | NOT NULL (`low`, `medium`, `high`, `critical`) |
| `message` | `TEXT` | NOT NULL |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, UTC Default |

### Constraints & Indexes
- **Unique Constraint**: `uq_environmental_anomalies_location_timestamp_metric` on `(location_name, timestamp, metric)` — ensures strict deduplication.
- **Index**: `ix_environmental_anomalies_location_timestamp` on `(location_name, timestamp)` for high-performance location queries.

### Alembic Migration
- Revision: `b421a938d617_create_environmental_anomalies_table`
- Down Revision: `50f4ca136ea6`

---

### Available Endpoint

#### `GET /api/v1/anomalies/{location}/stored`

Retrieves persisted historical anomaly records for a monitored location directly from PostgreSQL.

**Query Parameters:**
- `limit` (optional, default: `20`): Number of recent stored anomalies to return (clamped 1-100).
- `metric` (optional): Filter to a specific metric (`pm25`, `pm10`, `aqi`, `temperature`, `humidity`).
- `severity` (optional): Filter to a specific severity tier (`low`, `medium`, `high`, `critical`).

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/anomalies/nashik/stored?limit=10&severity=critical"
```

**Example Response:**
```json
{
  "location": "Nashik",
  "has_data": true,
  "count": 1,
  "anomalies": [
    {
      "id": 1,
      "location_name": "Nashik",
      "country": "India",
      "metric": "pm25",
      "unit": "µg/m³",
      "timestamp": "2026-08-15T18:00:00Z",
      "observed_value": 142.5,
      "baseline": 22.1,
      "deviation": 120.4,
      "z_score": 3.48,
      "severity": "critical",
      "message": "PM2.5 spike: observed 142.5 µg/m³ vs baseline mean 22.1 µg/m³ (z-score: +3.48, severity: critical).",
      "created_at": "2026-08-15T18:05:00Z"
    }
  ],
  "message": "Found 1 stored anomaly event(s) for location 'Nashik'."
}
```

---

### React Frontend Integration

The React dashboard incorporates a dedicated `AnomaliesList` component:
- **Severity Chips**: Colour-coded severity indicators (Critical in red with subtle glow, High in orange, Medium in amber, Low in blue).
- **Metric Badges**: Clean metric pills (`PM2.5`, `PM10`, `AQI`, `Temperature`, `Humidity`).
- **Stats Row**: Compares observed value against baseline mean alongside calculated Z-score (`+3.48σ`).
- **Graceful Live Mode**: Shows informative guidance during on-demand any-city live searches.

### Key Files & Test Suite

| File | Purpose |
| :--- | :--- |
| `app/models/environmental_anomaly.py` | `EnvironmentalAnomaly` ORM model with unique constraints and indexes |
| `app/repositories/environmental_anomaly.py` | `EnvironmentalAnomalyRepository` — handles deduplication and queries |
| `app/routes/anomalies.py` | `GET /api/v1/anomalies/{location}/stored` endpoint |
| `frontend/src/components/AnomaliesList.jsx` | Anomaly card grid and empty state component |
| `frontend/src/hooks/useAnomalies.js` | Custom hook managing stored anomaly fetch state |
| `tests/test_anomaly_persistence.py` | 15 unit tests covering models, repositories, deduplication, and routes |
| `tests/test_anomaly_persistence_integration.py` | 2 integration tests against live PostgreSQL verifying persistence & deduplication |

---

## 🧠 Phase 4C — Anomaly Intelligence & Insights

### Overview

Phase 4C translates persisted PostgreSQL environmental anomaly events into actionable intelligence, structured breakdowns, and human-readable narratives.

```text
GET /api/v1/anomalies/{location}/insights
                     │
                     ▼
         FastAPI Router (anomalies.py)
                     │
                     ▼
       AnomalyInsightsService (anomaly_insights.py)
       ├── 1. Metric Frequency Breakdown
       ├── 2. Severity Level Breakdown
       ├── 3. Primary Driver Identification
       ├── 4. Peak Severity & Latest Event Detection
       ├── 5. Temporal Trend Trajectory (Midpoint Window Analysis)
       └── 6. Narrative Intelligence Summary
                     │
                     ▼
          EnvironmentalAnomalyRepository
                     │
                     ▼
          PostgreSQL Database
       (environmental_anomalies table)
```

### Intelligence Derivation Logic

1. **Frequency Distributions**:
   - `frequency_by_metric`: Occurrence counts grouped by metric (`pm25`, `pm10`, `aqi`, `temperature`, `humidity`).
   - `frequency_by_severity`: Occurrence counts grouped by severity level (`critical`, `high`, `medium`, `low`).
2. **Dominant Anomaly Driver**:
   - `most_frequently_anomalous_metric`: Metric key with highest aggregate frequency count.
3. **Peak Severity Event (`most_severe_anomaly`)**:
   - Multi-tier ranking: Severity Level (`critical` > `high` > `medium` > `low`) $\rightarrow$ Absolute Z-Score magnitude $\rightarrow$ Most recent timestamp.
4. **Newest Anomaly Event (`most_recent_anomaly`)**:
   - Latest event by timestamp.
5. **Temporal Trend Trajectory (`trend`)**:
   - Midpoint time-span partition over the analyzed anomaly window $[t_{\min}, t_{\max}]$:
     - `recent_count > prior_count` $\rightarrow$ `"increasing"`
     - `recent_count < prior_count` $\rightarrow$ `"decreasing"`
     - Equal or single/zero events $\rightarrow$ `"stable"`
6. **Graceful Empty State**:
   - Returns structured `has_anomalies: false`, `total_anomalies: 0`, `trend: "stable"`, and a polite explanatory summary without crashing.

---

### Available Endpoint

#### `GET /api/v1/anomalies/{location}/insights`

Extracts environmental anomaly intelligence from PostgreSQL.

**Query Parameters:**
- `limit` (optional, default: `100`): Maximum number of recent stored anomaly events to analyze (clamped 1-100).

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/anomalies/nashik/insights?limit=50"
```

**Example Response (Anomalies Present):**
```json
{
  "location": "Nashik",
  "has_anomalies": true,
  "total_anomalies": 3,
  "frequency_by_metric": {
    "pm25": 2,
    "temperature": 1
  },
  "frequency_by_severity": {
    "critical": 1,
    "high": 1,
    "medium": 1
  },
  "most_frequently_anomalous_metric": "pm25",
  "most_severe_anomaly": {
    "id": 1,
    "location_name": "Nashik",
    "country": "India",
    "metric": "pm25",
    "unit": "µg/m³",
    "timestamp": "2026-08-15T18:00:00Z",
    "observed_value": 180.0,
    "baseline": 20.0,
    "deviation": 160.0,
    "z_score": 3.6,
    "severity": "critical",
    "message": "PM2.5 spike: observed 180.0 µg/m³ vs baseline mean 20.0 µg/m³ (z-score: +3.60, severity: critical).",
    "created_at": "2026-08-15T18:05:00Z"
  },
  "most_recent_anomaly": {
    "id": 3,
    "location_name": "Nashik",
    "country": "India",
    "metric": "temperature",
    "unit": "°C",
    "timestamp": "2026-08-15T20:00:00Z",
    "observed_value": 43.0,
    "baseline": 30.0,
    "deviation": 13.0,
    "z_score": 2.3,
    "severity": "medium",
    "message": "Temperature spike: observed 43.0 °C vs baseline mean 30.0 °C (z-score: +2.30, severity: medium).",
    "created_at": "2026-08-15T20:05:00Z"
  },
  "trend": "increasing",
  "summary": "Nashik has recorded 3 environmental anomaly event(s). The primary anomaly driver is PM2.5 (2 event(s)). Recent anomaly trend is increasing. Peak anomaly: CRITICAL PM25 (observed 180.0 µg/m³ vs baseline 20.0 µg/m³, z-score: +3.60)."
}
```

**Example Response (Empty State):**
```json
{
  "location": "Pune",
  "has_anomalies": false,
  "total_anomalies": 0,
  "frequency_by_metric": {},
  "frequency_by_severity": {},
  "most_frequently_anomalous_metric": null,
  "most_severe_anomaly": null,
  "most_recent_anomaly": null,
  "trend": "stable",
  "summary": "No environmental anomalies recorded for location 'Pune'. Atmospheric conditions remain within expected baseline variations."
}
```

---

### Key Files & Test Suite

| File | Purpose |
| :--- | :--- |
| `app/schemas/anomalies.py` | `AnomalyInsightsResponse` Pydantic response schema |
| `app/services/anomaly_insights.py` | `AnomalyInsightsService`, `calculate_anomaly_trend`, and severity ranking engine |
| `app/routes/anomalies.py` | `GET /api/v1/anomalies/{location}/insights` endpoint with parameter validation |
| `tests/test_anomaly_insights.py` | 12 unit tests: frequencies, most frequent metric, severity ranking, trend calculations, and 0 OpenWeather calls |
| `tests/test_anomaly_insights_integration.py` | 3 integration tests against live PostgreSQL: multi-anomaly extraction, endpoint validation, empty state |

---

## 📈 Phase 4D — Environmental Forecasting Foundation

### Overview

Phase 4D establishes the foundation for short-term environmental time-series forecasting. It utilizes historical observations stored in PostgreSQL to predict future atmospheric metric trajectories using an explainable Ordinary Least Squares (OLS) linear trend extrapolation model.

```text
GET /api/v1/forecast/{location}?metric=pm25&horizon=6
                     │
                     ▼
          FastAPI Router (forecast.py)
                     │
                     ▼
        ForecastingService (forecasting.py)
        ├── 1. Query Recent Historical Window (TRAINING_WINDOW = 50)
        ├── 2. Filter Valid Metric Readings (MIN_OBSERVATIONS >= 3)
        ├── 3. Pure-Python OLS Linear Trend Fitting (slope & intercept)
        ├── 4. Dynamic Interval Estimation (Median Gap)
        ├── 5. Future Timestamps & Values Extrapolation
        └── 6. Non-Negative Clamping (for physical metrics like PM2.5)
                     │
                     ▼
          EnvironmentalReadingRepository
                     │
                     ▼
           PostgreSQL Database
       (environmental_readings table)
```

### Key Capabilities & Design Decisions

1. **Explainable Baseline Model**:
   - Implements Ordinary Least Squares (OLS) linear regression ($y = \text{slope} \cdot x + \text{intercept}$) using pure Python standard library arithmetic (`sum`, `statistics`).
   - Zero heavy ML dependencies (no numpy/scipy/scikit-learn required for baseline), keeping deployment lightweight and fast.
2. **Modular Architecture for Future ML Upgrades**:
   - The service separates time-series fetching, model fitting (`fit_linear_trend`), and interval prediction, enabling seamless drop-in replacement with XGBoost, Prophet, or LSTM models in subsequent phases.
3. **Configurable Forecast Horizon**:
   - Default horizon: `6` future data points.
   - Configurable range: `1` to `24` points.
4. **Adaptive Time Step Intervals**:
   - Analyzes historical timestamp intervals and calculates the median sampling gap to space future forecast points dynamically. Falls back safely to `1800s` (30 mins) if needed.
5. **Physical Metric Bounds**:
   - Automatically clamps physical concentration metrics (such as PM2.5 and PM10) to $\ge 0.0$ to prevent negative predicted pollution levels.
6. **Graceful Empty State**:
   - Returns structured `has_data: false`, `forecast: []`, and an informative message if fewer than `MIN_OBSERVATIONS` (`3`) historical data points exist for the requested metric.
7. **Strict Isolation**:
   - Operates 100% on historical data from PostgreSQL. Executes 0 external OpenWeather API calls.

---

### Available Endpoint

#### `GET /api/v1/forecast/{location}`

Generates a short-term time-series forecast for an environmental metric at a monitored location.

**Query Parameters:**
- `metric` (optional, default: `pm25`): Environmental metric to forecast (`pm25`, `temperature`).
- `horizon` (optional, default: `6`): Number of future data points to project (clamped `1` to `24`).

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/forecast/nashik?metric=pm25&horizon=3"
```

**Example Response (Sufficient Data):**
```json
{
  "location": "Nashik",
  "metric": "pm25",
  "unit": "µg/m³",
  "has_data": true,
  "horizon": 3,
  "data_points_used": 15,
  "interval_seconds": 1800,
  "method": "linear_ols",
  "forecast": [
    {
      "timestamp": "2026-08-17T20:00:00Z",
      "predicted_value": 24.85,
      "metric": "pm25",
      "unit": "µg/m³"
    },
    {
      "timestamp": "2026-08-17T20:30:00Z",
      "predicted_value": 26.12,
      "metric": "pm25",
      "unit": "µg/m³"
    },
    {
      "timestamp": "2026-08-17T21:00:00Z",
      "predicted_value": 27.39,
      "metric": "pm25",
      "unit": "µg/m³"
    }
  ],
  "message": null
}
```

**Example Response (Empty State / Insufficient History):**
```json
{
  "location": "Nashik",
  "metric": "pm25",
  "unit": "µg/m³",
  "has_data": false,
  "horizon": 6,
  "data_points_used": 1,
  "interval_seconds": null,
  "method": "linear_ols",
  "forecast": [],
  "message": "Insufficient historical data for 'pm25' at 'Nashik'. Minimum 3 observations required; found 1."
}
```

### Error Handling

| Status Code | Cause | Detail Message |
| :--- | :--- | :--- |
| `404 Not Found` | Unknown or unmonitored location | `Monitored location '{location}' not found.` |
| `400 Bad Request` | Unsupported metric requested | `Unsupported metric '{metric}'. Supported metrics for forecasting: pm25, temperature.` |
| `400 Bad Request` | Horizon out of valid range (`1` to `24`) | `Horizon must be between 1 and 24.` |

---

### Key Files & Test Suite

| File | Purpose |
| :--- | :--- |
| `app/schemas/forecast.py` | `ForecastDataPoint` and `ForecastResponse` Pydantic response models |
| `app/services/forecasting.py` | `ForecastingService`, `fit_linear_trend`, and `estimate_interval_seconds` |
| `app/routes/forecast.py` | `GET /api/v1/forecast/{location}` endpoint with validation |
| `tests/test_forecasting.py` | 24 unit tests covering OLS fitting, interval estimation, clamping, and route validation |
| `tests/test_forecasting_integration.py` | 4 integration tests against live PostgreSQL verifying real-data forecasting and empty states |

---

## 🔮 Phase 4E — Predictive Environmental Intelligence

### Overview

Phase 4E is the crowning intelligence layer of Phase 4. It synthesizes multiple asynchronous environmental streams—persisted anomaly events, historical observations, statistical baselines, and short-term linear trend forecasts—into an actionable, human-readable environmental intelligence report.

```text
GET /api/v1/predictive-insights/{location}
                   │
                   ▼
     FastAPI Router (predictive_insights.py)
                   │
                   ▼
     PredictiveInsightsService (predictive_insights.py)
     ├── 1. Fetch Latest Observation Snapshot (EnvironmentalReadingRepository)
     ├── 2. Query Anomaly Frequency & Severity Patterns (AnomalyInsightsService)
     ├── 3. Extract Short-Term Metric Forecasts (ForecastingService)
     ├── 4. Synthesize Overall Condition ('improving' | 'worsening' | 'stable')
     ├── 5. Classify Primary Environmental Risk & Severity Tier
     ├── 6. Compose Natural Language Outlook Narrative
     └── 7. Formulate Actionable Public Health Recommendation
                   │
                   ▼
          PostgreSQL Database
  (environmental_readings & environmental_anomalies)
```

### Intelligence Synthesis Engine

1. **Overall Condition Determination**:
   - **`worsening`**: Projected increase in PM2.5 ($\Delta > +2.0\,\mu\text{g/m}^3$), accelerating anomaly frequencies (`trend: "increasing"`), or active high/critical atmospheric deviations.
   - **`improving`**: Projected decrease in PM2.5 ($\Delta < -2.0\,\mu\text{g/m}^3$), decelerating anomaly frequencies (`trend: "decreasing"`), and absence of critical hazards.
   - **`stable`**: Bounded metric fluctuations and baseline historical consistency.
2. **Primary Risk Identification & Severity Tiers**:
   - **`critical`**: Critical anomaly events, current/projected $\text{PM2.5} \ge 120\,\mu\text{g/m}^3$.
   - **`high`**: High anomaly deviations, current/projected $\text{PM2.5} \ge 60\,\mu\text{g/m}^3$, or extreme temperatures ($\ge 38^\circ\text{C}$ / $\le 2^\circ\text{C}$).
   - **`moderate`**: Moderate anomaly fluctuations, current/projected $\text{PM2.5} \ge 35\,\mu\text{g/m}^3$, or $\text{AQI} \ge 3$.
   - **`low`**: Atmospheric parameters within safe, optimal baseline limits.
3. **Natural Language Outlook & Recommendations**:
   - Formulates concise, informative narrative summaries of air quality directionality.
   - Provides tailored public health recommendations for sensitive groups and the general public.
4. **Strict Isolation & Zero Duplication**:
   - Reuses existing Phase 4A–4D services and database queries without duplicating statistical code or making external OpenWeather calls.

---

### Available Endpoint

#### `GET /api/v1/predictive-insights/{location}`

Generates a unified predictive environmental intelligence report for a monitored location.

**Example Request:**
```bash
curl "http://127.0.0.1:8000/api/v1/predictive-insights/nashik"
```

**Example Response (Data Present):**
```json
{
  "location": "Nashik",
  "has_data": true,
  "generated_at": "2026-08-17T12:00:00Z",
  "overall_condition": "worsening",
  "primary_risk": "Elevated PM2.5 Fine Particulate Pollution",
  "risk_severity": "high",
  "outlook": "Atmospheric outlook for Nashik is worsening. PM2.5 is projected to move from 45.0 µg/m³ to 62.5 µg/m³ (increasing trend). Historical anomaly frequency is increasing with 3 recent event(s).",
  "recommendation": "Health Advisory: Elevated atmospheric risk. Sensitive groups (children, elderly, respiratory conditions) should limit outdoor exertion and consider protective masks.",
  "latest_reading": {
    "reading_id": 42,
    "timestamp": "2026-08-17T11:30:00Z",
    "pm25": 45.0,
    "pm10": 72.0,
    "aqi": 2,
    "temperature": 28.5,
    "humidity": 55.0,
    "wind_speed": 3.2
  },
  "forecast_summary": {
    "pm25": {
      "metric": "pm25",
      "unit": "µg/m³",
      "current_value": 45.0,
      "predicted_end_value": 62.5,
      "delta": 17.5,
      "trend": "increasing"
    },
    "temperature": {
      "metric": "temperature",
      "unit": "°C",
      "current_value": 28.5,
      "predicted_end_value": 29.1,
      "delta": 0.6,
      "trend": "stable"
    }
  },
  "anomaly_summary": {
    "total_anomalies": 3,
    "dominant_metric": "pm25",
    "anomaly_trend": "increasing",
    "peak_severity": "high"
  },
  "message": null
}
```

**Example Response (Empty State):**
```json
{
  "location": "Pune",
  "has_data": false,
  "generated_at": "2026-08-17T12:00:00Z",
  "overall_condition": "stable",
  "primary_risk": null,
  "risk_severity": "low",
  "outlook": "No historical environmental data available for location 'Pune'.",
  "recommendation": "Collect initial environmental readings to activate predictive intelligence.",
  "latest_reading": null,
  "forecast_summary": {},
  "anomaly_summary": null,
  "message": "Insufficient historical data for 'Pune'."
}
```

### Error Handling

| Status Code | Cause | Detail Message |
| :--- | :--- | :--- |
| `404 Not Found` | Unknown or unmonitored location | `Monitored location '{location}' not found.` |

---

### Key Files & Test Suite

| File | Purpose |
| :--- | :--- |
| `app/schemas/predictive_insights.py` | `PredictiveForecastSummary`, `AnomalyIntelligenceSummary`, and `PredictiveInsightsResponse` schemas |
| `app/services/predictive_insights.py` | `PredictiveInsightsService` orchestrator, condition classifier, and risk assessment engine |
| `app/routes/predictive_insights.py` | `GET /api/v1/predictive-insights/{location}` endpoint with validation |
| `tests/test_predictive_insights.py` | 10 unit tests covering condition classification, risk assessment, outlooks, empty state, and 0 OpenWeather calls |
| `tests/test_predictive_insights_integration.py` | 3 integration tests against live PostgreSQL verifying multi-service synthesis and empty states |

---

---

## 🛠️ Production Configuration & Deployment Guide

### 1. Environment Variables Configuration

#### Backend (`backend/.env`):
```env
# Application Environment ('development', 'staging', or 'production')
ENVIRONMENT=production

# OpenWeather API Key (Required for live data collection)
OPENWEATHER_API_KEY=your_actual_openweather_api_key

# PostgreSQL Connection String (psycopg 3)
DATABASE_URL=postgresql+psycopg://postgres_user:strong_password@db-host:5432/aerosense

# Background Automated Collection Scheduler
AEROSENSE_SCHEDULER_ENABLED=true
AEROSENSE_COLLECTION_INTERVAL_MINUTES=30

# CORS Allowed Origins (comma-separated list of trusted client origins)
AEROSENSE_ALLOWED_ORIGINS=https://aerosense.yourdomain.com
```

#### Frontend (`frontend/.env`):
```env
# Backend API Base URL
VITE_API_BASE_URL=https://api.aerosense.yourdomain.com
```

---

### 2. Database Setup & Migrations

Run database migrations before launching the application:
```bash
cd backend
alembic upgrade head
```

---

### 3. Running the Backend in Production

Run with `uvicorn` or `gunicorn` with multiple workers:
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

---

### 4. Building the Frontend for Production

Build the static SPA bundle:
```bash
cd frontend
npm run build
```
Deploy the resulting `frontend/dist/` directory to Nginx, Caddy, Cloudflare Pages, Vercel, or AWS S3/CloudFront.

---

### 5. Health Checks & Monitoring Endpoints

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/health` | `GET` | Core system, API key, and scheduler status |
| `/api/v1/database/health` | `GET` | PostgreSQL database connection health |
| `/api/v1/scheduler/health` | `GET` | Background collection run statistics |
| `/docs` / `/redoc` | `GET` | Interactive OpenAPI documentation |

---

## ⏱️ Phase 5 — Continuous Monitoring & Data Quality

### Overview
Phase 5 operationalizes continuous environmental data collection and reinforces data quality across all monitored cities.

### Key Capabilities
1. **Automated Background Scheduler**:
   - Monitored cities (`Nashik`, `Mumbai`, `Pune`, `Delhi`, `Bengaluru`) are automatically ingested at the configured interval (`AEROSENSE_COLLECTION_INTERVAL_MINUTES=30`).
   - Configurable via `AEROSENSE_SCHEDULER_ENABLED=true` in `.env`.
   - Runs as a background daemon thread with zero external cron dependencies.

2. **Continuous Anomaly Detection Pipeline**:
   - Each successful telemetry collection persists a fresh `EnvironmentalReading` in PostgreSQL.
   - Automatically triggers the `AnomalyDetectionService` to compute $Z$-score deviations against the updated baseline and persist new anomaly events.

3. **Data Quality & Duplicate Protection**:
   - `EnvironmentalReadingRepository.create_from_record` enforces deduplication safeguards: if OpenWeather returns an already-stored timestamp for a city, the existing record is returned without inserting redundant rows.
   - Per-location error isolation: External API network issues or transient database exceptions for one city are logged safely without secrets and do not interrupt collection for remaining cities or stop the scheduler.

4. **Enhanced Scheduler Health Metrics**:
   - `GET /api/v1/scheduler/health` reports operational status, enabled/running flags, collection interval, `last_successful_run_at`, `last_failed_run_at`, `last_run_status` (`success`, `partial_failure`, `failed`), and `total_cycles_executed`.

---

## 🔮 Phase 6 — Advanced Environmental Intelligence

### Overview
Phase 6 introduces advanced statistical intelligence, forecast uncertainty bounds, and a unified composite Environmental Risk Score (0–100) while maintaining complete backward compatibility and zero external ML dependencies.

### Key Capabilities

1. **Weighted Linear Regression with Recency Decay**:
   - Implements exponential time-decay weighting ($w_i = 2^{-\frac{t_{\text{max}} - t_i}{\text{half-life}}}$) so recent atmospheric shifts dominate trend extrapolation over older historical baseline observations.
   - Preserves standard OLS interface (`fit_linear_trend`) for backward compatibility while defaulting to `weighted_linear_regression`.

2. **Forecast Uncertainty & 95% Prediction Bounds**:
   - Calculates standard error of future predictions:
     $$SE(y_{\text{future}}) = s_e \sqrt{1 + \frac{1}{\sum w_i} + \frac{(x_{\text{future}} - \bar{x}_w)^2}{SS_{xx,w}}}$$
   - Generates $95\%$ confidence intervals (`lower_bound`, `upper_bound`) for each forecasted step, clamped to non-negative physical values for pollutants.
   - Computes horizon-aware, sample-size-calibrated confidence scores (`0.0` to `1.0`).

3. **Composite Environmental Risk Score (0–100) & Health Risk Semantics**:
   - **Semantic Distinction**: *An anomaly indicates an unusual observation; it does not necessarily indicate a health risk.* Historical anomalies contribute to the risk score only when they represent actual health hazards (positive particulate spikes, extreme temperatures), while unusually low-pollution observations (clean-air anomalies) remain visible in anomaly tracking without inflating health risk.
   - **Recency Decay**: Historical anomalies decay exponentially ($t_{1/2} = 12\,\text{hours}$) so stale events from days ago do not dominate current health risk assessments.
   - **Weighting Factors**:
     - **Air Quality & Particulates Factor (0–40 pts)**: Blends EPA AQI tier with current $\text{PM}_{2.5}$ and $\text{PM}_{10}$ concentrations.
     - **Health-Relevant Anomaly Factor (0–35 pts)**: Recency-weighted contribution based on active pollutant spikes and extreme meteorological hazards.
     - **Forecast Trajectory Factor (0–25 pts)**: Captures projected pollution increases and extreme temperature risk.
   - Categorizes risk into actionable tiers: `Low` (0–25), `Moderate` (26–50), `High` (51–75), and `Critical` (76–100) with explainable driver summaries.

4. **Predictive Dashboard Integration**:
   - Glassmorphic Environmental Risk Score gauge in the Predictive Intelligence section.
   - Metric trajectory chips display forecast confidence percentages (`% conf`) and $95\%$ prediction intervals (`[lower–upper]`).

---

## 🎯 Phase 7 — Final Validation, Polish & Deployment Readiness

### Overview
Phase 7 consolidates end-to-end verification, timestamp precision in Indian Standard Time (IST), clear separation of Live vs Monitored data streams, and complete deployment readiness.

### Key Capabilities

1. **Precise IST Timestamp & Date Rendering**:
   - Standardized all dashboard timestamps across Header, Anomalies, Forecasts, and Trend Charts to Indian Standard Time (`Asia/Kolkata`) with explicit observation dates.
   - Added distinct visual mode badges: `LIVE TELEMETRY` (pulsing red) vs `MONITORED` (emerald database indicator).

2. **Full Pipeline Verification**:
   - End-to-end data flow verified: OpenWeather API $\rightarrow$ Background Scheduler $\rightarrow$ PostgreSQL Deduplication $\rightarrow$ Anomaly Engine $\rightarrow$ Weighted Forecasting $\rightarrow$ Composite Risk Score $\rightarrow$ Predictive Intelligence $\rightarrow$ React SPA Dashboard.

3. **Deployment Readiness**:
   - Production configuration templates (`backend/.env.example`, `frontend/.env.example`) validated.
   - Production bundle verified with `npm run build`.
   - Comprehensive test suite passing with 334 total tests (287 unit + 47 live integration).








