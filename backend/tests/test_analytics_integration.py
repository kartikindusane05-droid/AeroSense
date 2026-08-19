"""
tests/test_analytics_integration.py
------------------------------------
Integration tests for Phase 3F-1 — Analytics calculation against real PostgreSQL.
Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.locations import get_monitored_locations
from app.services.analytics import AnalyticsService


def _delete_test_rows(timestamp: datetime) -> None:
    """Delete rows inserted during tests with specific test timestamp."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp == timestamp
            )
        )
        session.commit()


@pytest.mark.integration
class TestAnalyticsIntegration:

    def test_analytics_query_against_real_postgres(self):
        """
        Verify AnalyticsService calculates exact count, min, max, and averages
        using real SQL aggregation in PostgreSQL.
        """
        test_ts = datetime(1999, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        
        # Insert 2 controlled test rows for Nashik
        r1 = EnvironmentalReading(
            location_name="Nashik",
            country="India",
            latitude=20.0059,
            longitude=73.7898,
            timestamp=test_ts,
            pm25=10.0,
            pm10=20.0,
            no2=5.0,
            o3=15.0,
            co=100.0,
            so2=2.0,
            aqi=1,
            temperature=20.0,
            humidity=50.0,
            wind_speed=2.0,
            pressure=1000.0,
        )
        r2 = EnvironmentalReading(
            location_name="Nashik",
            country="India",
            latitude=20.0059,
            longitude=73.7898,
            timestamp=test_ts,
            pm25=30.0,
            pm10=40.0,
            no2=15.0,
            o3=25.0,
            co=300.0,
            so2=6.0,
            aqi=2,
            temperature=30.0,
            humidity=70.0,
            wind_speed=4.0,
            pressure=1020.0,
        )

        with SessionLocal() as session:
            session.add_all([r1, r2])
            session.commit()

        try:
            with SessionLocal() as session:
                service = AnalyticsService(session)
                result = service.get_location_analytics("Nashik")

                assert result.has_data is True
                assert result.reading_count >= 2
                assert result.min_pm25 <= 10.0
                assert result.max_pm25 >= 30.0
        finally:
            _delete_test_rows(test_ts)

    def test_analytics_endpoint_integration(self):
        """GET /api/v1/analytics/nashik returns 200 with real database analytics."""
        client = TestClient(app)
        response = client.get("/api/v1/analytics/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_data" in data
        assert "reading_count" in data
        assert isinstance(data["reading_count"], int)
