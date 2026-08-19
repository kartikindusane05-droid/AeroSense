/**
 * frontend/src/api/anomalies.js
 * ------------------------------
 * API client for fetching persisted environmental anomalies.
 */

import { API_V1_URL } from './config';

/**
 * Fetch recent stored anomalies for a location from PostgreSQL backend.
 * @param {string} location - Location name (e.g., 'Nashik')
 * @param {number} limit - Maximum number of stored anomalies to fetch (default: 10)
 * @returns {Promise<Object>} StoredAnomaliesResponse JSON
 */
export async function fetchStoredAnomalies(location, limit = 10) {
  const url = `${API_V1_URL}/anomalies/${encodeURIComponent(location.toLowerCase())}/stored?limit=${limit}`;

  const response = await fetch(url);
  if (!response.ok) {
    let errorDetail = `Failed to fetch anomalies (HTTP ${response.status})`;
    try {
      const errJson = await response.json();
      if (errJson.detail) {
        errorDetail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
      }
    } catch {
      // Use fallback errorDetail
    }
    throw new Error(errorDetail);
  }

  return response.json();
}
