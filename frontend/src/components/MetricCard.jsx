/**
 * frontend/src/components/MetricCard.jsx
 * -----------------------------------------
 * A single environmental metric display card.
 * Shows an icon, label, value with unit, and an optional colour-coded status dot.
 */

import React from 'react';

export default function MetricCard({ icon: Icon, label, value, unit, status, id }) {
  return (
    <div className="metric-card" id={id} aria-label={`${label}: ${value ?? '—'} ${unit ?? ''}`}>
      <div className="metric-card__header">
        <div className="metric-card__icon">
          {Icon && <Icon size={18} />}
        </div>
        {status && (
          <span className={`metric-card__status metric-card__status--${status}`} aria-label={`Status: ${status}`} />
        )}
      </div>
      <div className="metric-card__value">
        {value !== null && value !== undefined ? (
          <>
            <span className="metric-card__number">{value}</span>
            {unit && <span className="metric-card__unit">{unit}</span>}
          </>
        ) : (
          <span className="metric-card__null">—</span>
        )}
      </div>
      <div className="metric-card__label">{label}</div>
    </div>
  );
}
