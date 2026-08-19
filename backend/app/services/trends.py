"""
backend/app/services/trends.py
-------------------------------
Service for retrieving historical time-series environmental trend observations
from PostgreSQL.
"""

from datetime import datetime
from typing import Dict, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.environmental_reading import EnvironmentalReading
from app.schemas.trends import TrendDataPoint, TrendResponse


# Supported metrics mapping metric key -> (unit display string, model attribute name)
SUPPORTED_METRICS: Dict[str, Tuple[str, str]] = {
    "pm25": ("µg/m³", "pm25"),
    "pm10": ("µg/m³", "pm10"),
    "no2": ("µg/m³", "no2"),
    "o3": ("µg/m³", "o3"),
    "co": ("µg/m³", "co"),
    "so2": ("µg/m³", "so2"),
    "aqi": ("index", "aqi"),
    "temperature": ("°C", "temperature"),
    "humidity": ("%", "humidity"),
    "wind_speed": ("m/s", "wind_speed"),
    "pressure": ("hPa", "pressure"),
}


class TrendsService:
    """
    Service responsible for querying historical time-series trend observations.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_location_trends(
        self,
        location_name: str,
        metric: str,
        limit: int = 50,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> TrendResponse:
        """
        Retrieves timestamped observations for a specific metric ordered chronologically (oldest -> newest).

        Executes an efficient column-selective query selecting only timestamp and the target metric column.
        Does NOT call OpenWeather API or load unneeded columns.

        Raises ValueError if metric is not supported.
        """
        metric_key = metric.strip().lower()
        if metric_key not in SUPPORTED_METRICS:
            supported_str = ", ".join(sorted(SUPPORTED_METRICS.keys()))
            raise ValueError(
                f"Unsupported metric '{metric}'. Supported metrics: {supported_str}."
            )

        unit, attr_name = SUPPORTED_METRICS[metric_key]
        col_attr = getattr(EnvironmentalReading, attr_name)

        safe_limit = max(1, min(limit, 100))

        stmt = (
            select(EnvironmentalReading.timestamp, col_attr.label("value"))
            .where(func.lower(EnvironmentalReading.location_name) == func.lower(location_name))
        )

        if start is not None:
            stmt = stmt.where(EnvironmentalReading.timestamp >= start)
        if end is not None:
            stmt = stmt.where(EnvironmentalReading.timestamp <= end)

        stmt = stmt.order_by(EnvironmentalReading.timestamp.asc()).limit(safe_limit)

        rows = self.db.execute(stmt).all()

        data_points = [
            TrendDataPoint(
                timestamp=row.timestamp,
                value=float(row.value) if row.value is not None else None,
            )
            for row in rows
        ]

        return TrendResponse(
            location=location_name,
            metric=metric_key,
            unit=unit,
            count=len(data_points),
            data_points=data_points,
        )
