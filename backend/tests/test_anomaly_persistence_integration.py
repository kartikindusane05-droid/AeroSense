"""
tests/test_anomaly_persistence_integration.py
----------------------------------------------
Integration tests for Phase 4B — Anomaly Persistence & Deduplication against live PostgreSQL.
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
from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.repositories.environmental_anomaly import EnvironmentalAnomalyRepository
from app.services.anomalies import AnomalyDetectionService
from app.services.environmental_storage import EnvironmentalStorageService
from app.services.data_collector import EnvironmentalRecord, AirQualityData, WeatherData
from app.locations import Location


def _cleanup_test_data(timestamps: List[datetime]) -> None:
    """Safely delete test readings and anomalies inserted during tests."""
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
class TestAnomalyPersistenceIntegration:

    def test_anomaly_persistence_and_deduplication(self):
        """
        Verify that detected anomalies are saved to PostgreSQL and duplicate calls
        do not create duplicate rows.
        """
        base_time = datetime(2036, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        timestamps: List[datetime] = []
        test_readings: List[EnvironmentalReading] = []

        # 4 baseline readings
        for i in range(4):
            t = base_time - timedelta(hours=i + 1)
            timestamps.append(t)
            test_readings.append(
                EnvironmentalReading(
                    location_name="Nashik",
                    country="India",
                    latitude=20.0059,
                    longitude=73.7898,
                    timestamp=t,
                    pm25=12.0,
                    pm10=25.0,
                    no2=8.0,
                    o3=12.0,
                    co=150.0,
                    so2=3.0,
                    aqi=1,
                    temperature=24.0,
                    humidity=50.0,
                    wind_speed=3.0,
                    pressure=1010.0,
                )
            )

        # 1 spike reading
        spike_time = base_time
        timestamps.append(spike_time)
        test_readings.append(
            EnvironmentalReading(
                location_name="Nashik",
                country="India",
                latitude=20.0059,
                longitude=73.7898,
                timestamp=spike_time,
                pm25=195.0,  # Extreme spike
                pm10=25.0,
                no2=8.0,
                o3=12.0,
                co=150.0,
                so2=3.0,
                aqi=5,
                temperature=24.0,
                humidity=50.0,
                wind_speed=3.0,
                pressure=1010.0,
            )
        )

        with SessionLocal() as session:
            session.add_all(test_readings)
            session.commit()

        try:
            # 1. First detection & persistence run
            with SessionLocal() as session:
                service = AnomalyDetectionService(session)
                saved_first = service.detect_and_persist("Nashik", country="India")
                assert saved_first >= 1

                # Query stored anomalies
                repo = EnvironmentalAnomalyRepository(session)
                stored = repo.get_recent_anomalies("Nashik", limit=10)
                assert len(stored) >= 1
                pm25_anomalies = [a for a in stored if a.metric == "pm25" and a.timestamp == spike_time]
                assert len(pm25_anomalies) == 1
                assert pm25_anomalies[0].observed_value == 195.0
                assert pm25_anomalies[0].severity in ["critical", "high"]

            # 2. Second detection & persistence run (should deduplicate and save 0 new records)
            with SessionLocal() as session:
                service = AnomalyDetectionService(session)
                saved_second = service.detect_and_persist("Nashik", country="India")
                assert saved_second == 0

                # Count should not have doubled
                repo = EnvironmentalAnomalyRepository(session)
                stored_second = repo.get_recent_anomalies("Nashik", limit=10)
                pm25_anomalies_second = [a for a in stored_second if a.metric == "pm25" and a.timestamp == spike_time]
                assert len(pm25_anomalies_second) == 1

        finally:
            _cleanup_test_data(timestamps)

    def test_stored_anomalies_endpoint_integration(self):
        """
        Verify GET /api/v1/anomalies/nashik/stored returns 200 with persisted anomalies
        from real PostgreSQL.
        """
        client = TestClient(app)
        response = client.get("/api/v1/anomalies/nashik/stored?limit=10")

        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert "has_data" in data
        assert "count" in data
        assert "anomalies" in data
        assert isinstance(data["anomalies"], list)
