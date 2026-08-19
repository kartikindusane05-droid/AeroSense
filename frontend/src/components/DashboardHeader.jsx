/**
 * frontend/src/components/DashboardHeader.jsx
 * -----------------------------------------------
 * Top bar: AeroSense brand + live/historical status badge + IST timestamp.
 */

import React from 'react';
import { Wind, Clock, Radio, Database } from 'lucide-react';

function formatTimestamp(iso) {
  if (!iso) return null;
  try {
    const d = new Date(iso);
    return new Intl.DateTimeFormat('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
      timeZone: 'Asia/Kolkata',
    }).format(d) + ' IST';
  } catch {
    return iso;
  }
}

export default function DashboardHeader({ location, latestReading, generatedAt, isLive }) {
  const ts = latestReading?.timestamp ?? generatedAt;

  return (
    <header className="dashboard-header" id="dashboard-header">
      <div className="dashboard-header__brand">
        <div className="dashboard-header__logo">
          <Wind size={22} />
        </div>
        <span className="dashboard-header__name">AeroSense</span>
        <span className="dashboard-header__phase">Intelligence Platform</span>
      </div>
      {location && (
        <div className="dashboard-header__meta">
          <span className="dashboard-header__location">{location}</span>
          {isLive ? (
            <span className="header-status-badge header-status-badge--live" title="On-demand live OpenWeather observation">
              <Radio size={11} className="pulse" />
              LIVE TELEMETRY
            </span>
          ) : (
            <span className="header-status-badge header-status-badge--monitored" title="Continuously monitored & persisted in PostgreSQL">
              <Database size={11} />
              MONITORED
            </span>
          )}
          {ts && (
            <span className="dashboard-header__ts" aria-label="Observation timestamp">
              <Clock size={12} />
              {formatTimestamp(ts)}
            </span>
          )}
        </div>
      )}
    </header>
  );
}
