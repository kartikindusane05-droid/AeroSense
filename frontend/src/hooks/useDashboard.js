/**
 * frontend/src/hooks/useDashboard.js
 * -------------------------------------
 * Custom React hook that fetches and manages dashboard data for a given location.
 * Returns { data, loading, error } — components are kept fully presentational.
 */

import { useState, useEffect } from 'react';
import { fetchDashboard } from '../api/dashboard';

/**
 * @param {string} location - city name (e.g. "Nashik" or "Tokyo")
 * @param {boolean} isLive - true if this is a live fetch for a custom city
 * @param {number} retryKey - key to force re-fetch
 * @returns {{ data: object|null, loading: boolean, error: string|null }}
 */
export function useDashboard(location, isLive = false, retryKey = 0) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!location) return;

    let cancelled = false;

    setLoading(true);
    setError(null);
    setData(null);

    fetchDashboard(location, isLive)
      .then((json) => {
        if (!cancelled) {
          setData(json);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [location, isLive, retryKey]);

  return { data, loading, error };
}
