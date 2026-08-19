"""
backend/app/models/environmental_reading.py
--------------------------------------------
SQLAlchemy 2.x ORM model for historical environmental observations.
Represents one environmental record for a monitored location at a specific timestamp.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Integer,
    String,
    Float,
    DateTime,
    CheckConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EnvironmentalReading(Base):
    """
    SQLAlchemy ORM model representing historical environmental readings in PostgreSQL.
    Table: environmental_readings
    """

    __tablename__ = "environmental_readings"

    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Location Metadata
    location_name: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    # Observation Timestamp (Timezone-Aware UTC)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # Air Quality Pollutant Concentrations (µg/m³ or mg/m³ for CO)
    pm25: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pm10: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    no2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    o3: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    co: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    so2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # OpenWeather Air Quality Index (1 = Good, 5 = Very Poor)
    aqi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Meteorological / Weather Metrics
    temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    humidity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_speed: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pressure: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    __table_args__ = (
        # Latitude range check [-90, 90]
        CheckConstraint(
            "latitude >= -90 AND latitude <= 90",
            name="ck_environmental_readings_latitude",
        ),
        # Longitude range check [-180, 180]
        CheckConstraint(
            "longitude >= -180 AND longitude <= 180",
            name="ck_environmental_readings_longitude",
        ),
        # OpenWeather AQI index range check [1, 5] if present
        CheckConstraint(
            "aqi IS NULL OR (aqi >= 1 AND aqi <= 5)",
            name="ck_environmental_readings_aqi",
        ),
        # Non-negative pollutant checks
        CheckConstraint(
            "pm25 IS NULL OR pm25 >= 0", name="ck_environmental_readings_pm25"
        ),
        CheckConstraint(
            "pm10 IS NULL OR pm10 >= 0", name="ck_environmental_readings_pm10"
        ),
        CheckConstraint(
            "no2 IS NULL OR no2 >= 0", name="ck_environmental_readings_no2"
        ),
        CheckConstraint(
            "o3 IS NULL OR o3 >= 0", name="ck_environmental_readings_o3"
        ),
        CheckConstraint(
            "co IS NULL OR co >= 0", name="ck_environmental_readings_co"
        ),
        CheckConstraint(
            "so2 IS NULL OR so2 >= 0", name="ck_environmental_readings_so2"
        ),
        # Non-negative weather checks
        CheckConstraint(
            "humidity IS NULL OR (humidity >= 0 AND humidity <= 100)",
            name="ck_environmental_readings_humidity",
        ),
        CheckConstraint(
            "wind_speed IS NULL OR wind_speed >= 0",
            name="ck_environmental_readings_wind_speed",
        ),
        CheckConstraint(
            "pressure IS NULL OR pressure >= 0",
            name="ck_environmental_readings_pressure",
        ),
        # Mandatory composite index for time-series queries per location
        Index(
            "ix_environmental_readings_location_name_timestamp",
            "location_name",
            "timestamp",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<EnvironmentalReading(id={self.id}, location='{self.location_name}', "
            f"timestamp='{self.timestamp}', aqi={self.aqi})>"
        )
