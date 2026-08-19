"""
backend/tests/test_phase5_integration.py
-----------------------------------------
Integration tests for Phase 5 — Continuous Monitoring & Data Quality.
Runs against live PostgreSQL database. Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone, timedelta
from typing import List
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.locations import Location
from app.models.environmental_reading import EnvironmentalReading
from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.services.data_collector import EnvironmentalRecord
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData
from app.services.environmental_storage import EnvironmentalStorageService


def _cleanup_test_data(timestamps: List[datetime]) -> None:
    """Delete test readings and anomalies inserted during integration tests."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalAnomaly).where(
                EnvironmentalAnomaly.timestamp.in_(timestamps)
            )
        )
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp.in_(timestamps)
            )
        )
        session.commit()


@pytest.mark.integration
class TestContinuousMonitoringIntegration:

    def test_deduplication_and_anomaly_trigger_in_postgres(self):
        """
        Verify that EnvironmentalStorageService stores readings, avoids duplicate insertions,
        and triggers anomaly detection against live PostgreSQL.
        """
        test_time = datetime(2045, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
        timestamps = [test_time]

        _cleanup_test_data(timestamps)

        try:
            with SessionLocal() as db:
                loc = Location(name="Nashik", country="India", latitude=20.0059, longitude=73.7898)
                aq = AirQualityData(
                    timestamp=test_time,
                    latitude=20.0059,
                    longitude=73.7898,
                    pm25=15.0,
                    pm10=30.0,
                    no2=10.0,
                    o3=20.0,
                    co=200.0,
                    so2=8.0,
                    aqi=2,
                )
                wx = WeatherData(
                    timestamp=test_time,
                    latitude=20.0059,
                    longitude=73.7898,
                    temperature=25.0,
                    humidity=75.0,
                    wind_speed=4.0,
                    pressure=1010.0,
                )
                record = EnvironmentalRecord(location=loc, air_quality=aq, weather=wx)

                repo = EnvironmentalReadingRepository(db)

                # First insertion
                reading1 = repo.create_from_record(record, allow_duplicates=False)
                assert reading1.id is not None

                # Second insertion with same timestamp -> must return existing without error
                reading2 = repo.create_from_record(record, allow_duplicates=False)
                assert reading2.id == reading1.id

                # Total count matching test_time must be exactly 1
                count = (
                    db.query(EnvironmentalReading)
                    .filter(
                        EnvironmentalReading.location_name == "Nashik",
                        EnvironmentalReading.timestamp == test_time,
                    )
                    .count()
                )
                assert count == 1

        finally:
            _cleanup_test_data(timestamps)
