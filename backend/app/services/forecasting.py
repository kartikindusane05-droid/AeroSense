"""
backend/app/services/forecasting.py
--------------------------------------
ForecastingService for Phase 4D & Phase 6 — Advanced Environmental Forecasting.

Approach: Weighted Linear Regression with Exponential Recency Decay & Uncertainty Bounds.
- Zero external dependencies (uses Python standard library only: math, statistics).
- Exponential time-decay weighting gives recent atmospheric conditions greater influence.
- Computes 95% confidence prediction intervals (lower & upper bounds) and sample-size-aware
  confidence scores.
- Reads strictly from PostgreSQL historical readings; makes 0 external OpenWeather API calls.
"""

import math
import statistics
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.environmental_reading import EnvironmentalReading
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.schemas.forecast import ForecastDataPoint, ForecastResponse


# ---------------------------------------------------------------------------
# Forecast configuration
# ---------------------------------------------------------------------------

# Minimum historical observations required to fit a linear trend model
MIN_OBSERVATIONS: int = 3

# Default forecast horizon (number of future data points to return)
DEFAULT_HORIZON: int = 6

# Maximum allowed forecast horizon
MAX_HORIZON: int = 24

# Internal training window: number of most-recent readings to use for fitting
TRAINING_WINDOW: int = 50

# Forecast method identifier (used in response for transparency)
FORECAST_METHOD: str = "weighted_linear_regression"

# Supported forecast metrics: maps metric key → (ORM column attribute name, display unit)
FORECAST_METRICS: Dict[str, Tuple[str, str]] = {
    "pm25": ("pm25", "\u00b5g/m\u00b3"),
    "temperature": ("temperature", "\u00b0C"),
}


# ---------------------------------------------------------------------------
# Pure-Python Regression & Uncertainty Estimation Helpers
# ---------------------------------------------------------------------------

def fit_linear_trend(
    times: List[float], values: List[float]
) -> Tuple[float, float]:
    """
    Fits standard OLS linear trend: y = slope * x + intercept.
    Retained for baseline comparisons and backward compatibility.
    """
    n = len(times)
    if n < 2:
        return (0.0, values[0] if values else 0.0)

    mean_x = sum(times) / n
    mean_y = sum(values) / n

    ss_xx = sum((x - mean_x) ** 2 for x in times)
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(times, values))

    if ss_xx == 0.0:
        return (0.0, mean_y)

    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x
    return (slope, intercept)


def fit_weighted_linear_trend(
    times: List[float],
    values: List[float],
    half_life_ratio: float = 0.5,
) -> Tuple[float, float, float, float, float]:
    """
    Fits a weighted linear trend with exponential recency weighting and
    computes residual standard error and weighted center.

    Parameters
    ----------
    times   : List of elapsed-seconds floats (x-axis), sorted ascending.
    values  : Corresponding metric values (y-axis).
    half_life_ratio : Fraction of total time span corresponding to half-weight.

    Returns
    -------
    (slope, intercept, residual_se, mean_x_w, ss_xx_w)
    """
    n = len(times)
    if n < 2:
        val = values[0] if values else 0.0
        return (0.0, val, 1.0, times[0] if times else 0.0, 1.0)

    max_t = times[-1]
    min_t = times[0]
    span = max(1.0, max_t - min_t)

    # Compute exponential decay weights: w_i = 2 ** (-(max_t - t_i) / (span * half_life_ratio))
    half_life = max(1.0, span * half_life_ratio)
    weights = [math.exp(-0.693147 * (max_t - t) / half_life) for t in times]
    sum_w = sum(weights)

    mean_x_w = sum(w * x for w, x in zip(weights, times)) / sum_w
    mean_y_w = sum(w * y for w, y in zip(weights, values)) / sum_w

    ss_xx_w = sum(w * (x - mean_x_w) ** 2 for w, x in zip(weights, times))
    ss_xy_w = sum(w * (x - mean_x_w) * (y - mean_y_w) for w, x, y in zip(weights, times, values))

    if ss_xx_w <= 1e-9:
        slope = 0.0
        intercept = mean_y_w
    else:
        slope = ss_xy_w / ss_xx_w
        intercept = mean_y_w - slope * mean_x_w

    # Calculate weighted residual variance
    residuals = [(y - (slope * x + intercept)) for x, y in zip(times, values)]
    weighted_rss = sum(w * (r ** 2) for w, r in zip(weights, residuals))
    effective_df = max(1.0, sum_w - 2.0)
    residual_se = math.sqrt(weighted_rss / effective_df)

    # Fallback to standard deviation of values if residual SE is near zero
    if residual_se < 1e-4:
        if len(values) > 1:
            residual_se = max(0.5, statistics.stdev(values) * 0.2)
        else:
            residual_se = 1.0

    return (slope, intercept, residual_se, mean_x_w, ss_xx_w)


def estimate_interval_seconds(readings: List[EnvironmentalReading]) -> int:
    """
    Estimates the median sampling interval between historical readings in seconds.
    Falls back to 1800 (30 minutes) if fewer than 2 readings are provided.
    """
    if len(readings) < 2:
        return 1800

    sorted_readings = sorted(readings, key=lambda r: r.timestamp)
    gaps = [
        (sorted_readings[i + 1].timestamp - sorted_readings[i].timestamp).total_seconds()
        for i in range(len(sorted_readings) - 1)
        if sorted_readings[i + 1].timestamp != sorted_readings[i].timestamp
    ]

    if not gaps:
        return 1800

    return int(statistics.median(gaps))


# ---------------------------------------------------------------------------
# ForecastingService
# ---------------------------------------------------------------------------

class ForecastingService:
    """
    Service providing short-term environmental metric forecasting using
    robust weighted linear regression with uncertainty bounds on historical data.

    Design contract:
    - Method `get_forecast` is the single public API surface.
    - Reads strictly from PostgreSQL; makes 0 external OpenWeather API calls.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = EnvironmentalReadingRepository(db)

    def get_forecast(
        self,
        location_name: str,
        metric: str,
        horizon: int = DEFAULT_HORIZON,
    ) -> ForecastResponse:
        """
        Generates a short-term forecast with 95% confidence bounds for an environmental metric.

        Parameters
        ----------
        location_name : Name of the monitored location.
        metric        : Metric key (must be in FORECAST_METRICS).
        horizon       : Number of future data points to predict.

        Returns
        -------
        ForecastResponse with forecast data points & confidence intervals.
        """
        column_attr, unit = FORECAST_METRICS[metric]
        safe_horizon = max(1, min(horizon, MAX_HORIZON))

        # 1. Fetch most recent TRAINING_WINDOW readings, oldest-first for fitting
        raw_readings: List[EnvironmentalReading] = self.repository.get_recent_readings(
            location_name=location_name, limit=TRAINING_WINDOW
        )
        readings = list(reversed(raw_readings))

        # 2. Filter to readings where this metric has a non-null value
        valid_readings = [
            r for r in readings if getattr(r, column_attr, None) is not None
        ]

        if len(valid_readings) < MIN_OBSERVATIONS:
            return ForecastResponse(
                location=location_name,
                metric=metric,
                unit=unit,
                has_data=False,
                horizon=safe_horizon,
                data_points_used=len(valid_readings),
                interval_seconds=None,
                method=FORECAST_METHOD,
                forecast=[],
                message=(
                    f"Insufficient historical data for '{metric}' at '{location_name}'. "
                    f"Minimum {MIN_OBSERVATIONS} observations required; "
                    f"found {len(valid_readings)}."
                ),
            )

        # 3. Extract time axis (elapsed seconds from earliest) and values
        t0: datetime = valid_readings[0].timestamp
        times: List[float] = [
            (r.timestamp - t0).total_seconds() for r in valid_readings
        ]
        values: List[float] = [float(getattr(r, column_attr)) for r in valid_readings]
        n_obs = len(valid_readings)

        # 4. Fit Weighted Linear Regression with Recency Decay & Uncertainty
        slope, intercept, residual_se, mean_x_w, ss_xx_w = fit_weighted_linear_trend(
            times, values
        )

        # 5. Estimate future sampling interval
        interval_secs: int = estimate_interval_seconds(valid_readings)

        # 6. Generate future forecast points with prediction intervals
        last_timestamp: datetime = valid_readings[-1].timestamp
        last_x: float = times[-1]

        # Base confidence factor from historical sample size (scales 0.4 -> 1.0 for n >= 15)
        sample_size_factor = min(1.0, 0.4 + 0.6 * (n_obs / 15.0))

        forecast_points: List[ForecastDataPoint] = []
        confidence_scores: List[float] = []

        for step in range(1, safe_horizon + 1):
            future_x = last_x + step * interval_secs
            predicted_raw = slope * future_x + intercept

            # Standard error of prediction at future_x (incorporates regression variance + forecast distance)
            dist_factor = ((future_x - mean_x_w) ** 2) / max(1.0, ss_xx_w)
            pred_se = residual_se * math.sqrt(1.0 + (1.0 / n_obs) + dist_factor)

            # 95% Prediction Interval margin of error (t_critical ~ 1.96 - 2.1 depending on df)
            t_crit = 2.0 if n_obs >= 10 else 2.2
            margin = t_crit * pred_se

            # Clamping bounds for physically bounded metrics
            is_bounded = metric in ("pm25", "pm10")
            predicted = max(0.0, predicted_raw) if is_bounded else predicted_raw
            lower_bound = max(0.0, predicted_raw - margin) if is_bounded else (predicted_raw - margin)
            upper_bound = max(0.0, predicted_raw + margin) if is_bounded else (predicted_raw + margin)

            # Confidence score decays with horizon step and prediction dispersion
            step_decay = max(0.2, 1.0 - (step - 1) * 0.04)
            rel_error = pred_se / max(1.0, abs(predicted_raw))
            error_factor = max(0.3, 1.0 / (1.0 + 0.5 * rel_error))
            step_confidence = round(
                max(0.15, min(0.98, sample_size_factor * step_decay * error_factor)),
                2,
            )

            future_ts = last_timestamp + timedelta(seconds=step * interval_secs)
            if future_ts.tzinfo is None:
                future_ts = future_ts.replace(tzinfo=timezone.utc)

            forecast_points.append(
                ForecastDataPoint(
                    timestamp=future_ts,
                    predicted_value=round(predicted, 4),
                    metric=metric,
                    unit=unit,
                    confidence_score=step_confidence,
                    lower_bound=round(lower_bound, 2),
                    upper_bound=round(upper_bound, 2),
                )
            )
            confidence_scores.append(step_confidence)

        avg_confidence = (
            round(sum(confidence_scores) / len(confidence_scores), 2)
            if confidence_scores
            else None
        )

        return ForecastResponse(
            location=location_name,
            metric=metric,
            unit=unit,
            has_data=True,
            horizon=safe_horizon,
            data_points_used=len(valid_readings),
            interval_seconds=interval_secs,
            method=FORECAST_METHOD,
            confidence_level=0.95,
            average_confidence=avg_confidence,
            forecast=forecast_points,
        )
