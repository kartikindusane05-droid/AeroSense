import pytest
import httpx
from datetime import datetime, timezone
from app.services.weather import WeatherService, WeatherData, get_weather
from app.services.exceptions import (
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
)


@pytest.fixture
def valid_weather_payload():
    return {
        "coord": {"lon": 73.7898, "lat": 20.0059},
        "weather": [
            {"id": 800, "main": "Clear", "description": "clear sky", "icon": "01d"}
        ],
        "base": "stations",
        "main": {
            "temp": 28.5,
            "feels_like": 30.1,
            "temp_min": 28.5,
            "temp_max": 28.5,
            "pressure": 1012,
            "humidity": 65
        },
        "visibility": 10000,
        "wind": {
            "speed": 3.6,
            "deg": 240
        },
        "clouds": {"all": 20},
        "dt": 1723485000,
        "id": 1261731,
        "name": "Nashik",
        "cod": 200
    }


def test_weather_success(valid_weather_payload):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("units") == "metric"
        return httpx.Response(200, json=valid_weather_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="valid_test_key", client=client)

    result = service.get_weather(latitude=20.0059, longitude=73.7898)

    assert isinstance(result, WeatherData)
    assert result.latitude == 20.0059
    assert result.longitude == 73.7898
    assert result.temperature == 28.5
    assert result.humidity == 65.0
    assert result.wind_speed == 3.6
    assert result.pressure == 1012.0
    assert result.timestamp == datetime.fromtimestamp(1723485000, tz=timezone.utc)


def test_weather_missing_temp_field(valid_weather_payload):
    del valid_weather_payload["main"]["temp"]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=valid_weather_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="test_key", client=client)

    with pytest.raises(InvalidAPIResponseError) as exc_info:
        service.get_weather(latitude=20.0059, longitude=73.7898)

    assert "Missing or invalid 'main.temp'" in str(exc_info.value)


def test_weather_missing_wind_field(valid_weather_payload):
    del valid_weather_payload["wind"]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=valid_weather_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="test_key", client=client)

    with pytest.raises(InvalidAPIResponseError) as exc_info:
        service.get_weather(latitude=20.0059, longitude=73.7898)

    assert "Missing 'wind' object" in str(exc_info.value)


def test_weather_api_error_401():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"cod": 401, "message": "Invalid API key"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="secret_weather_key_999", client=client)

    with pytest.raises(APIKeyError) as exc_info:
        service.get_weather(latitude=20.0059, longitude=73.7898)

    assert "secret_weather_key_999" not in str(exc_info.value)
    assert "Unauthorized or invalid API key" in str(exc_info.value)


def test_weather_api_error_500():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="Internal Server Error")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="test_key", client=client)

    with pytest.raises(APINotAvailableError) as exc_info:
        service.get_weather(latitude=20.0059, longitude=73.7898)

    assert "OpenWeather API server error" in str(exc_info.value)


def test_weather_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("Weather request timeout", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="test_key", client=client)

    with pytest.raises(APITimeoutError) as exc_info:
        service.get_weather(latitude=20.0059, longitude=73.7898)

    assert "timed out" in str(exc_info.value)


def test_weather_connection_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Network unreachable", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    service = WeatherService(api_key="test_key", client=client)

    with pytest.raises(APINotAvailableError) as exc_info:
        service.get_weather(latitude=20.0059, longitude=73.7898)

    assert "Network error" in str(exc_info.value)
