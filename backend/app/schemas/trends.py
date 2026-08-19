"""
backend/app/schemas/trends.py
------------------------------
Pydantic response schemas for time-series environmental trend queries.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class TrendDataPoint(BaseModel):
    """Schema representing a single timestamped metric observation."""

    timestamp: datetime
    value: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class TrendResponse(BaseModel):
    """Schema representing time-series trend response for a location and metric."""

    location: str
    metric: str
    unit: str
    count: int
    data_points: List[TrendDataPoint]

    model_config = ConfigDict(from_attributes=True)
