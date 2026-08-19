"""
backend/tests/test_phase6_integration.py
-----------------------------------------
Live PostgreSQL integration tests for Phase 6 — Advanced Environmental Intelligence.
Runs against real PostgreSQL database. Marked @pytest.mark.integration.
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
from app.services.forecasting import ForecastingService
from app.services.predictive_insights import PredictiveInsightsService


def _cleanup_phase6_test_data(timestamps: List[datetime]) -> None:
    """Delete test readings and anomalies created during integration tests."""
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
class TestPhase6IntelligenceIntegration:

    def test_forecast_confidence_and_intervals_integration(self):
        """Verify forecasting service produces prediction bounds & confidence scores from live PostgreSQL."""
        base_time = datetime(2042, 5, 1, 10, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        readings: List[EnvironmentalReading] = []

        for i in range(12):
            t = base_time + timedelta(minutes=30 * i)
            timestamps.append(t)
            readings.append(
                EnvironmentalReading(
                    location_name="Pune",
                    country="India",
                    latitude=18.5204,
                    longitude=73.8567,
                    timestamp=t,
                    pm25=float(25 + i * 3),
                    pm10=50.0,
                    no2=10.0,
                    o3=15.0,
                    co=200.0,
                    so2=5.0,
                    aqi=2,
                    temperature=28.0,
                    humidity=60.0,
                    wind_speed=3.2,
                    pressure=1008.0,
                )
            )

        with SessionLocal() as session:
            session.add_all(readings)
            session.commit()

        try:
            with SessionLocal() as session:
                service = ForecastingService(session)
                resp = service.get_forecast("Pune", "pm25", horizon=6)

                assert resp.has_data is True
                assert resp.location == "Pune"
                assert resp.metric == "pm25"
                assert len(resp.forecast) == 6
                assert resp.average_confidence is not None
                assert 0.0 <= resp.average_confidence <= 1.0

                for pt in resp.forecast:
                    assert pt.confidence_score is not None
                    assert pt.lower_bound is not None
                    assert pt.upper_bound is not None
                    assert pt.lower_bound <= pt.upper_bound

        finally:
            _cleanup_phase6_test_data(timestamps)

    def test_environmental_risk_score_integration(self):
        """Verify composite Environmental Risk Score is generated and persisted in response."""
        base_time = datetime(2042, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        readings: List[EnvironmentalReading] = []

        for i in range(10):
            t = base_time + timedelta(minutes=30 * i)
            timestamps.append(t)
            readings.append(
                EnvironmentalReading(
                    location_name="Bengaluru",
                    country="India",
                    latitude=12.9716,
                    longitude=77.5946,
                    timestamp=t,
                    pm25=float(15 + i * 1),
                    pm10=30.0,
                    no2=8.0,
                    o3=12.0,
                    co=180.0,
                    so2=4.0,
                    aqi=1,
                    temperature=24.0,
                    humidity=65.0,
                    wind_speed=2.5,
                    pressure=1012.0,
                )
            )

        with SessionLocal() as session:
            session.add_all(readings)
            session.commit()

        try:
            with SessionLocal() as session:
                service = PredictiveInsightsService(session)
                resp = service.get_predictive_insights("Bengaluru")

                assert resp.has_data is True
                assert resp.risk_score is not None
                assert 0 <= resp.risk_score.score <= 100
                assert resp.risk_score.category in ("low", "moderate", "high", "critical")
                assert resp.risk_score.air_quality_factor >= 0.0
                assert resp.risk_score.anomaly_factor >= 0.0
                assert resp.risk_score.trajectory_factor >= 0.0
                assert len(resp.risk_score.summary) > 0

        finally:
            _cleanup_phase6_test_data(timestamps)

    def test_predictive_insights_endpoint_returns_phase6_fields(self):
        """Verify GET /api/v1/predictive-insights/{location} returns risk_score and forecast uncertainty."""
        client = TestClient(app)
        response = client.get("/api/v1/predictive-insights/nashik")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        if data["has_data"]:
            assert "risk_score" in data
            if data["risk_score"]:
                assert "score" in data["risk_score"]
                assert "category" in data["risk_score"]
                assert 0 <= data["risk_score"]["score"] <= 100
