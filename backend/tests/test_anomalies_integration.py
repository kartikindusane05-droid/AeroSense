"""
tests/test_anomalies_integration.py
------------------------------------
Integration tests for Phase 4A — Environmental Anomaly Detection Foundation against real PostgreSQL.
Marked @pytest.mark.integration.
"""

from datetime import datetime, timezone, timedelta
from typing import List
import pytest
from sqlalchemy import delete
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models.environmental_reading import EnvironmentalReading
from app.services.anomalies import AnomalyDetectionService


def _cleanup_test_rows(timestamps: List[datetime]) -> None:
    """Safely delete test rows inserted during integration testing."""
    with SessionLocal() as session:
        session.execute(
            delete(EnvironmentalReading).where(
                EnvironmentalReading.timestamp.in_(timestamps)
            )
        )
        session.commit()


@pytest.mark.integration
class TestAnomaliesIntegration:

    def test_anomalies_detection_against_real_postgres(self):
        """
        Verify AnomalyDetectionService accurately detects an inserted extreme PM2.5 spike
        from real PostgreSQL database rows.
        """
        base_time = datetime(2035, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        test_readings: List[EnvironmentalReading] = []

        # 5 normal baseline readings
        for i in range(5):
            t = base_time - timedelta(hours=i + 1)
            timestamps.append(t)
            test_readings.append(
                EnvironmentalReading(
                    location_name="Nashik",
                    country="India",
                    latitude=20.0059,
                    longitude=73.7898,
                    timestamp=t,
                    pm25=15.0,
                    pm10=30.0,
                    no2=8.0,
                    o3=12.0,
                    co=150.0,
                    so2=3.0,
                    aqi=1,
                    temperature=26.0,
                    humidity=55.0,
                    wind_speed=3.5,
                    pressure=1012.0,
                )
            )

        # 1 extreme outlier spike reading
        spike_time = base_time
        timestamps.append(spike_time)
        test_readings.append(
            EnvironmentalReading(
                location_name="Nashik",
                country="India",
                latitude=20.0059,
                longitude=73.7898,
                timestamp=spike_time,
                pm25=190.0,  # Extreme spike
                pm10=30.0,
                no2=8.0,
                o3=12.0,
                co=150.0,
                so2=3.0,
                aqi=5,
                temperature=26.0,
                humidity=55.0,
                wind_speed=3.5,
                pressure=1012.0,
            )
        )

        with SessionLocal() as session:
            session.add_all(test_readings)
            session.commit()

        try:
            with SessionLocal() as session:
                service = AnomalyDetectionService(session)
                result = service.detect_anomalies(
                    location_name="Nashik",
                    metric="pm25",
                    limit=10,
                    threshold=2.0,
                )

                assert result.location == "Nashik"
                assert result.has_data is True
                assert result.reading_count >= 6
                assert result.anomaly_count >= 1
                assert len(result.anomalies) >= 1

                # Locate the spike anomaly
                spike_anomalies = [a for a in result.anomalies if a.timestamp == spike_time]
                assert len(spike_anomalies) == 1
                anomaly = spike_anomalies[0]
                assert anomaly.metric == "pm25"
                assert anomaly.observed_value == 190.0
                assert anomaly.z_score >= 2.0
                assert anomaly.severity in ["critical", "high"]
                assert "µg/m³" in anomaly.unit
        finally:
            _cleanup_test_rows(timestamps)

    def test_anomalies_endpoint_integration(self):
        """
        Verify GET /api/v1/anomalies/nashik returns 200 with complete response schema
        when querying live PostgreSQL database.
        """
        client = TestClient(app)
        response = client.get("/api/v1/anomalies/nashik?limit=10&threshold=2.0")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_data" in data
        assert "reading_count" in data
        assert "anomaly_count" in data
        assert "threshold_z" in data
        assert "anomalies" in data
        assert "metric_summaries" in data
        assert isinstance(data["anomalies"], list)
        assert isinstance(data["metric_summaries"], dict)

    def test_anomalies_endpoint_unknown_location_integration(self):
        """Verify GET /api/v1/anomalies/unknown_place returns 404."""
        client = TestClient(app)
        response = client.get("/api/v1/anomalies/unknown_place_xyz")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
