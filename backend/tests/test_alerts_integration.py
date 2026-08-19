"""
tests/test_alerts_integration.py
----------------------------------
Integration tests for Phase 3F-4 — Environmental Alerts against real PostgreSQL.
Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.services.alerts import AlertsService, ALERT_THRESHOLDS


def _insert_reading(pm25: float, pm10: float, aqi: int, timestamp: datetime) -> int:
    """Insert a controlled test reading and return its ID."""
    reading = EnvironmentalReading(
        location_name="Nashik",
        country="India",
        latitude=20.0059,
        longitude=73.7898,
        timestamp=timestamp,
        pm25=pm25,
        pm10=pm10,
        aqi=aqi,
    )
    with SessionLocal() as session:
        session.add(reading)
        session.commit()
        session.refresh(reading)
        return reading.id


def _delete_reading(reading_id: int) -> None:
    """Delete a test reading by ID."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(EnvironmentalReading.id == reading_id)
        )
        session.commit()


@pytest.mark.integration
class TestAlertsIntegration:

    def test_no_alerts_for_clean_reading(self):
        """AlertsService returns no alerts when all metrics are below thresholds."""
        ts = datetime(2036, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
        reading_id = _insert_reading(pm25=5.0, pm10=10.0, aqi=1, timestamp=ts)

        try:
            with SessionLocal() as session:
                service = AlertsService(session)
                result = service.get_location_alerts("Nashik")

                assert result.has_data is True
                # The latest reading in the DB should be the one we just inserted
                # (future timestamp guarantees it is newest)
                assert result.alert_count == 0
                assert result.alerts == []
        finally:
            _delete_reading(reading_id)

    def test_critical_pm25_alert_from_real_postgres(self):
        """AlertsService triggers a critical PM2.5 alert from a real PostgreSQL reading."""
        ts = datetime(2036, 1, 2, 10, 0, 0, tzinfo=timezone.utc)
        reading_id = _insert_reading(pm25=90.0, pm10=10.0, aqi=1, timestamp=ts)

        try:
            with SessionLocal() as session:
                service = AlertsService(session)
                result = service.get_location_alerts("Nashik")

                assert result.has_data is True
                pm25_alerts = [a for a in result.alerts if a.metric == "pm25"]
                assert len(pm25_alerts) == 1
                assert pm25_alerts[0].severity == "critical"
                assert pm25_alerts[0].current_value == 90.0
        finally:
            _delete_reading(reading_id)

    def test_alerts_endpoint_integration(self):
        """GET /api/v1/alerts/nashik returns 200 with valid AlertsResponse schema."""
        client = TestClient(app)
        response = client.get("/api/v1/alerts/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_data" in data
        assert "alert_count" in data
        assert isinstance(data["alerts"], list)
        if data["alerts"]:
            for alert in data["alerts"]:
                assert alert["severity"] in ("warning", "critical")
                assert "metric" in alert
                assert "current_value" in alert
                assert "threshold" in alert
                assert "message" in alert
