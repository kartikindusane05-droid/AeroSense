/**
 * frontend/src/components/HistoricalStats.jsx
 * -----------------------------------------------
 * Displays aggregate historical statistics from the backend.
 * Renders nothing when historical_stats is null (no data case).
 */

import React from 'react';
import { BarChart2 } from 'lucide-react';

function StatRow({ label, value, unit }) {
  return (
    <div className="stat-row">
      <span className="stat-row__label">{label}</span>
      <span className="stat-row__value">
        {value !== null && value !== undefined ? `${value}${unit ? ' ' + unit : ''}` : '—'}
      </span>
    </div>
  );
}

export default function HistoricalStats({ stats }) {
  if (!stats) return null;

  return (
    <section className="stats-section" aria-label="Historical environmental statistics" id="historical-stats-panel">
      <h2 className="section-title">
        <BarChart2 size={18} />
        Historical Statistics
        <span className="section-title__sub">{stats.reading_count} readings</span>
      </h2>
      <div className="stats-grid">
        <div className="stats-group">
          <div className="stats-group__title">Particulate Matter</div>
          <StatRow label="Avg PM2.5"  value={stats.avg_pm25}  unit="µg/m³" />
          <StatRow label="Avg PM10"   value={stats.avg_pm10}  unit="µg/m³" />
          <StatRow label="Min PM2.5"  value={stats.min_pm25}  unit="µg/m³" />
          <StatRow label="Max PM2.5"  value={stats.max_pm25}  unit="µg/m³" />
        </div>
        <div className="stats-group">
          <div className="stats-group__title">Meteorological</div>
          <StatRow label="Avg Temperature" value={stats.avg_temperature} unit="°C"   />
          <StatRow label="Avg Humidity"    value={stats.avg_humidity}    unit="%"    />
        </div>
      </div>
    </section>
  );
}
