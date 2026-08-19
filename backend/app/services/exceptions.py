class ExternalAPIError(Exception):
    """Base exception for external environmental API services."""
    pass


class AirQualityServiceError(ExternalAPIError):
    """Exception raised when air quality data retrieval or parsing fails."""
    pass


class WeatherServiceError(ExternalAPIError):
    """Exception raised when weather data retrieval or parsing fails."""
    pass


class APIKeyError(ExternalAPIError):
    """Exception raised when API key is missing, unauthorized, or invalid."""
    pass


class APINotAvailableError(ExternalAPIError):
    """Exception raised when external API server returns 5xx or connection fails."""
    pass


class APITimeoutError(ExternalAPIError):
    """Exception raised when an API HTTP request times out."""
    pass


class InvalidAPIResponseError(ExternalAPIError):
    """Exception raised when response structure is missing expected data fields."""
    pass
