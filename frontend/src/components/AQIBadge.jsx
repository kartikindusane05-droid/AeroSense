/**
 * frontend/src/components/AQIBadge.jsx
 * ----------------------------------------
 * Displays the AQI insight from the backend: category pill, description,
 * and health recommendation. Renders nothing when aqi_insight is null.
 */

import React from 'react';
import { Heart } from 'lucide-react';

const CATEGORY_CLASS = {
  Good:      'aqi-badge--good',
  Fair:      'aqi-badge--fair',
  Moderate:  'aqi-badge--moderate',
  Poor:      'aqi-badge--poor',
  'Very Poor': 'aqi-badge--very-poor',
};

export default function AQIBadge({ insight }) {
  if (!insight) return null;

  const cls = CATEGORY_CLASS[insight.category] ?? 'aqi-badge--fair';

  return (
    <div className={`aqi-badge ${cls}`} id="aqi-insight-card" aria-label={`AQI: ${insight.aqi} — ${insight.category}`}>
      <div className="aqi-badge__header">
        <Heart size={16} />
        <span className="aqi-badge__label">AQI Risk Classification</span>
        <span className="aqi-badge__score">AQI {insight.aqi}</span>
      </div>
      <div className="aqi-badge__category">{insight.category}</div>
      <p className="aqi-badge__description">{insight.description}</p>
      <div className="aqi-badge__rec">
        <span className="aqi-badge__rec-label">Recommendation</span>
        <p>{insight.recommendation}</p>
      </div>
    </div>
  );
}
