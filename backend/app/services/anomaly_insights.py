"""
backend/app/services/anomaly_insights.py
-----------------------------------------
Service responsible for extracting intelligence and actionable insights
from persisted PostgreSQL environmental anomalies.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.repositories.environmental_anomaly import EnvironmentalAnomalyRepository
from app.schemas.anomalies import AnomalyInsightsResponse, StoredAnomalyRecord


# Severity ranking for determining the most severe anomaly event
SEVERITY_RANK: Dict[str, int] = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
}

# Display labels for environmental metrics
METRIC_LABELS: Dict[str, str] = {
    "pm25": "PM2.5",
    "pm10": "PM10",
    "aqi": "AQI",
    "temperature": "Temperature",
    "humidity": "Humidity",
}


def calculate_anomaly_trend(anomalies: List[EnvironmentalAnomaly]) -> str:
    """
    Calculates the temporal frequency trajectory of recent stored anomalies:
    - 'increasing': More anomalies occurred in the recent half of the time span.
    - 'decreasing': More anomalies occurred in the earlier half of the time span.
    - 'stable': Uniform distribution or <= 1 anomaly event.
    """
    if len(anomalies) <= 1:
        return "stable"

    timestamps = [a.timestamp for a in anomalies]
    min_t = min(timestamps)
    max_t = max(timestamps)

    if min_t == max_t:
        return "stable"

    # Compute temporal midpoint
    span = (max_t - min_t).total_seconds()
    midpoint_seconds = span / 2.0

    recent_count = sum(
        1 for a in anomalies if (a.timestamp - min_t).total_seconds() >= midpoint_seconds
    )
    prior_count = sum(
        1 for a in anomalies if (a.timestamp - min_t).total_seconds() < midpoint_seconds
    )

    if recent_count > prior_count:
        return "increasing"
    elif recent_count < prior_count:
        return "decreasing"
    return "stable"


def _to_stored_record(entity: Optional[EnvironmentalAnomaly]) -> Optional[StoredAnomalyRecord]:
    """Helper to convert EnvironmentalAnomaly ORM model to StoredAnomalyRecord schema."""
    if not entity:
        return None
    return StoredAnomalyRecord(
        id=entity.id,
        location_name=entity.location_name,
        country=entity.country,
        metric=entity.metric,
        unit=entity.unit,
        timestamp=entity.timestamp,
        observed_value=entity.observed_value,
        baseline=entity.baseline,
        deviation=entity.deviation,
        z_score=entity.z_score,
        severity=entity.severity,
        message=entity.message,
        created_at=entity.created_at,
    )


class AnomalyInsightsService:
    """
    Service analyzing stored environmental anomalies from PostgreSQL.
    Extracts metric frequencies, severity breakdowns, dominant anomaly drivers,
    severity peaks, temporal trajectories, and human-readable summaries.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = EnvironmentalAnomalyRepository(db)

    def get_location_insights(
        self, location_name: str, limit: int = 100
    ) -> AnomalyInsightsResponse:
        """
        Calculates comprehensive anomaly intelligence for a monitored location.

        Reads strictly from PostgreSQL — does NOT call OpenWeather API.
        Returns graceful empty-state response if no anomalies exist.
        """
        safe_limit = max(1, min(limit, 100))
        anomalies: List[EnvironmentalAnomaly] = self.repository.get_recent_anomalies(
            location_name=location_name, limit=safe_limit
        )

        total_anomalies = len(anomalies)

        # Handle empty state gracefully
        if total_anomalies == 0:
            return AnomalyInsightsResponse(
                location=location_name,
                has_anomalies=False,
                total_anomalies=0,
                frequency_by_metric={},
                frequency_by_severity={},
                most_frequently_anomalous_metric=None,
                most_severe_anomaly=None,
                most_recent_anomaly=None,
                trend="stable",
                summary=(
                    f"No environmental anomalies recorded for location '{location_name}'. "
                    f"Atmospheric conditions remain within expected baseline variations."
                ),
            )

        # 1. Frequency by metric
        freq_by_metric: Dict[str, int] = {}
        for a in anomalies:
            m = a.metric.lower()
            freq_by_metric[m] = freq_by_metric.get(m, 0) + 1

        # 2. Frequency by severity
        freq_by_severity: Dict[str, int] = {}
        for a in anomalies:
            s = a.severity.lower()
            freq_by_severity[s] = freq_by_severity.get(s, 0) + 1

        # 3. Most frequently anomalous metric
        most_freq_metric: str = max(
            freq_by_metric.keys(), key=lambda k: freq_by_metric[k]
        )
        most_freq_count = freq_by_metric[most_freq_metric]

        # 4. Most severe anomaly (rank by severity level -> absolute z-score -> timestamp)
        most_severe = max(
            anomalies,
            key=lambda a: (
                SEVERITY_RANK.get(a.severity.lower(), 0),
                abs(a.z_score),
                a.timestamp,
            ),
        )

        # 5. Most recent anomaly (latest by timestamp)
        most_recent = max(anomalies, key=lambda a: a.timestamp)

        # 6. Trend calculation
        trend = calculate_anomaly_trend(anomalies)

        # 7. Summary generation
        metric_label = METRIC_LABELS.get(most_freq_metric, most_freq_metric.upper())
        summary = (
            f"{location_name} has recorded {total_anomalies} environmental anomaly event(s). "
            f"The primary anomaly driver is {metric_label} ({most_freq_count} event(s)). "
            f"Recent anomaly trend is {trend}. "
            f"Peak anomaly: {most_severe.severity.upper()} {most_severe.metric.upper()} "
            f"(observed {most_severe.observed_value} {most_severe.unit} vs baseline {most_severe.baseline} {most_severe.unit}, "
            f"z-score: {most_severe.z_score:+.2f})."
        )

        return AnomalyInsightsResponse(
            location=location_name,
            has_anomalies=True,
            total_anomalies=total_anomalies,
            frequency_by_metric=freq_by_metric,
            frequency_by_severity=freq_by_severity,
            most_frequently_anomalous_metric=most_freq_metric,
            most_severe_anomaly=_to_stored_record(most_severe),
            most_recent_anomaly=_to_stored_record(most_recent),
            trend=trend,
            summary=summary,
        )
