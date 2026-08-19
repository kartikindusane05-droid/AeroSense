/**
 * frontend/src/api/trends.js
 * ---------------------------
 * API client for GET /api/v1/trends/{location}?metric={metric}&limit={limit}
 * Returns { location, metric, unit, count, data_points: [{timestamp, value}] }
 */

import { API_V1_URL } from './config';

/**
 * @param {string} location  - e.g. "Nashik"
 * @param {string} metric    - e.g. "pm25" | "temperature"
 * @param {number} limit     - 1–100
 * @returns {Promise<object>} TrendResponse
 */
export async function fetchTrend(location, metric, limit = 50) {
  const url = `${API_V1_URL}/trends/${encodeURIComponent(location.toLowerCase())}?metric=${metric}&limit=${limit}`;

  let response;
  try {
    response = await fetch(url);
  } catch {
    throw new Error('Cannot reach the AeroSense backend. Is it running on port 8000?');
  }

  if (response.status === 404) {
    throw new Error(`Location "${location}" is not monitored.`);
  }

  if (response.status === 400) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Bad request for metric "${metric}".`);
  }

  if (!response.ok) {
    throw new Error(`Backend returned ${response.status}. Please try again.`);
  }

  return response.json();
}
