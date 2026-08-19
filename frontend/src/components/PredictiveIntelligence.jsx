import React from 'react';
import {
  Sparkles,
  ShieldAlert,
  ShieldCheck,
  TrendingUp,
  TrendingDown,
  Minus,
  Lightbulb,
  Compass,
  Activity,
  AlertTriangle,
  CheckCircle2,
  Info,
  Clock,
  Gauge,
  Loader2,
} from 'lucide-react';

/**
 * Helper to get condition styling and icon.
 */
function getConditionConfig(condition) {
  const cond = (condition || '').toLowerCase();
  if (cond === 'improving') {
    return {
      label: 'Improving',
      badgeClass: 'predictive-badge--improving',
      cardClass: 'predictive-card--improving',
      icon: TrendingDown,
      subtext: 'Pollutant concentrations and environmental stress decreasing',
    };
  }
  if (cond === 'worsening') {
    return {
      label: 'Worsening',
      badgeClass: 'predictive-badge--worsening',
      cardClass: 'predictive-card--worsening',
      icon: TrendingUp,
      subtext: 'Pollutant concentrations or environmental hazards rising',
    };
  }
  return {
    label: 'Stable',
    badgeClass: 'predictive-badge--stable',
    cardClass: 'predictive-card--stable',
    icon: Minus,
    subtext: 'Environmental metrics holding within regular baseline range',
  };
}

/**
 * Helper to get severity styling.
 */
function getSeverityConfig(severity) {
  const sev = (severity || 'low').toLowerCase();
  if (sev === 'critical') {
    return {
      label: 'Critical Risk',
      badgeClass: 'predictive-severity--critical',
      cardClass: 'predictive-card--critical',
      icon: AlertTriangle,
    };
  }
  if (sev === 'high') {
    return {
      label: 'High Risk',
      badgeClass: 'predictive-severity--high',
      cardClass: 'predictive-card--high',
      icon: AlertTriangle,
    };
  }
  if (sev === 'moderate') {
    return {
      label: 'Moderate Risk',
      badgeClass: 'predictive-severity--moderate',
      cardClass: 'predictive-card--moderate',
      icon: Info,
    };
  }
  return {
    label: 'Low Risk',
    badgeClass: 'predictive-severity--low',
    cardClass: 'predictive-card--low',
    icon: ShieldCheck,
  };
}

/**
 * Format ISO timestamp to readable time string.
 */
function formatGeneratedTime(isoStr) {
  if (!isoStr) return null;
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
    return null;
  }
}

export default function PredictiveIntelligence({ data, loading, error, isLive, location }) {
  // ── Live-Search Placeholder ──────────────────────────────────────────────
  if (isLive) {
    return (
      <section
        className="section-wrapper predictive-section"
        aria-label="Predictive environmental intelligence"
        id="predictive-intelligence-section"
      >
        <h2 className="section-title">
          <Sparkles size={18} className="predictive-title-icon" />
          Predictive Intelligence
        </h2>
        <div className="state-panel state-panel--empty" style={{ minHeight: '140px', padding: '1.5rem' }}>
          <Sparkles size={24} />
          <p style={{ marginTop: '0.5rem' }}>
            Predictive intelligence models time-series trends and is active for continuously monitored locations.
          </p>
        </div>
      </section>
    );
  }

  // ── Loading State ────────────────────────────────────────────────────────
  if (loading) {
    return (
      <section
        className="section-wrapper predictive-section"
        aria-label="Predictive environmental intelligence"
        id="predictive-intelligence-section"
      >
        <h2 className="section-title">
          <Sparkles size={18} className="predictive-title-icon" />
          Predictive Intelligence
          <span className="section-title__sub">Synthesizing trends & anomalies…</span>
        </h2>
        <div className="predictive-loading" id="predictive-loading">
          <Loader2 size={24} className="spin" />
          <span>Generating predictive forecast & condition synthesis…</span>
        </div>
      </section>
    );
  }

  // ── Error State ──────────────────────────────────────────────────────────
  if (error) {
    return (
      <section
        className="section-wrapper predictive-section"
        aria-label="Predictive environmental intelligence"
        id="predictive-intelligence-section"
      >
        <h2 className="section-title">
          <Sparkles size={18} className="predictive-title-icon" />
          Predictive Intelligence
        </h2>
        <div className="predictive-error" id="predictive-error" role="alert">
          <AlertTriangle size={20} />
          <span>{error}</span>
        </div>
      </section>
    );
  }

  // ── Empty State (No historical data or has_data is false) ─────────────────
  if (!data || !data.has_data) {
    return (
      <section
        className="section-wrapper predictive-section"
        aria-label="Predictive environmental intelligence"
        id="predictive-intelligence-section"
      >
        <h2 className="section-title">
          <Sparkles size={18} className="predictive-title-icon" />
          Predictive Intelligence
        </h2>
        <div className="predictive-empty" id="predictive-empty">
          <Info size={24} className="predictive-empty__icon" />
          <div>
            <p className="predictive-empty__title">
              Insufficient historical data for {location || data?.location || 'this location'}
            </p>
            <p className="predictive-empty__desc">
              {data?.outlook || 'Predictive forecasting requires continuous collection cycles to model trends.'}
            </p>
          </div>
        </div>
      </section>
    );
  }

  // ── Data Loaded State ────────────────────────────────────────────────────
  const {
    overall_condition,
    primary_risk,
    risk_severity,
    risk_score,
    outlook,
    recommendation,
    generated_at,
    forecast_summary,
    anomaly_summary,
  } = data;

  const conditionConfig = getConditionConfig(overall_condition);
  const severityConfig = getSeverityConfig(risk_severity);
  const ConditionIcon = conditionConfig.icon;
  const SeverityIcon = severityConfig.icon;
  const genTime = formatGeneratedTime(generated_at);

  const forecastEntries = forecast_summary ? Object.entries(forecast_summary) : [];
  const riskCategory = (risk_score?.category || risk_severity || 'low').toLowerCase();

  return (
    <section
      className="section-wrapper predictive-section"
      aria-label="Predictive environmental intelligence"
      id="predictive-intelligence-section"
    >
      {/* ── Section Header ────────────────────────────────────────── */}
      <div className="predictive-header">
        <h2 className="section-title" style={{ marginBottom: 0 }}>
          <Sparkles size={18} className="predictive-title-icon" />
          Predictive Intelligence
          <span className="section-title__sub">
            Forecasting & Anomaly Synthesis {genTime ? `· ${genTime}` : ''}
          </span>
        </h2>
      </div>

      {/* ── Top Summary Cards: Condition, Primary Risk & Risk Score ── */}
      <div className="predictive-summary-grid" id="predictive-summary-grid">
        {/* Overall Condition Card */}
        <div className={`predictive-card ${conditionConfig.cardClass}`} id="predictive-condition-card">
          <div className="predictive-card__header">
            <span className="predictive-card__label">Overall Condition</span>
            <span className={`predictive-badge ${conditionConfig.badgeClass}`}>
              <ConditionIcon size={13} style={{ marginRight: '4px' }} />
              {conditionConfig.label}
            </span>
          </div>
          <p className="predictive-card__subtext">{conditionConfig.subtext}</p>
        </div>

        {/* Environmental Risk Score Card (Phase 6) */}
        {risk_score ? (
          <div className={`predictive-card predictive-card--risk-score ${severityConfig.cardClass}`} id="predictive-risk-score-card">
            <div className="predictive-card__header">
              <span className="predictive-card__label">Risk Index (0–100)</span>
              <span className={`predictive-badge ${severityConfig.badgeClass}`}>
                {risk_score.category.toUpperCase()}
              </span>
            </div>
            <div className="predictive-risk-score__val-row">
              <span className={`predictive-risk-score__num predictive-risk-score__num--${riskCategory}`}>
                {risk_score.score}
              </span>
              <span className="predictive-risk-score__max">/ 100</span>
            </div>
            <div className="predictive-risk-score__meter" aria-hidden="true">
              <div
                className={`predictive-risk-score__fill predictive-risk-score__fill--${riskCategory}`}
                style={{ width: `${Math.max(4, Math.min(100, risk_score.score))}%` }}
              />
            </div>
          </div>
        ) : (
          <div className={`predictive-card ${severityConfig.cardClass}`} id="predictive-risk-card">
            <div className="predictive-card__header">
              <span className="predictive-card__label">Primary Environmental Risk</span>
              <span className={`predictive-badge ${severityConfig.badgeClass}`}>
                <SeverityIcon size={13} style={{ marginRight: '4px' }} />
                {severityConfig.label}
              </span>
            </div>
            <p className="predictive-card__risk-text">
              {primary_risk || 'No immediate environmental risks detected'}
            </p>
          </div>
        )}

        {/* Primary Risk & Severity Card */}
        <div className={`predictive-card ${severityConfig.cardClass}`} id="predictive-risk-card">
          <div className="predictive-card__header">
            <span className="predictive-card__label">Primary Environmental Risk</span>
            <span className={`predictive-badge ${severityConfig.badgeClass}`}>
              <SeverityIcon size={13} style={{ marginRight: '4px' }} />
              {severityConfig.label}
            </span>
          </div>
          <p className="predictive-card__risk-text">
            {primary_risk || 'No immediate environmental risks detected'}
          </p>
        </div>
      </div>

      {/* ── Detailed Outlook & Actionable Recommendation ──────────── */}
      <div className="predictive-details-grid" id="predictive-details-grid">
        {/* Outlook Narrative */}
        <div className="predictive-detail-box predictive-detail-box--outlook" id="predictive-outlook-box">
          <div className="predictive-detail-box__header">
            <div className="predictive-detail-box__icon-wrapper predictive-detail-box__icon--outlook">
              <Compass size={16} />
            </div>
            <span className="predictive-detail-box__title">Projected Outlook</span>
          </div>
          <p className="predictive-detail-box__body">{outlook}</p>
        </div>

        {/* Actionable Recommendation */}
        <div className="predictive-detail-box predictive-detail-box--rec" id="predictive-recommendation-box">
          <div className="predictive-detail-box__header">
            <div className="predictive-detail-box__icon-wrapper predictive-detail-box__icon--rec">
              <Lightbulb size={16} />
            </div>
            <span className="predictive-detail-box__title">Actionable Recommendation</span>
          </div>
          <p className="predictive-detail-box__body">{recommendation}</p>
        </div>
      </div>

      {/* ── Trajectory & Anomaly Context Bar ──────────────────────── */}
      {(forecastEntries.length > 0 || anomaly_summary) && (
        <div className="predictive-trajectories" id="predictive-trajectories">
          {forecastEntries.map(([key, item]) => {
            const isIncreasing = item.trend === 'increasing';
            const isDecreasing = item.trend === 'decreasing';
            const trendClass = isIncreasing
              ? 'predictive-chip--trend-up'
              : isDecreasing
              ? 'predictive-chip--trend-down'
              : 'predictive-chip--trend-stable';

            const confPercent = item.confidence_score != null ? Math.round(item.confidence_score * 100) : null;
            const hasBounds = item.lower_bound != null && item.upper_bound != null;

            return (
              <div key={key} className={`predictive-chip ${trendClass}`}>
                <div className="predictive-chip__metric">{item.metric.toUpperCase()}</div>
                <div className="predictive-chip__values">
                  <span>{item.current_value != null ? `${item.current_value} ${item.unit}` : '—'}</span>
                  <span className="predictive-chip__arrow">→</span>
                  <span className="predictive-chip__predicted">
                    {item.predicted_end_value != null ? `${item.predicted_end_value} ${item.unit}` : '—'}
                  </span>
                  {item.delta != null && (
                    <span className="predictive-chip__delta">
                      ({item.delta > 0 ? `+${item.delta}` : item.delta})
                    </span>
                  )}
                </div>
                {confPercent != null && (
                  <span className="predictive-chip__conf" title="Forecast Confidence Score">
                    {confPercent}% conf
                  </span>
                )}
                {hasBounds && (
                  <span className="predictive-chip__bounds" title="95% Prediction Interval">
                    [{item.lower_bound}–{item.upper_bound}]
                  </span>
                )}
                <span className="predictive-chip__trend-tag">{item.trend}</span>
              </div>
            );
          })}

          {anomaly_summary && (
            <div className="predictive-chip predictive-chip--anomaly">
              <div className="predictive-chip__metric">ANOMALY INSIGHT</div>
              <div className="predictive-chip__values">
                <span>
                  {anomaly_summary.total_anomalies} event{anomaly_summary.total_anomalies === 1 ? '' : 's'}
                </span>
                {anomaly_summary.dominant_metric && (
                  <span className="predictive-chip__anomaly-detail">
                    · Dominant: {anomaly_summary.dominant_metric.toUpperCase()}
                  </span>
                )}
              </div>
              <span className="predictive-chip__trend-tag">
                Freq: {anomaly_summary.anomaly_trend}
              </span>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
