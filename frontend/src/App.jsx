import React, { useState } from 'react';
import {
  Wind, Droplets, Thermometer, Gauge,
  CloudFog, CheckCircle, WifiOff, Loader2,
  TrendingUp,
} from 'lucide-react';

import DashboardHeader          from './components/DashboardHeader';
import LocationSelector         from './components/LocationSelector';
import MetricCard               from './components/MetricCard';
import AQIBadge                 from './components/AQIBadge';
import AlertsList               from './components/AlertsList';
import HistoricalStats          from './components/HistoricalStats';
import TrendChart               from './components/TrendChart';
import AnomaliesList            from './components/AnomaliesList';
import PredictiveIntelligence   from './components/PredictiveIntelligence';
import { useDashboard }         from './hooks/useDashboard';
import { useTrend }             from './hooks/useTrend';
import { useAnomalies }         from './hooks/useAnomalies';
import { usePredictiveInsights } from './hooks/usePredictiveInsights';


// ---------------------------------------------------------------------------
// AQI value → status for MetricCard dot
// ---------------------------------------------------------------------------
function aqiStatus(aqi) {
  if (aqi == null) return null;
  if (aqi <= 2)   return 'good';
  if (aqi === 3)  return 'warning';
  return 'critical';
}

// ---------------------------------------------------------------------------
// Loading / Error / Empty states
// ---------------------------------------------------------------------------
function LoadingState() {
  return (
    <div className="state-panel state-panel--loading" id="loading-state" aria-live="polite" aria-busy="true">
      <Loader2 size={36} className="spin" />
      <p>Fetching latest data…</p>
    </div>
  );
}

function ErrorState({ message, onRetry }) {
  return (
    <div className="state-panel state-panel--error" id="error-state" role="alert">
      <WifiOff size={36} />
      <p>{message}</p>
      <button className="retry-btn" onClick={onRetry} id="retry-btn">Retry</button>
    </div>
  );
}

function EmptyState({ location }) {
  return (
    <div className="state-panel state-panel--empty" id="empty-state">
      <CloudFog size={36} />
      <p>No historical data yet for <strong>{location}</strong>.</p>
      <p className="state-panel__hint">The scheduler collects readings automatically. Check back shortly.</p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Charts section — fetches both trend series independently
// ---------------------------------------------------------------------------
function ChartsSection({ location, isLive }) {
  if (isLive) {
    return (
      <section className="section-wrapper" aria-label="Environmental trend charts" id="charts-section">
        <h2 className="section-title">
          <TrendingUp size={18} />
          Trend Charts
        </h2>
        <div className="state-panel state-panel--empty" style={{ minHeight: '160px', padding: '2rem' }}>
          <TrendingUp size={24} />
          <p style={{ marginTop: '0.5rem' }}>Trend data is only available for continuously monitored locations.</p>
        </div>
      </section>
    );
  }

  const pm25Trend  = useTrend(location, 'pm25', 50);
  const tempTrend  = useTrend(location, 'temperature', 50);

  return (
    <section className="section-wrapper" aria-label="Environmental trend charts" id="charts-section">
      <h2 className="section-title">
        <TrendingUp size={18} />
        Trend Charts
        <span className="section-title__sub">Last 50 readings · hover for detail</span>
      </h2>

      <div className="charts-grid">
        <TrendChart
          id="chart-pm25"
          title="PM2.5 Concentration"
          loading={pm25Trend.loading}
          error={pm25Trend.error}
          data={pm25Trend.data}
          color="#00f2fe"
          warnThreshold={25}
          critThreshold={75}
        />
        <TrendChart
          id="chart-temperature"
          title="Temperature"
          loading={tempTrend.loading}
          error={tempTrend.error}
          data={tempTrend.data}
          color="#4facfe"
        />
      </div>
    </section>
  );
}

// ---------------------------------------------------------------------------
// Main app
// ---------------------------------------------------------------------------
export default function App() {
  const [location, setLocation] = useState('Nashik');
  const [isLive, setIsLive] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  const { data, loading, error } = useDashboard(location, isLive, retryKey);
  const anomaliesState = useAnomalies(location, isLive, retryKey);
  const predictiveState = usePredictiveInsights(location, isLive, retryKey);

  function handleRetry() {
    setRetryKey((k) => k + 1);
  }

  function handleSelectMonitored(loc) {
    setLocation(loc);
    setIsLive(false);
  }

  function handleSearchLive(loc) {
    setLocation(loc);
    setIsLive(true);
  }

  const lr      = data?.latest_reading;
  const hasData = data?.has_data === true;

  return (
    <div className="app-layout">
      {/* ── Header ─────────────────────────────────────────── */}
      <DashboardHeader
        location={location}
        latestReading={lr}
        generatedAt={data?.generated_at}
        isLive={isLive}
      />

      {/* ── Location Selector ──────────────────────────────── */}
      <div className="selector-bar">
        <LocationSelector
          selected={location}
          isLive={isLive}
          onSelect={handleSelectMonitored}
          onSearch={handleSearchLive}
        />
      </div>

      {/* ── Main Content ───────────────────────────────────── */}
      <main className="dashboard-main" id="dashboard-main">

        {loading && <LoadingState />}

        {!loading && error && (
          <ErrorState message={error} onRetry={handleRetry} />
        )}

        {!loading && !error && !hasData && (
          <EmptyState location={location} />
        )}

        {!loading && !error && hasData && (
          <>
            {/* ── Active Alerts ────────────────────── */}
            <AlertsList alerts={data.alerts} />

            {/* ── Predictive Environmental Intelligence ── */}
            <PredictiveIntelligence
              data={predictiveState.data}
              loading={predictiveState.loading}
              error={predictiveState.error}
              isLive={isLive}
              location={location}
            />

            {/* ── AQI Insight ──────────────────────── */}
            <section className="section-wrapper" aria-label="AQI insight">
              <AQIBadge insight={data.aqi_insight} />
            </section>

            {/* ── Latest Reading Metrics ───────────── */}
            <section className="section-wrapper" aria-label="Latest environmental metrics">
              <h2 className="section-title">
                <CheckCircle size={18} />
                Latest Reading
              </h2>
              <div className="metrics-grid" id="metrics-grid">
                <MetricCard
                  id="metric-pm25"
                  icon={CloudFog}
                  label="PM2.5"
                  value={lr?.pm25}
                  unit="µg/m³"
                  status={lr?.pm25 > 75 ? 'critical' : lr?.pm25 > 25 ? 'warning' : 'good'}
                />
                <MetricCard
                  id="metric-pm10"
                  icon={CloudFog}
                  label="PM10"
                  value={lr?.pm10}
                  unit="µg/m³"
                  status={lr?.pm10 > 150 ? 'critical' : lr?.pm10 > 50 ? 'warning' : 'good'}
                />
                <MetricCard
                  id="metric-aqi"
                  icon={Gauge}
                  label="AQI"
                  value={lr?.aqi}
                  unit="/ 5"
                  status={aqiStatus(lr?.aqi)}
                />
                <MetricCard
                  id="metric-temperature"
                  icon={Thermometer}
                  label="Temperature"
                  value={lr?.temperature}
                  unit="°C"
                />
                <MetricCard
                  id="metric-humidity"
                  icon={Droplets}
                  label="Humidity"
                  value={lr?.humidity}
                  unit="%"
                />
                <MetricCard
                  id="metric-wind-speed"
                  icon={Wind}
                  label="Wind Speed"
                  value={lr?.wind_speed}
                  unit="m/s"
                />
              </div>
            </section>

            {/* ── Trend Charts ─────────────────────── */}
            <ChartsSection location={data.location} isLive={isLive} />

            {/* ── Detected Anomalies ─────────────────── */}
            <AnomaliesList
              anomaliesData={anomaliesState.data}
              loading={anomaliesState.loading}
              isLive={isLive}
            />

            {/* ── Historical Stats ─────────────────── */}
            <HistoricalStats stats={data.historical_stats} />
          </>
        )}
      </main>

      {/* ── Footer ─────────────────────────────────────────── */}
      <footer className="app-footer">
        <p>AeroSense — Predictive Environmental Intelligence & Real-Time Monitoring</p>
      </footer>
    </div>
  );
}

