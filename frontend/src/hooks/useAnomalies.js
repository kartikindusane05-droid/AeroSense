/**
 * frontend/src/hooks/useAnomalies.js
 * -----------------------------------
 * Custom React hook for fetching recent stored anomalies for a location.
 */

import { useState, useEffect } from 'react';
import { fetchStoredAnomalies } from '../api/anomalies';

export function useAnomalies(location, isLive = false, retryKey = 0) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(!isLive);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (isLive || !location) {
      setData(null);
      setLoading(false);
      setError(null);
      return;
    }

    let isMounted = true;
    setLoading(true);
    setError(null);

    fetchStoredAnomalies(location, 10)
      .then((res) => {
        if (isMounted) {
          setData(res);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || 'Failed to load stored anomalies');
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [location, isLive, retryKey]);

  return { data, loading, error };
}
