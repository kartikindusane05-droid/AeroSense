/**
 * frontend/src/api/predictive.js
 * --------------------------------
 * API client for fetching consolidated predictive environmental intelligence.
 * Endpoint: GET /api/v1/predictive-insights/{location}
 */

import { API_V1_URL } from './config';

/**
 * Fetch predictive environmental intelligence for a monitored location.
 * @param {string} location - Location name (e.g., 'Nashik', 'Mumbai')
 * @returns {Promise<Object>} PredictiveInsightsResponse JSON
 */
export async function fetchPredictiveInsights(location) {
  const encLoc = encodeURIComponent(location.toLowerCase());
  const url = `${API_V1_URL}/predictive-insights/${encLoc}`;

  let response;
  try {
    response = await fetch(url);
  } catch {
    throw new Error('Cannot reach the AeroSense backend. Is it running on port 8000?');
  }

  if (response.status === 404) {
    throw new Error(`Location "${location}" is not monitored for predictive intelligence.`);
  }

  if (!response.ok) {
    let errorDetail = `Failed to fetch predictive insights (HTTP ${response.status})`;
    try {
      const errJson = await response.json();
      if (errJson.detail) {
        errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
      }
    } catch {
      // Use fallback
    }
    throw new Error(errorDetail);
  }

  return response.json();
}
