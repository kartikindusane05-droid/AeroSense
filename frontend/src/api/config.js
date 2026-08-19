/**
 * frontend/src/api/config.js
 * ----------------------------
 * Centralized API configuration supporting environment variable overrides.
 *
 * In development: defaults to http://127.0.0.1:8000
 * In production: set VITE_API_BASE_URL in your build or environment
 * (e.g. VITE_API_BASE_URL=https://api.aerosense.example.com)
 */

export const API_BASE_URL = (
  (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) ||
  'http://127.0.0.1:8000'
).replace(/\/+$/, '');

export const API_V1_URL = `${API_BASE_URL}/api/v1`;
