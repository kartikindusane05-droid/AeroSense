import pytest
import httpx
from unittest.mock import MagicMock

from app.services.geocoding import GeocodingService, GeocodingData, GeocodingServiceError
from app.services.exceptions import (
    APIKeyError,
    APINotAvailableError,
    APITimeoutError,
    InvalidAPIResponseError,
)

class TestGeocodingService:

    @pytest.fixture
    def mock_client(self):
        return MagicMock(spec=httpx.Client)

    @pytest.fixture
    def service(self, mock_client):
        return GeocodingService(api_key="test_key", client=mock_client)

    def test_get_coordinates_success(self, service, mock_client):
        """Service successfully parses a valid OpenWeather Geocoding response."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {
                "name": "Atlantis",
                "lat": 12.34,
                "lon": -56.78,
                "country": "Ocean"
            }
        ]
        mock_client.get.return_value = mock_response

        data = service.get_coordinates("Atlantis")

        assert isinstance(data, GeocodingData)
        assert data.name == "Atlantis"
        assert data.latitude == 12.34
        assert data.longitude == -56.78
        assert data.country == "Ocean"

    def test_get_coordinates_empty_list_returns_none(self, service, mock_client):
        """Service returns None if the API returns an empty list (city not found)."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = []
        mock_client.get.return_value = mock_response

        data = service.get_coordinates("UnknownCity")

        assert data is None

    def test_unauthorized_raises_api_key_error(self, service, mock_client):
        """HTTP 401 raises APIKeyError."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_client.get.return_value = mock_response

        with pytest.raises(APIKeyError):
            service.get_coordinates("London")

    def test_server_error_raises_not_available_error(self, service, mock_client):
        """HTTP 5xx raises APINotAvailableError."""
        mock_response = MagicMock()
        mock_response.status_code = 502
        mock_client.get.return_value = mock_response

        with pytest.raises(APINotAvailableError):
            service.get_coordinates("London")

    def test_network_timeout_raises_timeout_error(self, service, mock_client):
        """Network timeout raises APITimeoutError."""
        mock_client.get.side_effect = httpx.TimeoutException("Timeout")

        with pytest.raises(APITimeoutError):
            service.get_coordinates("London")

    def test_invalid_json_format_raises_invalid_response_error(self, service, mock_client):
        """Non-list JSON response raises InvalidAPIResponseError."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"message": "not a list"}
        mock_client.get.return_value = mock_response

        with pytest.raises(InvalidAPIResponseError):
            service.get_coordinates("London")

    def test_missing_required_fields_raises_invalid_response_error(self, service, mock_client):
        """Missing 'lat'/'lon' raises InvalidAPIResponseError."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [{"name": "MissingCoords"}]
        mock_client.get.return_value = mock_response

        with pytest.raises(InvalidAPIResponseError):
            service.get_coordinates("London")
