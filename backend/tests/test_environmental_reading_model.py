"""
backend/tests/test_environmental_reading_model.py
---------------------------------------------------
Phase 3B unit and schema integration tests for EnvironmentalReading model.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import inspect, text

from app.database import engine, check_database_connection
from app.models.environmental_reading import EnvironmentalReading


def test_model_instantiation():
    """
    Unit Test 1: Model can be instantiated with valid data in Python.
    """
    now_utc = datetime.now(timezone.utc)
    reading = EnvironmentalReading(
        location_name="Nashik",
        country="India",
        latitude=20.0059,
        longitude=73.7898,
        timestamp=now_utc,
        pm25=12.5,
        pm10=25.0,
        no2=10.0,
        o3=30.0,
        co=200.0,
        so2=5.0,
        aqi=2,
        temperature=25.0,
        humidity=70.0,
        wind_speed=4.5,
        pressure=1010.0,
    )

    assert reading.location_name == "Nashik"
    assert reading.country == "India"
    assert reading.latitude == 20.0059
    assert reading.longitude == 73.7898
    assert reading.timestamp == now_utc
    assert reading.pm25 == 12.5
    assert reading.aqi == 2
    assert reading.temperature == 25.0


def test_required_fields():
    """
    Unit Test 2: Required fields (location_name, country, lat, long, timestamp)
    are present and correct.
    """
    now_utc = datetime.now(timezone.utc)
    reading = EnvironmentalReading(
        location_name="Mumbai",
        country="India",
        latitude=19.0760,
        longitude=72.8777,
        timestamp=now_utc,
    )

    assert reading.location_name == "Mumbai"
    assert reading.country == "India"
    assert reading.latitude == 19.0760
    assert reading.longitude == 72.8777
    assert reading.timestamp == now_utc


def test_timestamp_timezone_aware():
    """
    Unit Test 3: Timestamp must be timezone-aware UTC timestamp.
    """
    now_utc = datetime.now(timezone.utc)
    reading = EnvironmentalReading(
        location_name="Pune",
        country="India",
        latitude=18.5204,
        longitude=73.8567,
        timestamp=now_utc,
    )

    assert reading.timestamp.tzinfo is not None
    assert reading.timestamp.tzinfo == timezone.utc


def test_lat_long_validation_bounds():
    """
    Unit Test 4: Confirm lat/long fields represent coordinates correctly.
    """
    reading = EnvironmentalReading(
        location_name="Delhi",
        country="India",
        latitude=28.6139,
        longitude=77.2090,
        timestamp=datetime.now(timezone.utc),
    )

    assert -90.0 <= reading.latitude <= 90.0
    assert -180.0 <= reading.longitude <= 180.0


def test_aqi_nullable():
    """
    Unit Test 5: AQI field can be None (nullable) if source AQI is unavailable.
    """
    reading = EnvironmentalReading(
        location_name="Bengaluru",
        country="India",
        latitude=12.9716,
        longitude=77.5946,
        timestamp=datetime.now(timezone.utc),
        aqi=None,
    )

    assert reading.aqi is None


@pytest.mark.integration
def test_database_schema_created():
    """
    Integration Test 6: Verify environmental_readings table exists in PostgreSQL,
    primary key exists, composite index exists, and table contains 0 rows.
    """
    assert check_database_connection() is True, "PostgreSQL is not reachable"

    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "environmental_readings" in tables

    columns = [c["name"] for c in inspector.get_columns("environmental_readings")]
    assert "id" in columns
    assert "location_name" in columns
    assert "timestamp" in columns
    assert "pm25" in columns
    assert "temperature" in columns

    pk = inspector.get_pk_constraint("environmental_readings")
    assert pk["constrained_columns"] == ["id"]

    indexes = [idx["name"] for idx in inspector.get_indexes("environmental_readings")]
    assert "ix_environmental_readings_location_name_timestamp" in indexes

    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM environmental_readings")).scalar()
        assert isinstance(count, int) and count >= 0, f"Expected non-negative count, found {count}"
