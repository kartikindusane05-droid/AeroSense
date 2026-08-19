import React from 'react';
import { AlertTriangle, Activity, CheckCircle2, Clock } from 'lucide-react';

/**
 * Format ISO UTC string to human-readable date & time.
 */
function formatTimestamp(isoStr) {
  if (!isoStr) return '—';
  try {
    const d = new Date(isoStr);
    return new Intl.DateTimeFormat('en-IN', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
      timeZone: 'Asia/Kolkata',
    }).format(d) + ' IST';
  } catch {
    return isoStr;
  }
}

export default function AnomaliesList({ anomaliesData, loading, isLive }) {
  if (isLive) {
    return (
      <section className="section-wrapper" aria-label="Environmental anomaly events" id="anomalies-section">
        <h2 className="section-title">
          <Activity size={18} />
          Environmental Anomalies
        </h2>
        <div className="state-panel state-panel--empty" style={{ minHeight: '140px', padding: '1.5rem' }}>
          <Activity size={24} />
          <p style={{ marginTop: '0.5rem' }}>Statistical anomaly tracking is enabled for continuously monitored locations.</p>
        </div>
      </section>
    );
  }

  const anomalies = anomaliesData?.anomalies || [];
  const count = anomalies.length;

  return (
    <section className="section-wrapper" aria-label="Environmental anomaly events" id="anomalies-section">
      <h2 className="section-title">
        <Activity size={18} />
        Detected Anomalies
        <span className="section-title__sub">
          {count > 0 ? `${count} historical event(s) recorded` : 'Z-score Outlier Engine'}
        </span>
      </h2>

      {loading && (
        <div className="anomalies-loading">
          <p>Analyzing historical anomalies…</p>
        </div>
      )}

      {!loading && count === 0 && (
        <div className="anomalies-empty" id="anomalies-empty">
          <CheckCircle2 size={24} className="anomalies-empty__icon" />
          <div>
            <p className="anomalies-empty__title">No anomalies detected</p>
            <p className="anomalies-empty__desc">
              All recent historical environmental observations are within expected statistical baseline ranges (|z| &lt; 2.0).
            </p>
          </div>
        </div>
      )}

      {!loading && count > 0 && (
        <div className="anomalies-grid" id="anomalies-grid">
          {anomalies.map((item) => {
            const isSpike = item.deviation >= 0;
            const severityClass = `anomaly-card--${item.severity.toLowerCase()}`;

            return (
              <div key={item.id} className={`anomaly-card ${severityClass}`} id={`anomaly-${item.id}`}>
                <div className="anomaly-card__header">
                  <div className="anomaly-card__tags">
                    <span className="anomaly-tag anomaly-tag--metric">{item.metric.toUpperCase()}</span>
                    <span className={`anomaly-tag anomaly-tag--severity anomaly-tag--${item.severity.toLowerCase()}`}>
                      {item.severity.toUpperCase()}
                    </span>
                  </div>
                  <span className="anomaly-card__time">
                    <Clock size={12} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
                    {formatTimestamp(item.timestamp)}
                  </span>
                </div>

                <div className="anomaly-card__body">
                  <div className="anomaly-card__stats">
                    <div className="anomaly-stat">
                      <span className="anomaly-stat__label">Observed</span>
                      <span className="anomaly-stat__val anomaly-stat__val--observed">
                        {item.observed_value} <small>{item.unit}</small>
                      </span>
                    </div>
                    <div className="anomaly-stat">
                      <span className="anomaly-stat__label">Baseline Mean</span>
                      <span className="anomaly-stat__val">
                        {item.baseline} <small>{item.unit}</small>
                      </span>
                    </div>
                    <div className="anomaly-stat">
                      <span className="anomaly-stat__label">Z-Score</span>
                      <span className={`anomaly-stat__val anomaly-stat__val--z ${item.z_score > 0 ? 'text-spike' : 'text-drop'}`}>
                        {item.z_score > 0 ? `+${item.z_score}` : item.z_score}σ
                      </span>
                    </div>
                  </div>

                  <p className="anomaly-card__msg">{item.message}</p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
