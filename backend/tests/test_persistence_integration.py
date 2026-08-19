"""
backend/tests/test_persistence_integration.py
-----------------------------------------------
Phase 3C integration test for real PostgreSQL persistence.
Marked with @pytest.mark.integration.
Tests round-trip insertion, querying, and cleanup.
"""

from datetime import datetime, timezone
import pytest

from app.database import SessionLocal, check_database_connection
from app.locations import Location
from app.models.environmental_reading import EnvironmentalReading
from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.services.air_quality import AirQualityData
from app.services.weather import WeatherData
from app.services.data_collector import EnvironmentalRecord


@pytest.mark.integration
def test_real_postgresql_persistence_roundtrip_and_cleanup():
    """
    Integration Test:
    1. Connects to local PostgreSQL aerosense database.
    2. Inserts a controlled test EnvironmentalRecord via EnvironmentalReadingRepository.
    3. Verifies the record is stored and readable.
    4. Deletes the test record to ensure zero database test pollution.
    """
    assert check_database_connection() is True, "PostgreSQL database is unreachable"

    db = SessionLocal()
    repo = EnvironmentalReadingRepository(db)

    test_timestamp = datetime(2026, 8, 13, 22, 0, 0, tzinfo=timezone.utc)
    test_record = EnvironmentalRecord(
        location=Location(
            name="TestIntegrationCity",
            country="TestCountry",
            latitude=15.0000,
            longitude=75.0000,
        ),
        air_quality=AirQualityData(
            timestamp=test_timestamp,
            latitude=15.0000,
            longitude=75.0000,
            pm25=9.9,
            pm10=19.9,
            no2=8.8,
            o3=28.8,
            co=150.0,
            so2=4.4,
            aqi=1,
        ),
        weather=WeatherData(
            timestamp=test_timestamp,
            latitude=15.0000,
            longitude=75.0000,
            temperature=22.0,
            humidity=65.0,
            wind_speed=3.5,
            pressure=1012.0,
        ),
    )

    created_id = None
    try:
        # Step 1: Create/insert record
        stored_reading = repo.create_from_record(test_record)
        assert stored_reading is not None
        assert stored_reading.id is not None
        created_id = stored_reading.id

        # Step 2: Query and verify record in DB
        queried = repo.get_by_id(created_id)
        assert queried is not None
        assert queried.location_name == "TestIntegrationCity"
        assert queried.country == "TestCountry"
        assert queried.latitude == 15.0000
        assert queried.longitude == 75.0000
        assert queried.pm25 == 9.9
        assert queried.aqi == 1
        assert queried.temperature == 22.0
        assert queried.timestamp.tzinfo is not None

    finally:
        # Step 3: Cleanup test record to avoid database pollution
        if created_id is not None:
            db.query(EnvironmentalReading).filter(
                EnvironmentalReading.id == created_id
            ).delete()
            db.commit()

            # Confirm cleanup
            cleanup_check = repo.get_by_id(created_id)
            assert cleanup_check is None, "Test record cleanup failed!"

        db.close()
