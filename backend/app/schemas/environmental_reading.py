"""
backend/app/schemas/environmental_reading.py
----------------------------------------------
Pydantic schemas for database serialization and API responses.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class EnvironmentalReadingResponse(BaseModel):
    """Schema representing stored EnvironmentalReading record in API responses."""

    id: int
    location_name: str
    country: str
    latitude: float
    longitude: float
    timestamp: datetime
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    no2: Optional[float] = None
    o3: Optional[float] = None
    co: Optional[float] = None
    so2: Optional[float] = None
    aqi: Optional[int] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None
    pressure: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class CollectionResponse(BaseModel):
    """Schema for successful environmental data collection & persistence endpoint."""

    message: str
    reading: EnvironmentalReadingResponse


class HistoricalReadingsResponse(BaseModel):
    """Schema for historical environmental readings queries."""

    location: str
    count: int
    readings: List[EnvironmentalReadingResponse]


class LatestReadingResponse(BaseModel):
    """Schema for latest environmental reading response."""

    location: str
    reading: EnvironmentalReadingResponse
