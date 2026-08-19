"""
backend/app/schemas/analytics.py
---------------------------------
Pydantic response schema for location environmental analytics.
"""

from typing import Optional
from pydantic import BaseModel, ConfigDict


class LocationAnalyticsResponse(BaseModel):
    """Schema representing calculated environmental analytics for a location."""

    location: str
    has_data: bool
    reading_count: int
    avg_pm25: Optional[float] = None
    avg_pm10: Optional[float] = None
    avg_no2: Optional[float] = None
    avg_o3: Optional[float] = None
    avg_co: Optional[float] = None
    avg_so2: Optional[float] = None
    avg_temperature: Optional[float] = None
    avg_humidity: Optional[float] = None
    avg_wind_speed: Optional[float] = None
    avg_pressure: Optional[float] = None
    min_pm25: Optional[float] = None
    max_pm25: Optional[float] = None
    message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
