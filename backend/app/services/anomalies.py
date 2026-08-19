"""
backend/app/services/anomalies.py
-----------------------------------
Statistical environmental anomaly detection service for PostgreSQL historical data.
Analyzes historical PM2.5, PM10, AQI, temperature, and humidity readings using Z-score
deviation from rolling baseline / sample statistics.
"""

import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.environmental_reading import EnvironmentalReading
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.repositories.environmental_anomaly import EnvironmentalAnomalyRepository
from app.schemas.anomalies import (
    AnomalyRecord,
    AnomalyResponse,
    MetricAnomalySummary,
    StoredAnomalyRecord,
    StoredAnomaliesResponse,
)



# ---------------------------------------------------------------------------
# Anomaly Detection Configuration & Constants — Single Source of Truth
# ---------------------------------------------------------------------------

DEFAULT_Z_SCORE_THRESHOLD: float = 2.0
MIN_OBSERVATIONS_FOR_ANOMALY: int = 3

# Supported anomaly metrics: key -> (unit, model_attribute_name, display_label)
ANOMALY_METRICS: Dict[str, Tuple[str, str, str]] = {
    "pm25": ("µg/m³", "pm25", "PM2.5"),
    "pm10": ("µg/m³", "pm10", "PM10"),
    "aqi": ("index", "aqi", "AQI"),
    "temperature": ("°C", "temperature", "Temperature"),
    "humidity": ("%", "humidity", "Humidity"),
}


def determine_severity(z_score: float) -> str:
    """
    Determines anomaly severity based on the absolute Z-score magnitude:
    - |z| >= 3.0: critical (extreme outlier, >3 standard deviations)
    - |z| >= 2.5: high (major outlier, 2.5 to 3.0 standard deviations)
    - |z| >= 2.0: medium (moderate outlier, 2.0 to 2.5 standard deviations)
    - |z| < 2.0: low (mild outlier, when lower custom threshold is applied)
    """
    abs_z = abs(z_score)
    if abs_z >= 3.0:
        return "critical"
    elif abs_z >= 2.5:
        return "high"
    elif abs_z >= 2.0:
        return "medium"
    return "low"


def _generate_anomaly_message(
    label: str,
    unit: str,
    observed: float,
    baseline: float,
    z_score: float,
    severity: str,
) -> str:
    """Constructs a descriptive human-readable anomaly summary message."""
    direction = "spike" if observed >= baseline else "drop"
    return (
        f"{label} {direction}: observed {observed} {unit} vs baseline mean "
        f"{baseline} {unit} (z-score: {z_score:+.2f}, severity: {severity})."
    )


class AnomalyDetectionService:
    """
    Statistical Anomaly Detection Service for environmental time-series data.
    Analyzes historical readings strictly from PostgreSQL — does NOT call external APIs.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = EnvironmentalReadingRepository(db)
        self.anomaly_repository = EnvironmentalAnomalyRepository(db)

    def detect_anomalies(
        self,
        location_name: str,
        metric: Optional[str] = None,
        limit: int = 50,
        threshold: float = DEFAULT_Z_SCORE_THRESHOLD,
    ) -> AnomalyResponse:
        """
        Detects statistical anomalies across recent historical environmental readings.

        Args:
            location_name: Name of the monitored location.
            metric: Optional specific metric to filter on (e.g., "pm25"). If None, all 5 target metrics are evaluated.
            limit: Maximum number of recent historical readings to analyze (clamped 1-100).
            threshold: Z-score cutoff threshold for anomaly classification (default: 2.0).

        Returns:
            AnomalyResponse containing detected anomalies, per-metric statistical summaries, and data counts.

        Raises:
            ValueError: If an unsupported metric key is provided or threshold <= 0.
        """
        if threshold <= 0:
            raise ValueError("Anomaly threshold must be a positive number greater than 0.")

        # Validate target metric if provided
        target_metric_keys: List[str]
        if metric is not None:
            metric_key = metric.strip().lower()
            if metric_key not in ANOMALY_METRICS:
                supported_str = ", ".join(sorted(ANOMALY_METRICS.keys()))
                raise ValueError(
                    f"Unsupported metric '{metric}'. Supported metrics: {supported_str}."
                )
            target_metric_keys = [metric_key]
        else:
            target_metric_keys = list(ANOMALY_METRICS.keys())

        # Retrieve recent observations from PostgreSQL
        safe_limit = max(1, min(limit, 100))
        readings: List[EnvironmentalReading] = self.repository.get_recent_readings(
            location_name, limit=safe_limit
        )

        total_readings = len(readings)

        # Handle zero historical records
        if total_readings == 0:
            return AnomalyResponse(
                location=location_name,
                has_data=False,
                reading_count=0,
                anomaly_count=0,
                threshold_z=round(threshold, 2),
                anomalies=[],
                metric_summaries={},
                message=f"No historical environmental data available for location '{location_name}'.",
            )

        # Handle insufficient historical data (< MIN_OBSERVATIONS_FOR_ANOMALY)
        if total_readings < MIN_OBSERVATIONS_FOR_ANOMALY:
            return AnomalyResponse(
                location=location_name,
                has_data=False,
                reading_count=total_readings,
                anomaly_count=0,
                threshold_z=round(threshold, 2),
                anomalies=[],
                metric_summaries={},
                message=(
                    f"Insufficient historical data for anomaly detection: {total_readings} reading(s) found "
                    f"(at least {MIN_OBSERVATIONS_FOR_ANOMALY} required)."
                ),
            )

        detected_anomalies: List[AnomalyRecord] = []
        metric_summaries: Dict[str, MetricAnomalySummary] = {}

        for m_key in target_metric_keys:
            unit, attr_name, label = ANOMALY_METRICS[m_key]

            # Extract non-null observations for this metric: List[(timestamp, value)]
            data_points: List[Tuple[datetime, float]] = []
            for r in readings:
                raw_val = getattr(r, attr_name, None)
                if raw_val is not None:
                    data_points.append((r.timestamp, float(raw_val)))

            sample_size = len(data_points)

            if sample_size < MIN_OBSERVATIONS_FOR_ANOMALY:
                metric_summaries[m_key] = MetricAnomalySummary(
                    metric=m_key,
                    unit=unit,
                    sample_size=sample_size,
                    mean=None,
                    std_dev=None,
                    anomalies_detected=0,
                )
                continue

            # Compute sample mean and sample standard deviation
            values = [val for _, val in data_points]
            mean_val = sum(values) / sample_size

            # Sample variance with Bessel's correction (N - 1)
            variance = sum((x - mean_val) ** 2 for x in values) / (sample_size - 1)
            std_dev = math.sqrt(variance)

            metric_anomalies_count = 0

            # If standard deviation is 0 (all values are identical), no anomalies can occur
            if std_dev > 0.0:
                for ts, val in data_points:
                    deviation = val - mean_val
                    z = deviation / std_dev

                    if abs(z) >= threshold:
                        severity = determine_severity(z)
                        msg = _generate_anomaly_message(
                            label=label,
                            unit=unit,
                            observed=round(val, 2),
                            baseline=round(mean_val, 2),
                            z_score=round(z, 2),
                            severity=severity,
                        )
                        record = AnomalyRecord(
                            metric=m_key,
                            unit=unit,
                            timestamp=ts,
                            observed_value=round(val, 2),
                            baseline=round(mean_val, 2),
                            deviation=round(deviation, 2),
                            z_score=round(z, 2),
                            severity=severity,
                            message=msg,
                        )
                        detected_anomalies.append(record)
                        metric_anomalies_count += 1

            metric_summaries[m_key] = MetricAnomalySummary(
                metric=m_key,
                unit=unit,
                sample_size=sample_size,
                mean=round(mean_val, 2),
                std_dev=round(std_dev, 2),
                anomalies_detected=metric_anomalies_count,
            )

        # Sort all detected anomalies chronologically newest first
        detected_anomalies.sort(key=lambda a: a.timestamp, reverse=True)

        return AnomalyResponse(
            location=location_name,
            has_data=True,
            reading_count=total_readings,
            anomaly_count=len(detected_anomalies),
            threshold_z=round(threshold, 2),
            anomalies=detected_anomalies,
            metric_summaries=metric_summaries,
            message=(
                f"Successfully analyzed {total_readings} historical readings. "
                f"Detected {len(detected_anomalies)} anomaly event(s) across "
                f"{len(metric_summaries)} evaluated metric(s)."
            ),
        )

    def detect_and_persist(
        self,
        location_name: str,
        country: str = "India",
        metric: Optional[str] = None,
        limit: int = 50,
        threshold: float = DEFAULT_Z_SCORE_THRESHOLD,
    ) -> int:
        """
        Executes statistical anomaly detection for recent readings of a location, and persists
        any detected anomalies into PostgreSQL, automatically skipping duplicates.
        
        Returns the number of newly created anomaly records.
        """
        detection_result = self.detect_anomalies(
            location_name=location_name,
            metric=metric,
            limit=limit,
            threshold=threshold,
        )

        if not detection_result.has_data or not detection_result.anomalies:
            return 0

        saved_count = self.anomaly_repository.save_anomalies(
            anomalies=detection_result.anomalies,
            location_name=location_name,
            country=country,
        )
        return saved_count

    def get_stored_anomalies(
        self,
        location_name: str,
        limit: int = 20,
        metric: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> StoredAnomaliesResponse:
        """
        Retrieves previously persisted anomaly records for a location directly from PostgreSQL.
        """
        safe_limit = max(1, min(limit, 100))
        records = self.anomaly_repository.get_recent_anomalies(
            location_name=location_name,
            limit=safe_limit,
            metric=metric,
            severity=severity,
        )

        stored_records = [
            StoredAnomalyRecord(
                id=r.id,
                location_name=r.location_name,
                country=r.country,
                metric=r.metric,
                unit=r.unit,
                timestamp=r.timestamp,
                observed_value=r.observed_value,
                baseline=r.baseline,
                deviation=r.deviation,
                z_score=r.z_score,
                severity=r.severity,
                message=r.message,
                created_at=r.created_at,
            )
            for r in records
        ]

        has_data = len(stored_records) > 0
        msg = (
            f"Found {len(stored_records)} stored anomaly event(s) for location '{location_name}'."
            if has_data
            else f"No stored anomalies found for location '{location_name}'."
        )

        return StoredAnomaliesResponse(
            location=location_name,
            has_data=has_data,
            count=len(stored_records),
            anomalies=stored_records,
            message=msg,
        )

