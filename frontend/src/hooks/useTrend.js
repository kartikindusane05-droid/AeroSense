/**
 * frontend/src/hooks/useTrend.js
 * --------------------------------
 * Custom hook to fetch time-series trend data for a location + metric.
 * Cancels in-flight requests when location or metric changes.
 *
 * @param {string} location
 * @param {string} metric    - "pm25" | "temperature" | etc.
 * @param {number} limit
 * @returns {{ data: object|null, loading: boolean, error: string|null }}
 */

import { useState, useEffect } from 'react';
import { fetchTrend } from '../api/trends';

export function useTrend(location, metric, limit = 50) {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  useEffect(() => {
    if (!location || !metric) return;

    let cancelled = false;
    setLoading(true);
    setError(null);
    setData(null);

    fetchTrend(location, metric, limit)
      .then((json) => {
        if (!cancelled) { setData(json); setLoading(false); }
      })
      .catch((err) => {
        if (!cancelled) { setError(err.message); setLoading(false); }
      });

    return () => { cancelled = true; };
  }, [location, metric, limit]);

  return { data, loading, error };
}
