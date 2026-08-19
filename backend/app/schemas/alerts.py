"""
backend/app/schemas/alerts.py
------------------------------
Pydantic response schemas for environmental alert detection.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class EnvironmentalAlert(BaseModel):
    """Schema representing a single triggered environmental alert."""

    severity: str           # "warning" | "critical"
    metric: str             # e.g. "pm25", "pm10", "aqi"
    current_value: float    # Observed value from latest PostgreSQL reading
    threshold: float        # Threshold value that was crossed
    message: str            # Human-readable alert message

    model_config = ConfigDict(from_attributes=True)


class AlertsResponse(BaseModel):
    """Schema representing the full alerts response for a monitored location."""

    location: str
    has_data: bool
    timestamp: Optional[datetime] = None    # Timestamp of the latest reading evaluated
    alert_count: int
    alerts: List[EnvironmentalAlert]
    message: Optional[str] = None           # Present only when has_data=False

    model_config = ConfigDict(from_attributes=True)
