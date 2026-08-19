/**
 * frontend/src/components/AlertsList.jsx
 * ------------------------------------------
 * Renders the list of active environmental alerts from the backend.
 * Shows nothing (not even a heading) when the alerts array is empty.
 */

import React from 'react';
import { AlertTriangle, AlertOctagon } from 'lucide-react';

const SEVERITY_ICON = {
  warning:  AlertTriangle,
  critical: AlertOctagon,
};

export default function AlertsList({ alerts }) {
  if (!alerts || alerts.length === 0) return null;

  return (
    <section className="alerts-section" aria-label="Active environmental alerts">
      <h2 className="section-title section-title--alert">
        <AlertTriangle size={18} />
        Active Alerts ({alerts.length})
      </h2>
      <ul className="alerts-list" role="list">
        {alerts.map((alert, idx) => {
          const Icon = SEVERITY_ICON[alert.severity] ?? AlertTriangle;
          return (
            <li
              key={idx}
              id={`alert-${alert.metric}-${idx}`}
              className={`alert-item alert-item--${alert.severity}`}
              role="listitem"
              aria-label={`${alert.severity} alert for ${alert.metric}`}
            >
              <div className="alert-item__icon">
                <Icon size={18} />
              </div>
              <div className="alert-item__body">
                <div className="alert-item__header">
                  <span className={`alert-item__severity alert-item__severity--${alert.severity}`}>
                    {alert.severity.toUpperCase()}
                  </span>
                  <span className="alert-item__metric">{alert.metric.toUpperCase()}</span>
                  <span className="alert-item__values">
                    {alert.current_value} / threshold {alert.threshold}
                  </span>
                </div>
                <p className="alert-item__message">{alert.message}</p>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
