"""
tests/test_aqi_insights_integration.py
----------------------------------------
Integration tests for Phase 3F-3 — AQI Insights & Risk Classification against real PostgreSQL.
Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.services.aqi_insights import AQIInsightsService


def _delete_test_rows(timestamp: datetime) -> None:
    """Delete test rows by timestamp."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp == timestamp
            )
        )
        session.commit()


@pytest.mark.integration
class TestAQIInsightsIntegration:

    def test_insights_all_aqi_levels_1_to_5(self):
        """
        Verify AQI Insights mapping for AQI values 1 through 5 against real PostgreSQL queries.
        """
        test_ts = datetime(2035, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

        # Map of AQI value -> Expected category
        expected_categories = {
            1: "Good",
            2: "Fair",
            3: "Moderate",
            4: "Poor",
            5: "Very Poor",
        }

        for aqi_val, expected_cat in expected_categories.items():
            reading = EnvironmentalReading(
                location_name="Nashik",
                country="India",
                latitude=20.0059,
                longitude=73.7898,
                timestamp=test_ts,
                aqi=aqi_val,
                pm25=10.0 * aqi_val,
            )
            with SessionLocal() as session:
                session.add(reading)
                session.commit()

            try:
                with SessionLocal() as session:
                    service = AQIInsightsService(session)
                    result = service.get_latest_insights("Nashik")

                    assert result.has_data is True
                    assert result.aqi == aqi_val
                    assert result.category == expected_cat
                    assert result.description is not None
                    assert result.recommendation is not None
            finally:
                _delete_test_rows(test_ts)

    def test_insights_endpoint_integration(self):
        """GET /api/v1/insights/nashik returns 200 with real database insights."""
        client = TestClient(app)
        response = client.get("/api/v1/insights/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_data" in data
        if data["has_data"]:
            assert data["category"] in ["Good", "Fair", "Moderate", "Poor", "Very Poor"]
            assert data["description"] is not None
            assert data["recommendation"] is not None
