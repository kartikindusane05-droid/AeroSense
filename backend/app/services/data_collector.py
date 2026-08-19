from typing import Optional
from pydantic import BaseModel

from app.locations import Location
from app.services.air_quality import AirQualityData, AirQualityService
from app.services.weather import WeatherData, WeatherService


class EnvironmentalRecord(BaseModel):
    """Combined normalized environmental record for a location."""
    location: Location
    air_quality: AirQualityData
    weather: WeatherData


class DataCollector:
    """Service that orchestrates air quality and weather data retrieval for a location."""

    def __init__(
        self,
        air_quality_service: Optional[AirQualityService] = None,
        weather_service: Optional[WeatherService] = None,
    ):
        self.air_quality_service = air_quality_service or AirQualityService()
        self.weather_service = weather_service or WeatherService()

    def get_environmental_record(self, location: Location) -> EnvironmentalRecord:
        """
        Retrieves current air quality and weather data for a location and combines them into an EnvironmentalRecord.
        
        Raises service exceptions (APIKeyError, APITimeoutError, APINotAvailableError, InvalidAPIResponseError)
        if either external service call fails.
        """
        air_quality_data = self.air_quality_service.get_air_quality(
            latitude=location.latitude,
            longitude=location.longitude,
        )

        weather_data = self.weather_service.get_weather(
            latitude=location.latitude,
            longitude=location.longitude,
        )

        return EnvironmentalRecord(
            location=location,
            air_quality=air_quality_data,
            weather=weather_data,
        )


def get_environmental_data(location: Location) -> EnvironmentalRecord:
    """Convenience helper function to retrieve combined environmental data for a location."""
    collector = DataCollector()
    return collector.get_environmental_record(location)
