"""
backend/app/schemas/aqi_insights.py
------------------------------------
Pydantic response schema for AQI risk classification and health insights.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class AQIInsightResponse(BaseModel):
    """Schema representing AQI risk classification and health recommendations."""

    location: str
    has_data: bool
    reading_id: Optional[int] = None
    timestamp: Optional[datetime] = None
    aqi: Optional[int] = None
    category: Optional[str] = None
    description: Optional[str] = None
    recommendation: Optional[str] = None
    message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
