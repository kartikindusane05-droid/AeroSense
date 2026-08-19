/**
 * frontend/src/api/dashboard.js
 * --------------------------------
 * API client for the AeroSense backend dashboard endpoint.
 * Calls GET /api/v1/dashboard/{location} and returns the parsed JSON.
 * All error normalisation happens here so components stay clean.
 */

import { API_V1_URL } from './config';

/**
 * Fetch the dashboard summary for a location.
 * @param {string} location  - e.g. "Nashik" or "Tokyo"
 * @param {boolean} isLive   - true if fetching on-demand live data for a custom city
 * @returns {Promise<object>} DashboardSummaryResponse from the backend
 * @throws {Error} with a user-friendly message on network or API errors
 */
export async function fetchDashboard(location, isLive = false) {
  const encLoc = encodeURIComponent(location);
  const url = isLive 
    ? `${API_V1_URL}/dashboard/live?q=${encLoc}`
    : `${API_V1_URL}/dashboard/${encLoc.toLowerCase()}`;

  let response;
  try {
    response = await fetch(url);
  } catch {
    throw new Error('Cannot reach the AeroSense backend. Is it running on port 8000?');
  }

  if (response.status === 404) {
    if (isLive) {
      throw new Error(`City "${location}" could not be found.`);
    } else {
      throw new Error(`Location "${location}" is not monitored.`);
    }
  }

  if (response.status === 502) {
    const errObj = await response.json().catch(() => ({}));
    throw new Error(errObj.detail || 'External API failure (Geocoding/Weather).');
  }

  if (!response.ok) {
    throw new Error(`Backend returned ${response.status}. Please try again.`);
  }

  return response.json();
}
