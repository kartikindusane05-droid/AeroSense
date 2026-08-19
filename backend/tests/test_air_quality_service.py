import pytest
import httpx
from datetime import datetime, timezone
from app.services.air_quality import AirQualityService, AirQualityData, get_air_quality
from app.services.exceptions import (
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
)


@pytest.fixture
def valid_air_quality_payload():
    return {
        "coord": [73.7898, 20.0059],
        "list": [
            {
                "dt": 1723485000,
                "main": {"aqi": 3},
                "components": {
                    "co": 210.3,
                    "no": 0.05,
                    "no2": 15.2,
                    "o3": 45.8,
                    "so2": 4.1,
                    "pm2_5": 18.4,
                    "pm10": 42.1,
                    "nh3": 1.2
                }
            }
        ]
    }


def test_air_quality_success(valid_air_quality_payload):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("appid") == "valid_test_key"
        return httpx.Response(200, json=valid_air_quality_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="valid_test_key", client=client)
    
    result = service.get_air_quality(latitude=20.0059, longitude=73.7898)
    
    assert isinstance(result, AirQualityData)
    assert result.latitude == 20.0059
    assert result.longitude == 73.7898
    assert result.pm25 == 18.4
    assert result.pm10 == 42.1
    assert result.no2 == 15.2
    assert result.o3 == 45.8
    assert result.co == 210.3
    assert result.so2 == 4.1
    assert result.aqi == 3
    assert result.timestamp == datetime.fromtimestamp(1723485000, tz=timezone.utc)


def test_air_quality_missing_pollutant_field(valid_air_quality_payload):
    # Remove pm2_5 from components
    del valid_air_quality_payload["list"][0]["components"]["pm2_5"]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=valid_air_quality_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="test_key", client=client)

    with pytest.raises(InvalidAPIResponseError) as exc_info:
        service.get_air_quality(latitude=20.0059, longitude=73.7898)
    
    assert "Missing expected pollutant field 'pm2_5'" in str(exc_info.value)


def test_air_quality_missing_aqi_preserves_none(valid_air_quality_payload):
    # Remove main.aqi field
    del valid_air_quality_payload["list"][0]["main"]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=valid_air_quality_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="test_key", client=client)

    result = service.get_air_quality(latitude=20.0059, longitude=73.7898)
    assert result.aqi is None


def test_air_quality_api_error_401():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"cod": 401, "message": "Invalid API key"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="secret_invalid_key_123", client=client)

    with pytest.raises(APIKeyError) as exc_info:
        service.get_air_quality(latitude=20.0059, longitude=73.7898)

    assert "secret_invalid_key_123" not in str(exc_info.value)
    assert "Unauthorized or invalid API key" in str(exc_info.value)


def test_air_quality_api_error_500():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal Server Error")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="test_key", client=client)

    with pytest.raises(APINotAvailableError) as exc_info:
        service.get_air_quality(latitude=20.0059, longitude=73.7898)

    assert "OpenWeather API server error" in str(exc_info.value)


def test_air_quality_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("Connection timed out", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="test_key", client=client)

    with pytest.raises(APITimeoutError) as exc_info:
        service.get_air_quality(latitude=20.0059, longitude=73.7898)

    assert "timed out" in str(exc_info.value)


def test_air_quality_connection_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Could not resolve host", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = AirQualityService(api_key="test_key", client=client)

    with pytest.raises(APINotAvailableError) as exc_info:
        service.get_air_quality(latitude=20.0059, longitude=73.7898)

    assert "Network error" in str(exc_info.value)
