"""
backend/tests/test_history_integration.py
-------------------------------------------
Phase 3D integration tests for historical data retrieval from PostgreSQL.
Marked with @pytest.mark.integration.
Tests insertion, querying latest/recent/range endpoints, and automatic cleanup.
"""

from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal, check_database_connection
from app.models.environmental_reading import EnvironmentalReading

client = TestClient(app)


@pytest.mark.integration
def test_history_postgresql_integration_and_cleanup():
    """
    Integration Test:
    1. Inserts 3 controlled test EnvironmentalReading records into PostgreSQL for a test location ('Mumbai').
    2. Verifies GET /api/v1/history/mumbai returns recent readings ordered newest first (timestamp DESC).
    3. Verifies GET /api/v1/history/mumbai/latest returns the single newest record.
    4. Verifies GET /api/v1/history/mumbai with start/end parameters returns range ordered oldest first (timestamp ASC).
    5. Cleans up all test records from PostgreSQL afterward.
    """
    assert check_database_connection() is True, "PostgreSQL is not reachable"

    db = SessionLocal()
    inserted_ids = []

    base_time = datetime.now(timezone.utc) + timedelta(days=100)
    t1 = base_time
    t2 = base_time + timedelta(hours=1)
    t3 = base_time + timedelta(hours=2)

    try:
        # Step 1: Insert 3 controlled test records
        r1 = EnvironmentalReading(
            location_name="Mumbai", country="India", latitude=19.0760, longitude=72.8777,
            timestamp=t1, pm25=10.0, pm10=20.0, no2=5.0, o3=15.0, co=100.0, so2=2.0, aqi=1,
            temperature=28.0, humidity=80.0, wind_speed=3.0, pressure=1010.0,
        )
        r2 = EnvironmentalReading(
            location_name="Mumbai", country="India", latitude=19.0760, longitude=72.8777,
            timestamp=t2, pm25=20.0, pm10=40.0, no2=10.0, o3=25.0, co=200.0, so2=4.0, aqi=2,
            temperature=29.0, humidity=75.0, wind_speed=4.0, pressure=1009.0,
        )
        r3 = EnvironmentalReading(
            location_name="Mumbai", country="India", latitude=19.0760, longitude=72.8777,
            timestamp=t3, pm25=30.0, pm10=60.0, no2=15.0, o3=35.0, co=300.0, so2=6.0, aqi=3,
            temperature=30.0, humidity=70.0, wind_speed=5.0, pressure=1008.0,
        )

        db.add_all([r1, r2, r3])
        db.commit()

        inserted_ids = [r1.id, r2.id, r3.id]
        assert len(inserted_ids) == 3

        # Step 2: Test GET /api/v1/history/mumbai (Recent, newest first)
        resp_recent = client.get("/api/v1/history/mumbai?limit=2")
        assert resp_recent.status_code == 200
        data_recent = resp_recent.json()
        assert data_recent["location"] == "Mumbai"
        assert data_recent["count"] == 2
        # Newest first
        assert data_recent["readings"][0]["id"] == r3.id
        assert data_recent["readings"][1]["id"] == r2.id

        # Step 3: Test GET /api/v1/history/mumbai/latest
        resp_latest = client.get("/api/v1/history/mumbai/latest")
        assert resp_latest.status_code == 200
        data_latest = resp_latest.json()
        assert data_latest["location"] == "Mumbai"
        assert data_latest["reading"]["id"] == r3.id
        assert data_latest["reading"]["aqi"] == 3

        # Step 4: Test GET /api/v1/history/mumbai with start/end range (oldest first, timestamp ASC)
        from urllib.parse import quote
        start_iso = quote((base_time - timedelta(minutes=10)).isoformat())
        end_iso = quote((t3 + timedelta(minutes=10)).isoformat())
        resp_range = client.get(f"/api/v1/history/mumbai?start={start_iso}&end={end_iso}")

        assert resp_range.status_code == 200
        data_range = resp_range.json()
        assert data_range["count"] >= 3
        # Range results are sorted ASC (r1 before r2 before r3)
        mumbai_ids_in_range = [r["id"] for r in data_range["readings"] if r["id"] in inserted_ids]
        assert mumbai_ids_in_range == [r1.id, r2.id, r3.id]

    finally:
        # Step 5: Cleanup test records
        if inserted_ids:
            db.query(EnvironmentalReading).filter(
                EnvironmentalReading.id.in_(inserted_ids)
            ).delete(synchronize_session=False)
            db.commit()

        db.close()
