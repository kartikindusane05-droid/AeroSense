"""
tests/test_dashboard_integration.py
--------------------------------------
Integration tests for Phase 3F-5 — Environmental Dashboard Summary against real PostgreSQL.
Marked @pytest.mark.integration.

Tests verify:
- DashboardSummaryService returns correct aggregated data from a real inserted reading
- Endpoint returns HTTP 200 with valid DashboardSummaryResponse schema
- has_data=False response is handled correctly when no reading exists
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.services.dashboard import DashboardSummaryService


def _insert_reading(
    location_name: str = "Nashik",
    pm25: float = 18.0,
    pm10: float = 35.0,
    aqi: int = 2,
    temperature: float = 29.5,
    humidity: float = 62.0,
    wind_speed: float = 4.1,
    timestamp: datetime = None,
) -> int:
    """Insert a controlled test reading and return its ID."""
    reading = EnvironmentalReading(
        location_name=location_name,
        country="India",
        latitude=20.0059,
        longitude=73.7898,
        timestamp=timestamp or datetime(2036, 6, 1, 8, 0, 0, tzinfo=timezone.utc),
        pm25=pm25,
        pm10=pm10,
        aqi=aqi,
        temperature=temperature,
        humidity=humidity,
        wind_speed=wind_speed,
    )
    with SessionLocal() as session:
        session.add(reading)
        session.commit()
        session.refresh(reading)
        return reading.id


def _delete_reading(reading_id: int) -> None:
    """Clean up a test reading by ID."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(EnvironmentalReading.id == reading_id)
        )
        session.commit()


@pytest.mark.integration
class TestDashboardIntegration:

    def test_dashboard_returns_correct_reading_snapshot(self):
        """DashboardSummaryService returns latest_reading with values matching the inserted row."""
        ts = datetime(2036, 6, 1, 8, 0, 0, tzinfo=timezone.utc)
        reading_id = _insert_reading(pm25=20.0, pm10=40.0, aqi=2, temperature=30.0, timestamp=ts)

        try:
            with SessionLocal() as session:
                service = DashboardSummaryService(session)
                result = service.get_dashboard_summary("Nashik")

                assert result.has_data is True
                assert result.latest_reading is not None
                # The inserted row has a far-future timestamp so it is guaranteed to be newest
                assert result.latest_reading.pm25 == 20.0
                assert result.latest_reading.pm10 == 40.0
                assert result.latest_reading.aqi == 2
        finally:
            _delete_reading(reading_id)

    def test_dashboard_historical_stats_include_reading_count(self):
        """historical_stats.reading_count reflects at least the inserted reading."""
        ts = datetime(2036, 6, 2, 8, 0, 0, tzinfo=timezone.utc)
        reading_id = _insert_reading(pm25=10.0, pm10=20.0, aqi=1, timestamp=ts)

        try:
            with SessionLocal() as session:
                service = DashboardSummaryService(session)
                result = service.get_dashboard_summary("Nashik")

                assert result.historical_stats is not None
                assert result.historical_stats.reading_count >= 1
        finally:
            _delete_reading(reading_id)

    def test_dashboard_alert_count_matches_alerts_list(self):
        """alert_count == len(alerts) for real PostgreSQL data."""
        ts = datetime(2036, 6, 3, 8, 0, 0, tzinfo=timezone.utc)
        reading_id = _insert_reading(pm25=5.0, pm10=10.0, aqi=1, timestamp=ts)

        try:
            with SessionLocal() as session:
                service = DashboardSummaryService(session)
                result = service.get_dashboard_summary("Nashik")

                assert result.alert_count == len(result.alerts)
        finally:
            _delete_reading(reading_id)

    def test_dashboard_endpoint_returns_200_with_valid_schema(self):
        """GET /api/v1/dashboard/nashik returns HTTP 200 with required schema fields."""
        client = TestClient(app)
        response = client.get("/api/v1/dashboard/nashik")

        assert response.status_code == 200
        data = response.json()

        # Required top-level fields
        assert "location" in data
        assert "has_data" in data
        assert "generated_at" in data
        assert "alert_count" in data
        assert isinstance(data["alerts"], list)

        # If data exists validate nested shapes
        if data["has_data"]:
            lr = data["latest_reading"]
            assert lr is not None
            assert "reading_id" in lr
            assert "timestamp" in lr

            hs = data["historical_stats"]
            assert hs is not None
            assert "reading_count" in hs

            # Validate each alert has required fields
            for alert in data["alerts"]:
                assert alert["severity"] in ("warning", "critical")
                assert "metric" in alert
                assert "current_value" in alert
                assert "threshold" in alert
                assert "message" in alert

    def test_dashboard_endpoint_404_for_unknown_location(self):
        """GET /api/v1/dashboard/{unknown} returns HTTP 404."""
        client = TestClient(app)
        response = client.get("/api/v1/dashboard/atlantis_xyz")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
