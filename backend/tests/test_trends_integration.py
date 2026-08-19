"""
tests/test_trends_integration.py
---------------------------------
Integration tests for Phase 3F-2 — Time-Series Trends query against real PostgreSQL.
Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone, timedelta
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.services.trends import TrendsService


def _delete_test_rows(timestamp1: datetime, timestamp2: datetime) -> None:
    """Delete rows inserted during tests with specific test timestamps."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp.in_([timestamp1, timestamp2])
            )
        )
        session.commit()


@pytest.mark.integration
class TestTrendsIntegration:

    def test_trends_query_against_real_postgres(self):
        """
        Verify TrendsService retrieves column-selective data in chronological order
        (oldest -> newest) from real PostgreSQL.
        """
        t1 = datetime(2030, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
        t2 = datetime(2030, 1, 1, 11, 0, 0, tzinfo=timezone.utc)

        r1 = EnvironmentalReading(
            location_name="Nashik", country="India", latitude=20.0059, longitude=73.7898,
            timestamp=t1, pm25=12.0, pm10=22.0, no2=5.0, o3=15.0, co=100.0, so2=2.0, aqi=1,
            temperature=22.0, humidity=55.0, wind_speed=3.0, pressure=1008.0,
        )
        r2 = EnvironmentalReading(
            location_name="Nashik", country="India", latitude=20.0059, longitude=73.7898,
            timestamp=t2, pm25=24.0, pm10=44.0, no2=10.0, o3=25.0, co=200.0, so2=4.0, aqi=2,
            temperature=24.0, humidity=65.0, wind_speed=4.0, pressure=1010.0,
        )

        with SessionLocal() as session:
            session.add_all([r1, r2])
            session.commit()

        try:
            with SessionLocal() as session:
                service = TrendsService(session)
                result = service.get_location_trends(
                    location_name="Nashik", metric="pm25", start=t1, end=t2
                )

                assert result.location == "Nashik"
                assert result.metric == "pm25"
                assert result.unit == "µg/m³"
                assert result.count == 2
                assert result.data_points[0].timestamp == t1
                assert result.data_points[0].value == 12.0
                assert result.data_points[1].timestamp == t2
                assert result.data_points[1].value == 24.0
        finally:
            _delete_test_rows(t1, t2)

    def test_trends_endpoint_integration(self):
        """GET /api/v1/trends/nashik?metric=pm25 returns 200 with real database trends."""
        client = TestClient(app)
        response = client.get("/api/v1/trends/nashik?metric=pm25&limit=10")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["metric"] == "pm25"
        assert "unit" in data
        assert "data_points" in data
        assert isinstance(data["data_points"], list)

        # Confirm chronological ordering if >1 point
        if len(data["data_points"]) > 1:
            timestamps = [dp["timestamp"] for dp in data["data_points"]]
            assert timestamps == sorted(timestamps)
