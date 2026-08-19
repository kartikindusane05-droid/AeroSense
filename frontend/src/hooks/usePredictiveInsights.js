/**
 * frontend/src/hooks/usePredictiveInsights.js
 * --------------------------------------------
 * Custom React hook for fetching predictive environmental intelligence.
 */

import { useState, useEffect } from 'react';
import { fetchPredictiveInsights } from '../api/predictive';

export function usePredictiveInsights(location, isLive = false, retryKey = 0) {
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

    fetchPredictiveInsights(location)
      .then((res) => {
        if (isMounted) {
          setData(res);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || 'Failed to load predictive insights');
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [location, isLive, retryKey]);

  return { data, loading, error };
}
