"""
backend/app/repositories/environmental_reading.py
--------------------------------------------------
Repository pattern encapsulation for EnvironmentalReading database operations.
Provides methods to create, query latest, query recent, and time-range query readings.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.environmental_reading import EnvironmentalReading
from app.services.data_collector import EnvironmentalRecord


class EnvironmentalReadingRepository:
    """
    Data Access Object / Repository for persisting and querying EnvironmentalReading models.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_by_location_and_timestamp(
        self, location_name: str, timestamp: datetime
    ) -> Optional[EnvironmentalReading]:
        """Retrieve an environmental reading by location name and exact timestamp."""
        return (
            self.db.query(EnvironmentalReading)
            .filter(
                EnvironmentalReading.location_name.ilike(location_name),
                EnvironmentalReading.timestamp == timestamp,
            )
            .first()
        )

    def exists_by_location_and_timestamp(
        self, location_name: str, timestamp: datetime
    ) -> bool:
        """Check if an environmental reading already exists for the given location and timestamp."""
        res = self.get_by_location_and_timestamp(location_name, timestamp)
        return isinstance(res, EnvironmentalReading)

    def create_from_record(
        self, record: EnvironmentalRecord, allow_duplicates: bool = False
    ) -> EnvironmentalReading:
        """
        Converts an EnvironmentalRecord into an EnvironmentalReading ORM object,
        persists it into PostgreSQL, commits the transaction, and returns the stored entity.

        Safeguard: If a reading for the exact same (location_name, timestamp) already exists
        and allow_duplicates is False, returns the existing record without creating a duplicate.
        Rolls back the transaction if database persistence fails.
        """
        if not allow_duplicates:
            try:
                existing = self.get_by_location_and_timestamp(
                    location_name=record.location.name,
                    timestamp=record.air_quality.timestamp,
                )
                if isinstance(existing, EnvironmentalReading):
                    return existing
            except Exception:
                pass

        reading = EnvironmentalReading(
            location_name=record.location.name,
            country=record.location.country,
            latitude=record.location.latitude,
            longitude=record.location.longitude,
            timestamp=record.air_quality.timestamp,
            pm25=record.air_quality.pm25,
            pm10=record.air_quality.pm10,
            no2=record.air_quality.no2,
            o3=record.air_quality.o3,
            co=record.air_quality.co,
            so2=record.air_quality.so2,
            aqi=record.air_quality.aqi,
            temperature=record.weather.temperature,
            humidity=record.weather.humidity,
            wind_speed=record.weather.wind_speed,
            pressure=record.weather.pressure,
        )

        try:
            self.db.add(reading)
            self.db.commit()
            self.db.refresh(reading)
            return reading
        except Exception:
            self.db.rollback()
            raise

    def get_by_id(self, reading_id: int) -> Optional[EnvironmentalReading]:
        """Query a single environmental reading by ID."""
        return (
            self.db.query(EnvironmentalReading)
            .filter(EnvironmentalReading.id == reading_id)
            .first()
        )

    def count(self) -> int:
        """Count total environmental readings stored in database."""
        return self.db.query(EnvironmentalReading).count()

    def get_latest_reading(self, location_name: str) -> Optional[EnvironmentalReading]:
        """
        Retrieves the newest stored EnvironmentalReading for a location.
        Ordered by timestamp DESC. Returns None if no stored reading exists.
        """
        return (
            self.db.query(EnvironmentalReading)
            .filter(EnvironmentalReading.location_name.ilike(location_name))
            .order_by(EnvironmentalReading.timestamp.desc())
            .first()
        )

    def get_recent_readings(
        self, location_name: str, limit: int = 20
    ) -> List[EnvironmentalReading]:
        """
        Retrieves recent historical observations for a location ordered newest first (timestamp DESC).
        The limit is clamped between 1 and 100.
        """
        safe_limit = max(1, min(limit, 100))
        return (
            self.db.query(EnvironmentalReading)
            .filter(EnvironmentalReading.location_name.ilike(location_name))
            .order_by(EnvironmentalReading.timestamp.desc())
            .limit(safe_limit)
            .all()
        )

    def get_readings_in_range(
        self,
        location_name: str,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        limit: int = 20,
    ) -> List[EnvironmentalReading]:
        """
        Retrieves historical observations within a timestamp range [start, end].
        Results are ordered by timestamp ASC (oldest -> newest).
        Uses the (location_name, timestamp) database index efficiently.
        """
        safe_limit = max(1, min(limit, 100))
        query = self.db.query(EnvironmentalReading).filter(
            EnvironmentalReading.location_name.ilike(location_name)
        )

        if start is not None:
            query = query.filter(EnvironmentalReading.timestamp >= start)
        if end is not None:
            query = query.filter(EnvironmentalReading.timestamp <= end)

        return query.order_by(EnvironmentalReading.timestamp.asc()).limit(safe_limit).all()
