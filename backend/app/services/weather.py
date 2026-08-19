from datetime import datetime, timezone
from typing import Optional, Dict, Any
import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config import settings
from app.services.exceptions import (
    WeatherServiceError,
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
)


class WeatherData(BaseModel):
    """Normalized Pydantic model for current weather data from OpenWeather API."""
    timestamp: datetime
    latitude: float
    longitude: float
    temperature: float = Field(..., description="Temperature in degrees Celsius")
    humidity: float = Field(..., description="Relative humidity in percentage (%)")
    wind_speed: float = Field(..., description="Wind speed in meters per second (m/s)")
    pressure: float = Field(..., description="Atmospheric pressure in hPa")


class WeatherService:
    """Service to fetch and normalize weather data from OpenWeather Current Weather API."""

    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 10.0, client: Optional[httpx.Client] = None):
        self._api_key = api_key
        self.timeout = timeout
        self._client = client

    def _get_api_key(self) -> str:
        if self._api_key:
            return self._api_key
        try:
            return settings.openweather_api_key
        except ValueError as e:
            raise APIKeyError("OpenWeather API key is not properly configured.") from e

    def get_weather(self, latitude: float, longitude: float) -> WeatherData:
        """
        Retrieves current weather metrics for given latitude and longitude.

        Raises:
            APIKeyError: If API key is missing or unauthorized (HTTP 401/403).
            APITimeoutError: If HTTP request times out.
            APINotAvailableError: If connection fails or server errors (HTTP 5xx).
            InvalidAPIResponseError: If response JSON is malformed or missing required fields.
            WeatherServiceError: For generic API errors.
        """
        api_key = self._get_api_key()
        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": api_key,
            "units": "metric",
        }

        try:
            if self._client:
                response = self._client.get(self.BASE_URL, params=params, timeout=self.timeout)
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.get(self.BASE_URL, params=params)
        except httpx.TimeoutException as e:
            raise APITimeoutError("OpenWeather Weather API request timed out.") from e
        except (httpx.ConnectError, httpx.RequestError) as e:
            raise APINotAvailableError(f"Network error connecting to OpenWeather Weather API: {type(e).__name__}") from e
        except Exception as e:
            raise WeatherServiceError(f"Unexpected error making request to Weather API: {type(e).__name__}") from e

        # Handle HTTP status codes safely without exposing secrets
        if response.status_code in (401, 403):
            raise APIKeyError(f"Unauthorized or invalid API key (HTTP status {response.status_code}).")
        elif response.status_code >= 500:
            raise APINotAvailableError(f"OpenWeather API server error (HTTP status {response.status_code}).")
        elif response.status_code != 200:
            raise WeatherServiceError(f"OpenWeather Weather API error (HTTP status {response.status_code}).")

        # Parse JSON response
        try:
            data: Dict[str, Any] = response.json()
        except Exception as e:
            raise InvalidAPIResponseError("Failed to parse JSON response from Weather API.") from e

        return self._parse_and_validate_response(data, latitude, longitude)

    def _parse_and_validate_response(self, data: Dict[str, Any], latitude: float, longitude: float) -> WeatherData:
        if not isinstance(data, dict):
            raise InvalidAPIResponseError("Expected top-level JSON object in Weather API response.")

        dt_raw = data.get("dt")
        if dt_raw is None:
            raise InvalidAPIResponseError("Missing 'dt' (timestamp) field in Weather API response.")

        try:
            ts = datetime.fromtimestamp(dt_raw, tz=timezone.utc)
        except Exception as e:
            raise InvalidAPIResponseError(f"Invalid timestamp value '{dt_raw}' in Weather API response.") from e

        main_obj = data.get("main")
        if not isinstance(main_obj, dict):
            raise InvalidAPIResponseError("Missing 'main' object in Weather API response.")

        temp = main_obj.get("temp")
        if temp is None or not isinstance(temp, (int, float)):
            raise InvalidAPIResponseError("Missing or invalid 'main.temp' field in Weather API response.")

        humidity = main_obj.get("humidity")
        if humidity is None or not isinstance(humidity, (int, float)):
            raise InvalidAPIResponseError("Missing or invalid 'main.humidity' field in Weather API response.")

        pressure = main_obj.get("pressure")
        if pressure is None or not isinstance(pressure, (int, float)):
            raise InvalidAPIResponseError("Missing or invalid 'main.pressure' field in Weather API response.")

        wind_obj = data.get("wind")
        if not isinstance(wind_obj, dict):
            raise InvalidAPIResponseError("Missing 'wind' object in Weather API response.")

        wind_speed = wind_obj.get("speed")
        if wind_speed is None or not isinstance(wind_speed, (int, float)):
            raise InvalidAPIResponseError("Missing or invalid 'wind.speed' field in Weather API response.")

        extracted = {
            "timestamp": ts,
            "latitude": latitude,
            "longitude": longitude,
            "temperature": float(temp),
            "humidity": float(humidity),
            "wind_speed": float(wind_speed),
            "pressure": float(pressure),
        }

        try:
            return WeatherData(**extracted)
        except ValidationError as e:
            raise InvalidAPIResponseError(f"Validation error when instantiating WeatherData: {e}") from e


def get_weather(latitude: float, longitude: float, api_key: Optional[str] = None) -> WeatherData:
    """Reusable top-level helper function to retrieve weather data."""
    service = WeatherService(api_key=api_key)
    return service.get_weather(latitude, longitude)
