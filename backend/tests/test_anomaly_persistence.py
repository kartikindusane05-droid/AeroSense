"""
backend/tests/test_anomaly_persistence.py
-------------------------------------------
Unit tests for Phase 4B — Anomaly Persistence & Repository Layer.
Tests cover:
- EnvironmentalAnomaly model creation and representation
- EnvironmentalAnomalyRepository methods (create, bulk save, deduplication, query, count)
- AnomalyDetectionService.detect_and_persist and get_stored_anomalies
- EnvironmentalStorageService triggering anomaly persistence during collection
- GET /api/v1/anomalies/{location}/stored endpoint behavior and validation
- Zero OpenWeather API calls
"""

from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.environmental_anomaly import EnvironmentalAnomaly
from app.models.environmental_reading import EnvironmentalReading
from app.repositories.environmental_anomaly import EnvironmentalAnomalyRepository
from app.schemas.anomalies import (
    AnomalyRecord,
    AnomalyResponse,
    StoredAnomalyRecord,
    StoredAnomaliesResponse,
)
from app.services.anomalies import AnomalyDetectionService
from app.services.environmental_storage import EnvironmentalStorageService
from app.locations import Location


@pytest.fixture
def client():
    return TestClient(app)


# ===========================================================================
# 1. Model Unit Tests
# ===========================================================================

class TestEnvironmentalAnomalyModel:

    def test_model_instantiation_and_repr(self):
        t = datetime.now(timezone.utc)
        anomaly = EnvironmentalAnomaly(
            id=1,
            location_name="Nashik",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=t,
            observed_value=120.0,
            baseline=22.0,
            deviation=98.0,
            z_score=3.5,
            severity="critical",
            message="PM2.5 spike detected",
            created_at=t,
        )
        assert anomaly.location_name == "Nashik"
        assert anomaly.metric == "pm25"
        assert anomaly.z_score == 3.5
        assert anomaly.severity == "critical"
        assert "Nashik" in repr(anomaly)
        assert "pm25" in repr(anomaly)


# ===========================================================================
# 2. Repository Unit Tests
# ===========================================================================

class TestEnvironmentalAnomalyRepository:

    def test_create_anomaly_when_not_exists(self):
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = None

        repo = EnvironmentalAnomalyRepository(mock_db)
        record = AnomalyRecord(
            metric="pm25",
            unit="µg/m³",
            timestamp=datetime.now(timezone.utc),
            observed_value=90.0,
            baseline=20.0,
            deviation=70.0,
            z_score=3.1,
            severity="critical",
            message="PM2.5 spike",
        )

        created = repo.create_anomaly(record, location_name="Nashik", country="India")
        assert mock_db.add.called
        assert mock_db.commit.called

    def test_create_anomaly_skips_when_exists(self):
        mock_db = MagicMock()
        existing_entity = MagicMock(spec=EnvironmentalAnomaly)
        mock_db.query.return_value.filter.return_value.first.return_value = existing_entity

        repo = EnvironmentalAnomalyRepository(mock_db)
        record = AnomalyRecord(
            metric="pm25",
            unit="µg/m³",
            timestamp=datetime.now(timezone.utc),
            observed_value=90.0,
            baseline=20.0,
            deviation=70.0,
            z_score=3.1,
            severity="critical",
            message="PM2.5 spike",
        )

        res = repo.create_anomaly(record, location_name="Nashik")
        assert res == existing_entity
        assert not mock_db.add.called

    def test_save_anomalies_bulk_deduplication(self):
        mock_db = MagicMock()
        # First check exists, second does not
        mock_db.query.return_value.filter.return_value.first.side_effect = [
            MagicMock(),  # 1st exists
            None,         # 2nd does not
        ]

        repo = EnvironmentalAnomalyRepository(mock_db)
        t = datetime.now(timezone.utc)
        records = [
            AnomalyRecord(
                metric="pm25",
                unit="µg/m³",
                timestamp=t,
                observed_value=90.0,
                baseline=20.0,
                deviation=70.0,
                z_score=3.1,
                severity="critical",
                message="PM2.5 spike",
            ),
            AnomalyRecord(
                metric="pm10",
                unit="µg/m³",
                timestamp=t,
                observed_value=120.0,
                baseline=40.0,
                deviation=80.0,
                z_score=2.8,
                severity="high",
                message="PM10 spike",
            ),
        ]

        saved_count = repo.save_anomalies(records, location_name="Nashik")
        assert saved_count == 1
        assert mock_db.add.call_count == 1

    def test_get_recent_anomalies_filters(self):
        mock_db = MagicMock()
        query_mock = mock_db.query.return_value.filter.return_value
        query_mock.filter.return_value = query_mock
        query_mock.order_by.return_value.limit.return_value.all.return_value = []

        repo = EnvironmentalAnomalyRepository(mock_db)
        res = repo.get_recent_anomalies(
            location_name="Mumbai", limit=10, metric="temperature", severity="high"
        )
        assert res == []
        assert mock_db.query.called


# ===========================================================================
# 3. AnomalyDetectionService Persistence Unit Tests
# ===========================================================================

class TestAnomalyDetectionServicePersistence:

    def test_detect_and_persist_no_data_returns_zero(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        service.detect_anomalies = MagicMock(
            return_value=AnomalyResponse(
                location="Nashik",
                has_data=False,
                reading_count=0,
                anomaly_count=0,
                threshold_z=2.0,
                anomalies=[],
            )
        )
        service.anomaly_repository = MagicMock()

        count = service.detect_and_persist("Nashik")
        assert count == 0
        service.anomaly_repository.save_anomalies.assert_not_called()

    def test_detect_and_persist_saves_anomalies(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        anomaly = AnomalyRecord(
            metric="pm25",
            unit="µg/m³",
            timestamp=datetime.now(timezone.utc),
            observed_value=110.0,
            baseline=20.0,
            deviation=90.0,
            z_score=3.2,
            severity="critical",
            message="PM2.5 spike",
        )
        service.detect_anomalies = MagicMock(
            return_value=AnomalyResponse(
                location="Nashik",
                has_data=True,
                reading_count=10,
                anomaly_count=1,
                threshold_z=2.0,
                anomalies=[anomaly],
            )
        )
        service.anomaly_repository.save_anomalies = MagicMock(return_value=1)

        saved = service.detect_and_persist("Nashik", country="India")
        assert saved == 1
        service.anomaly_repository.save_anomalies.assert_called_once_with(
            anomalies=[anomaly],
            location_name="Nashik",
            country="India",
        )

    def test_get_stored_anomalies_returns_schema(self):
        mock_db = MagicMock()
        service = AnomalyDetectionService(mock_db)
        t = datetime.now(timezone.utc)
        entity = EnvironmentalAnomaly(
            id=10,
            location_name="Pune",
            country="India",
            metric="pm25",
            unit="µg/m³",
            timestamp=t,
            observed_value=95.0,
            baseline=20.0,
            deviation=75.0,
            z_score=3.0,
            severity="critical",
            message="PM2.5 spike",
            created_at=t,
        )
        service.anomaly_repository.get_recent_anomalies = MagicMock(
            return_value=[entity]
        )

        resp = service.get_stored_anomalies("Pune", limit=10)
        assert isinstance(resp, StoredAnomaliesResponse)
        assert resp.location == "Pune"
        assert resp.has_data is True
        assert resp.count == 1
        assert resp.anomalies[0].id == 10
        assert resp.anomalies[0].metric == "pm25"


# ===========================================================================
# 4. EnvironmentalStorageService Triggering Persistence
# ===========================================================================

class TestEnvironmentalStorageServiceAnomalyTrigger:

    def test_collect_and_store_triggers_anomaly_persistence(self):
        mock_db = MagicMock()
        mock_collector = MagicMock()
        mock_repo = MagicMock()
        mock_anomaly_service = MagicMock()

        location = Location(
            name="Nashik", country="India", latitude=20.0059, longitude=73.7898
        )
        mock_reading = MagicMock(spec=EnvironmentalReading)
        mock_repo.create_from_record.return_value = mock_reading

        storage_service = EnvironmentalStorageService(
            db=mock_db,
            data_collector=mock_collector,
            repository=mock_repo,
            anomaly_service=mock_anomaly_service,
        )

        result = storage_service.collect_and_store(location)
        assert result == mock_reading
        mock_collector.get_environmental_record.assert_called_once_with(location)
        mock_repo.create_from_record.assert_called_once()
        mock_anomaly_service.detect_and_persist.assert_called_once_with(
            location_name="Nashik",
            country="India",
        )


# ===========================================================================
# 5. Stored Anomalies Endpoint Tests
# ===========================================================================

class TestStoredAnomaliesEndpoint:

    @patch("app.routes.anomalies.AnomalyDetectionService")
    def test_get_stored_anomalies_success(self, mock_service_cls, client):
        mock_service = MagicMock()
        t = datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc)
        mock_service.get_stored_anomalies.return_value = StoredAnomaliesResponse(
            location="Nashik",
            has_data=True,
            count=1,
            anomalies=[
                StoredAnomalyRecord(
                    id=1,
                    location_name="Nashik",
                    country="India",
                    metric="pm25",
                    unit="µg/m³",
                    timestamp=t,
                    observed_value=120.0,
                    baseline=25.0,
                    deviation=95.0,
                    z_score=3.4,
                    severity="critical",
                    message="PM2.5 critical spike",
                    created_at=t,
                )
            ],
            message="Found 1 stored anomaly event(s).",
        )
        mock_service_cls.return_value = mock_service

        response = client.get("/api/v1/anomalies/nashik/stored?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["location"] == "Nashik"
        assert data["has_data"] is True
        assert data["count"] == 1
        assert len(data["anomalies"]) == 1
        assert data["anomalies"][0]["id"] == 1
        assert data["anomalies"][0]["metric"] == "pm25"
        assert data["anomalies"][0]["severity"] == "critical"

    def test_get_stored_anomalies_unknown_location_404(self, client):
        response = client.get("/api/v1/anomalies/unknown_city_xyz/stored")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_stored_anomalies_invalid_limit_400(self, client):
        resp_low = client.get("/api/v1/anomalies/nashik/stored?limit=0")
        assert resp_low.status_code == 400

        resp_high = client.get("/api/v1/anomalies/nashik/stored?limit=101")
        assert resp_high.status_code == 400

    def test_get_stored_anomalies_invalid_metric_400(self, client):
        response = client.get("/api/v1/anomalies/nashik/stored?metric=invalid_pollutant")
        assert response.status_code == 400
        assert "unsupported metric" in response.json()["detail"].lower()

    def test_get_stored_anomalies_invalid_severity_400(self, client):
        response = client.get("/api/v1/anomalies/nashik/stored?severity=catastrophic")
        assert response.status_code == 400
        assert "unsupported severity" in response.json()["detail"].lower()

    @patch("app.services.air_quality.AirQualityService.get_air_quality")
    @patch("app.services.weather.WeatherService.get_weather")
    def test_get_stored_anomalies_makes_zero_openweather_calls(
        self, mock_weather, mock_aq, client
    ):
        with patch("app.routes.anomalies.AnomalyDetectionService") as mock_service_cls:
            mock_service = MagicMock()
            mock_service.get_stored_anomalies.return_value = StoredAnomaliesResponse(
                location="Delhi",
                has_data=False,
                count=0,
                anomalies=[],
            )
            mock_service_cls.return_value = mock_service

            client.get("/api/v1/anomalies/delhi/stored")
            mock_aq.assert_not_called()
            mock_weather.assert_not_called()
