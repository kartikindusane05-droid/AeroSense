"""
backend/app/services/geocoding.py
-----------------------------------
Service to fetch geographic coordinates for a city name from OpenWeather Geocoding API.
"""

from typing import Optional, Dict, Any, List
import httpx
from pydantic import BaseModel, Field

from app.config import settings
from app.services.exceptions import (
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
)


class GeocodingServiceError(Exception):
    """Generic exception for GeocodingService failures."""
    pass


class GeocodingData(BaseModel):
    """Normalized Pydantic model for Geocoding data from OpenWeather."""
    name: str
    country: str
    latitude: float = Field(..., description="Latitude in decimal degrees")
    longitude: float = Field(..., description="Longitude in decimal degrees")


class GeocodingService:
    """Service to fetch coordinates for a city name from OpenWeather Direct Geocoding API."""

    BASE_URL = "http://api.openweathermap.org/geo/1.0/direct"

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

    def get_coordinates(self, city_name: str) -> Optional[GeocodingData]:
        """
        Retrieves coordinates (lat/lon) for a given city name.
        Returns None if the city is not found.
        
        Raises:
            APIKeyError: If API key is missing or unauthorized.
            APITimeoutError: If HTTP request times out.
            APINotAvailableError: If connection fails or server errors.
            InvalidAPIResponseError: If response JSON is malformed.
            GeocodingServiceError: For generic API errors.
        """
        api_key = self._get_api_key()
        params = {
            "q": city_name.strip(),
            "limit": 1,
            "appid": api_key,
        }

        try:
            if self._client:
                response = self._client.get(self.BASE_URL, params=params, timeout=self.timeout)
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    response = client.get(self.BASE_URL, params=params)
        except httpx.TimeoutException as e:
            raise APITimeoutError("OpenWeather Geocoding API request timed out.") from e
        except (httpx.ConnectError, httpx.RequestError) as e:
            raise APINotAvailableError(f"Network error connecting to OpenWeather Geocoding API: {type(e).__name__}") from e
        except Exception as e:
            raise GeocodingServiceError(f"Unexpected error making request to Geocoding API: {type(e).__name__}") from e

        if response.status_code in (401, 403):
            raise APIKeyError(f"Unauthorized or invalid API key (HTTP status {response.status_code}).")
        elif response.status_code >= 500:
            raise APINotAvailableError(f"OpenWeather API server error (HTTP status {response.status_code}).")
        elif response.status_code != 200:
            raise GeocodingServiceError(f"OpenWeather Geocoding API error (HTTP status {response.status_code}).")

        try:
            data: List[Dict[str, Any]] = response.json()
        except Exception as e:
            raise InvalidAPIResponseError("Failed to parse JSON response from Geocoding API.") from e

        if not isinstance(data, list):
            raise InvalidAPIResponseError("Expected top-level JSON array in Geocoding API response.")

        if len(data) == 0:
            return None

        first_match = data[0]
        try:
            return GeocodingData(
                name=first_match["name"],
                country=first_match.get("country", ""),
                latitude=float(first_match["lat"]),
                longitude=float(first_match["lon"]),
            )
        except (KeyError, ValueError, TypeError) as e:
            raise InvalidAPIResponseError(f"Missing or invalid required fields in Geocoding API response: {e}") from e
