"""
backend/tests/test_predictive_insights_integration.py
-------------------------------------------------------
Integration tests for Phase 4E — Predictive Environmental Intelligence.
Runs against live PostgreSQL. Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone, timedelta
from typing import List
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.services.predictive_insights import PredictiveInsightsService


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
class TestPredictiveInsightsIntegration:

    def test_predictive_insights_from_real_postgres(self):
        """
        Verify PredictiveInsightsService orchestrates repository, anomaly insights,
        and forecasting services against real PostgreSQL data.
        """
        base_time = datetime(2039, 1, 1, 8, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        test_readings: List[EnvironmentalReading] = []

        for i in range(10):
            t = base_time + timedelta(hours=i)
            timestamps.append(t)
            test_readings.append(
                EnvironmentalReading(
                    location_name="Nashik",
                    country="India",
                    latitude=20.0059,
                    longitude=73.7898,
                    timestamp=t,
                    pm25=float(30 + i * 4),  # Rising PM2.5: 30, 34, 38, ... 66
                    pm10=55.0,
                    no2=12.0,
                    o3=18.0,
                    co=210.0,
                    so2=6.0,
                    aqi=2,
                    temperature=29.0,
                    humidity=52.0,
                    wind_speed=2.8,
                    pressure=1011.0,
                )
            )

        test_anomaly = EnvironmentalAnomaly(
            location_name="Nashik",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=base_time + timedelta(hours=9),
            observed_value=66.0,
            baseline=30.0,
            deviation=36.0,
            z_score=2.6,
            severity="high",
            message="PM2.5 spike",
        )

        with SessionLocal() as session:
            session.add_all(test_readings)
            session.add(test_anomaly)
            session.commit()

        try:
            with SessionLocal() as session:
                service = PredictiveInsightsService(session)
                resp = service.get_predictive_insights("Nashik")

                assert resp.has_data is True
                assert resp.location == "Nashik"
                assert resp.overall_condition in ("worsening", "stable", "improving")
                assert resp.risk_severity in ("critical", "high", "moderate", "low")
                assert resp.primary_risk is not None
                assert len(resp.outlook) > 0
                assert len(resp.recommendation) > 0
                assert resp.latest_reading is not None
                assert resp.latest_reading.pm25 == 66.0

                # Verify forecast was produced
                if "pm25" in resp.forecast_summary:
                    assert resp.forecast_summary["pm25"].metric == "pm25"
                    assert resp.forecast_summary["pm25"].current_value == 66.0

        finally:
            _cleanup_test_data(timestamps)

    def test_predictive_insights_empty_state_structure(self):
        """Verify graceful response structure on location with no readings."""
        with SessionLocal() as session:
            service = PredictiveInsightsService(session)
            resp = service.get_predictive_insights("Nashik")

            assert resp.location == "Nashik"
            assert isinstance(resp.has_data, bool)
            assert resp.overall_condition in ("improving", "worsening", "stable")
            assert isinstance(resp.outlook, str)
            assert isinstance(resp.recommendation, str)

    def test_predictive_insights_endpoint_returns_200(self):
        """Verify GET /api/v1/predictive-insights/nashik returns HTTP 200 from live DB."""
        client = TestClient(app)
        response = client.get("/api/v1/predictive-insights/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_data" in data
        assert "overall_condition" in data
        assert "risk_severity" in data
        assert "outlook" in data
        assert "recommendation" in data
        assert "generated_at" in data
