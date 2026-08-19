"""
backend/app/schemas/dashboard.py
----------------------------------
Pydantic response schemas for the Phase 3F-5 Environmental Dashboard Summary endpoint.

The DashboardSummaryResponse is a self-contained aggregate of:
  - LatestReadingSnapshot  : key metrics from the newest PostgreSQL reading
  - AQIInsightSnapshot     : AQI risk category and health recommendation
  - AlertSnapshot          : a single triggered alert (severity, metric, value, threshold)
  - HistoricalStatsSnapshot: aggregate averages and PM2.5 min/max across all stored readings
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class LatestReadingSnapshot(BaseModel):
    """Compact snapshot of key fields from the newest stored EnvironmentalReading."""

    reading_id: int
    timestamp: datetime
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    aqi: Optional[int] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class AQIInsightSnapshot(BaseModel):
    """Compact AQI risk classification derived from the latest reading."""

    aqi: int
    category: str               # "Good" | "Fair" | "Moderate" | "Poor" | "Very Poor"
    description: str
    recommendation: str

    model_config = ConfigDict(from_attributes=True)


class AlertSnapshot(BaseModel):
    """A single triggered environmental alert embedded in the dashboard response."""

    severity: str           # "warning" | "critical"
    metric: str             # "pm25" | "pm10" | "aqi"
    current_value: float
    threshold: float
    message: str

    model_config = ConfigDict(from_attributes=True)


class HistoricalStatsSnapshot(BaseModel):
    """Aggregate historical statistics from all PostgreSQL readings for a location."""

    reading_count: int
    avg_pm25: Optional[float] = None
    avg_pm10: Optional[float] = None
    avg_temperature: Optional[float] = None
    avg_humidity: Optional[float] = None
    min_pm25: Optional[float] = None
    max_pm25: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class DashboardSummaryResponse(BaseModel):
    """
    Full dashboard summary for a monitored location.

    All optional blocks are None when no historical reading exists (has_data=False).
    alerts is always an empty list when conditions are normal or when has_data=False.
    """

    location: str
    has_data: bool
    generated_at: datetime                              # UTC timestamp of when the response was built
    latest_reading: Optional[LatestReadingSnapshot] = None
    aqi_insight: Optional[AQIInsightSnapshot] = None
    alert_count: int = 0
    alerts: List[AlertSnapshot] = []
    historical_stats: Optional[HistoricalStatsSnapshot] = None
    message: Optional[str] = None                       # Present only when has_data=False

    model_config = ConfigDict(from_attributes=True)
