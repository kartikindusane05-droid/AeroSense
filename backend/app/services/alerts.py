"""
backend/app/services/alerts.py
-------------------------------
Service for detecting concerning environmental conditions from the latest
PostgreSQL reading for a location.

Alert Thresholds:
─────────────────────────────────────────────────────────────────
Metric     │ Warning Threshold  │ Critical Threshold │ Unit
───────────┼────────────────────┼────────────────────┼─────────
PM2.5      │ > 25.0             │ > 75.0             │ µg/m³
PM10       │ > 50.0             │ > 150.0            │ µg/m³
AQI        │ >= 3               │ >= 4               │ index (1-5)
─────────────────────────────────────────────────────────────────

PM2.5 thresholds align with WHO Air Quality Guidelines 24-hour mean.
PM10 thresholds align with WHO 24-hour mean guidelines.
AQI thresholds follow the OpenWeather 1-5 scale (3=Moderate, 4=Poor, 5=Very Poor).
"""

from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.schemas.alerts import EnvironmentalAlert, AlertsResponse


# ---------------------------------------------------------------------------
# Alert threshold definitions — single source of truth
# ---------------------------------------------------------------------------

# Structure: metric_key -> (attribute_name, unit, warning_threshold, critical_threshold, label)
ALERT_THRESHOLDS: Dict[str, Tuple[str, str, float, float, str]] = {
    "pm25": (
        "pm25",
        "µg/m³",
        25.0,    # WARNING: Exceeds WHO 24-hr guideline (15 µg/m³); alert at moderate pollution level
        75.0,    # CRITICAL: Significantly exceeds WHO guideline; serious health risk
        "PM2.5",
    ),
    "pm10": (
        "pm10",
        "µg/m³",
        50.0,    # WARNING: Exceeds WHO 24-hr guideline (45 µg/m³)
        150.0,   # CRITICAL: Severely elevated coarse particulate matter
        "PM10",
    ),
    "aqi": (
        "aqi",
        "index",
        3.0,     # WARNING: AQI >= 3 (Moderate); sensitive groups affected
        4.0,     # CRITICAL: AQI >= 4 (Poor); general public health risk
        "AQI",
    ),
}


def _build_alert(
    metric_key: str,
    current_value: float,
    threshold: float,
    severity: str,
    label: str,
    unit: str,
) -> EnvironmentalAlert:
    """Construct a single EnvironmentalAlert from metric data."""
    return EnvironmentalAlert(
        severity=severity,
        metric=metric_key,
        current_value=round(current_value, 2),
        threshold=threshold,
        message=(
            f"{label} is {severity}: current value {round(current_value, 2)} {unit} "
            f"exceeds the {severity} threshold of {threshold} {unit}."
        ),
    )


def evaluate_alerts(
    pm25: Optional[float],
    pm10: Optional[float],
    aqi: Optional[float]
) -> List[EnvironmentalAlert]:
    """
    Evaluates raw metrics against the configured thresholds and returns a list of triggered alerts.
    Can be used with either database readings or live API data.
    """
    triggered_alerts: List[EnvironmentalAlert] = []

    metrics_map = {
        "pm25": pm25,
        "pm10": pm10,
        "aqi": aqi,
    }

    for metric_key, (attr_name, unit, warn_threshold, crit_threshold, label) in ALERT_THRESHOLDS.items():
        value = metrics_map.get(metric_key)
        if value is None:
            continue

        float_value = float(value)

        # Check critical first (higher severity wins)
        if float_value >= crit_threshold:
            triggered_alerts.append(
                _build_alert(metric_key, float_value, crit_threshold, "critical", label, unit)
            )
        elif float_value >= warn_threshold:
            triggered_alerts.append(
                _build_alert(metric_key, float_value, warn_threshold, "warning", label, unit)
            )

    return triggered_alerts


class AlertsService:
    """
    Detects environmental alerts from the latest stored PostgreSQL reading for a location.
    Reads strictly from PostgreSQL — does NOT call OpenWeather API.
    """

    def __init__(self, db: Session):
        self.db = db
        self.repository = EnvironmentalReadingRepository(db)

    def get_location_alerts(self, location_name: str) -> AlertsResponse:
        """
        Evaluates the newest stored EnvironmentalReading for the location and returns
        all triggered alerts.

        Returns an empty alerts list and has_data=False if no reading exists.
        """
        reading = self.repository.get_latest_reading(location_name)

        if not reading:
            return AlertsResponse(
                location=location_name,
                has_data=False,
                alert_count=0,
                alerts=[],
                message=f"No historical environmental reading found for location '{location_name}'.",
            )

        triggered_alerts = evaluate_alerts(
            pm25=float(reading.pm25) if reading.pm25 is not None else None,
            pm10=float(reading.pm10) if reading.pm10 is not None else None,
            aqi=reading.aqi,
        )

        return AlertsResponse(
            location=location_name,
            has_data=True,
            timestamp=reading.timestamp,
            alert_count=len(triggered_alerts),
            alerts=triggered_alerts,
        )
