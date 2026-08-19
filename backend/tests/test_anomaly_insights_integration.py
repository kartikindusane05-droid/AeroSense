"""
tests/test_anomaly_insights_integration.py
-------------------------------------------
Integration tests for Phase 4C — Anomaly Intelligence & Insights against live PostgreSQL.
Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone, timedelta
from typing import List
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.services.anomaly_insights import AnomalyInsightsService


def _cleanup_anomalies(timestamps: List[datetime]) -> None:
    """Safely delete test anomaly records inserted during integration tests."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalAnomaly).where(
                EnvironmentalAnomaly.timestamp.in_(timestamps)
            )
        )
        session.commit()


@pytest.mark.integration
class TestAnomalyInsightsIntegration:

    def test_insights_extraction_against_real_postgres(self):
        """
        Verify AnomalyInsightsService accurately computes metric frequencies, severity breakdowns,
        dominant driver, most severe anomaly, and trend from live PostgreSQL records.
        """
        base_time = datetime(2037, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        test_anomalies: List[EnvironmentalAnomaly] = []

        # 1. Critical PM2.5 anomaly at base_time - 3h
        t1 = base_time - timedelta(hours=3)
        timestamps.append(t1)
        test_anomalies.append(
            EnvironmentalAnomaly(
                location_name="Nashik",
                country="India",
                metric="pm25",
                unit="µg/m³",
                timestamp=t1,
                observed_value=180.0,
                baseline=20.0,
                deviation=160.0,
                z_score=3.6,
                severity="critical",
                message="Extreme PM2.5 spike",
                created_at=t1,
            )
        )

        # 2. High PM2.5 anomaly at base_time - 1h
        t2 = base_time - timedelta(hours=1)
        timestamps.append(t2)
        test_anomalies.append(
            EnvironmentalAnomaly(
                location_name="Nashik",
                country="India",
                metric="pm25",
                unit="µg/m³",
                timestamp=t2,
                observed_value=110.0,
                baseline=20.0,
                deviation=90.0,
                z_score=2.8,
                severity="high",
                message="Major PM2.5 spike",
                created_at=t2,
            )
        )

        # 3. Medium Temperature anomaly at base_time
        t3 = base_time
        timestamps.append(t3)
        test_anomalies.append(
            EnvironmentalAnomaly(
                location_name="Nashik",
                country="India",
                metric="temperature",
                unit="°C",
                timestamp=t3,
                observed_value=43.0,
                baseline=30.0,
                deviation=13.0,
                z_score=2.3,
                severity="medium",
                message="Heat spike",
                created_at=t3,
            )
        )

        with SessionLocal() as session:
            session.add_all(test_anomalies)
            session.commit()

        try:
            with SessionLocal() as session:
                service = AnomalyInsightsService(session)
                insights = service.get_location_insights("Nashik", limit=10)

                assert insights.location == "Nashik"
                assert insights.has_anomalies is True
                assert insights.total_anomalies >= 3
                assert "pm25" in insights.frequency_by_metric
                assert insights.frequency_by_metric["pm25"] >= 2
                assert insights.most_frequently_anomalous_metric == "pm25"

                # Most severe is the critical anomaly
                assert insights.most_severe_anomaly is not None
                assert insights.most_severe_anomaly.severity == "critical"
                assert insights.most_severe_anomaly.z_score == 3.6

                # Most recent is t3
                assert insights.most_recent_anomaly is not None
                assert insights.most_recent_anomaly.timestamp == t3
                assert insights.most_recent_anomaly.metric == "temperature"

                # Summary narrative contains location and driver
                assert "Nashik" in insights.summary
                assert "PM2.5" in insights.summary

        finally:
            _cleanup_anomalies(timestamps)

    def test_insights_endpoint_integration(self):
        """
        Verify GET /api/v1/anomalies/nashik/insights returns 200 with complete response schema.
        """
        client = TestClient(app)
        response = client.get("/api/v1/anomalies/nashik/insights")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_anomalies" in data
        assert "total_anomalies" in data
        assert "frequency_by_metric" in data
        assert "frequency_by_severity" in data
        assert "trend" in data
        assert "summary" in data

    def test_insights_empty_state_integration(self):
        """
        Verify GET /api/v1/anomalies/{location}/insights returns 200 with graceful empty state.
        """
        client = TestClient(app)
        response = client.get("/api/v1/anomalies/pune/insights")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Pune"
        assert isinstance(data["has_anomalies"], bool)
        assert isinstance(data["summary"], str)
