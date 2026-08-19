from datetime import datetime, timezone
from typing import Optional, Dict, Any
import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config import settings
from app.services.exceptions import (
    AirQualityServiceError,
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
)


class AirQualityData(BaseModel):
    """Normalized Pydantic model for Air Quality data from OpenWeather Air Pollution API."""
    timestamp: datetime
    latitude: float
    longitude: float
    pm25: float = Field(..., description="PM2.5 concentration in ug/m3")
    pm10: float = Field(..., description="PM10 concentration in ug/m3")
    no2: float = Field(..., description="NO2 concentration in ug/m3")
    o3: float = Field(..., description="O3 concentration in ug/m3")
    co: float = Field(..., description="CO concentration in ug/m3")
    so2: float = Field(..., description="SO2 concentration in ug/m3")
    aqi: Optional[int] = Field(None, description="Source-provided Air Quality Index (1-5)")


class AirQualityService:
    """Service to fetch and normalize air quality data from OpenWeather Air Pollution API."""

    BASE_URL = "https://api.openweathermap.org/data/2.5/air_pollution"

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

    def get_air_quality(self, latitude: float, longitude: float) -> AirQualityData:
        """
        Retrieves current air quality metrics for given latitude and longitude.
        
        Raises:
            APIKeyError: If API key is missing or unauthorized (HTTP 401/403).
            APITimeoutError: If HTTP request times out.
            APINotAvailableError: If connection fails or server errors (HTTP 5xx).
            InvalidAPIResponseError: If response JSON is malformed or missing required fields.
            AirQualityServiceError: For generic API errors.
        """
        api_key = self._get_api_key()
        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": api_key,
        }

        try:
            if self._client:
                response = self._client.get(self.BASE_URL, params=params, timeout=self.timeout)
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.get(self.BASE_URL, params=params)
        except httpx.TimeoutException as e:
            raise APITimeoutError("OpenWeather Air Pollution API request timed out.") from e
        except (httpx.ConnectError, httpx.RequestError) as e:
            raise APINotAvailableError(f"Network error connecting to OpenWeather Air Pollution API: {type(e).__name__}") from e
        except Exception as e:
            raise AirQualityServiceError(f"Unexpected error making request to Air Pollution API: {type(e).__name__}") from e

        # Handle HTTP status codes safely without exposing secrets in exception messages
        if response.status_code in (401, 403):
            raise APIKeyError(f"Unauthorized or invalid API key (HTTP status {response.status_code}).")
        elif response.status_code >= 500:
            raise APINotAvailableError(f"OpenWeather API server error (HTTP status {response.status_code}).")
        elif response.status_code != 200:
            raise AirQualityServiceError(f"OpenWeather Air Pollution API error (HTTP status {response.status_code}).")

        # Parse JSON response
        try:
            data: Dict[str, Any] = response.json()
        except Exception as e:
            raise InvalidAPIResponseError("Failed to parse JSON response from Air Pollution API.") from e

        return self._parse_and_validate_response(data, latitude, longitude)

    def _parse_and_validate_response(self, data: Dict[str, Any], latitude: float, longitude: float) -> AirQualityData:
        if not isinstance(data, dict):
            raise InvalidAPIResponseError("Expected top-level JSON object in Air Pollution response.")

        records = data.get("list")
        if not records or not isinstance(records, list) or len(records) == 0:
            raise InvalidAPIResponseError("Missing or empty 'list' field in Air Pollution response.")

        first_record = records[0]
        if not isinstance(first_record, dict):
            raise InvalidAPIResponseError("Invalid record format in Air Pollution response 'list'.")

        dt_raw = first_record.get("dt")
        if dt_raw is None:
            raise InvalidAPIResponseError("Missing 'dt' (timestamp) field in Air Pollution response.")

        try:
            ts = datetime.fromtimestamp(dt_raw, tz=timezone.utc)
        except Exception as e:
            raise InvalidAPIResponseError(f"Invalid timestamp value '{dt_raw}' in Air Pollution response.") from e

        components = first_record.get("components")
        if not isinstance(components, dict):
            raise InvalidAPIResponseError("Missing 'components' object in Air Pollution response.")

        required_pollutants = {
            "pm2_5": "pm25",
            "pm10": "pm10",
            "no2": "no2",
            "o3": "o3",
            "co": "co",
            "so2": "so2",
        }

        extracted: Dict[str, Any] = {
            "timestamp": ts,
            "latitude": latitude,
            "longitude": longitude,
        }

        for raw_key, target_key in required_pollutants.items():
            val = components.get(raw_key)
            if val is None:
                raise InvalidAPIResponseError(f"Missing expected pollutant field '{raw_key}' in components.")
            if not isinstance(val, (int, float)):
                raise InvalidAPIResponseError(f"Pollutant field '{raw_key}' must be numeric, got {type(val).__name__}.")
            extracted[target_key] = float(val)

        # Source-provided AQI (if available)
        main_obj = first_record.get("main")
        if isinstance(main_obj, dict) and "aqi" in main_obj and main_obj["aqi"] is not None:
            extracted["aqi"] = int(main_obj["aqi"])
        else:
            extracted["aqi"] = None

        try:
            return AirQualityData(**extracted)
        except ValidationError as e:
            raise InvalidAPIResponseError(f"Validation error when instantiating AirQualityData: {e}") from e


def get_air_quality(latitude: float, longitude: float, api_key: Optional[str] = None) -> AirQualityData:
    """Reusable top-level helper function to retrieve air quality data."""
    service = AirQualityService(api_key=api_key)
    return service.get_air_quality(latitude, longitude)
