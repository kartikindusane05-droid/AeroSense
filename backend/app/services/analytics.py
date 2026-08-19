"""
backend/app/services/analytics.py
----------------------------------
Service responsible for computing aggregate environmental analytics
from historical PostgreSQL readings.
"""

from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.environmental_reading import EnvironmentalReading
from app.schemas.analytics import LocationAnalyticsResponse


class AnalyticsService:
    """
    Analytics service computing historical aggregate metrics in PostgreSQL.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_location_analytics(self, location_name: str) -> LocationAnalyticsResponse:
        """
        Calculates aggregate statistics for a monitored location directly in PostgreSQL.

        Computes:
        - average PM2.5, PM10, NO2, O3, CO, SO2
        - average temperature, humidity, wind_speed, pressure
        - minimum PM2.5, maximum PM2.5
        - reading count

        Returns LocationAnalyticsResponse. If reading_count is 0, has_data is False.
        Does NOT call OpenWeather API or load full historical rows into memory.
        """
        stmt = (
            select(
                func.count(EnvironmentalReading.id).label("reading_count"),
                func.avg(EnvironmentalReading.pm25).label("avg_pm25"),
                func.avg(EnvironmentalReading.pm10).label("avg_pm10"),
                func.avg(EnvironmentalReading.no2).label("avg_no2"),
                func.avg(EnvironmentalReading.o3).label("avg_o3"),
                func.avg(EnvironmentalReading.co).label("avg_co"),
                func.avg(EnvironmentalReading.so2).label("avg_so2"),
                func.avg(EnvironmentalReading.temperature).label("avg_temperature"),
                func.avg(EnvironmentalReading.humidity).label("avg_humidity"),
                func.avg(EnvironmentalReading.wind_speed).label("avg_wind_speed"),
                func.avg(EnvironmentalReading.pressure).label("avg_pressure"),
                func.min(EnvironmentalReading.pm25).label("min_pm25"),
                func.max(EnvironmentalReading.pm25).label("max_pm25"),
            )
            .where(func.lower(EnvironmentalReading.location_name) == func.lower(location_name))
        )

        row = self.db.execute(stmt).one()

        count = row.reading_count or 0

        if count == 0:
            return LocationAnalyticsResponse(
                location=location_name,
                has_data=False,
                reading_count=0,
                message=f"No historical environmental data available for location '{location_name}'.",
            )

        def _round(val: Optional[float], decimals: int = 2) -> Optional[float]:
            if val is None:
                return None
            return round(float(val), decimals)

        return LocationAnalyticsResponse(
            location=location_name,
            has_data=True,
            reading_count=count,
            avg_pm25=_round(row.avg_pm25),
            avg_pm10=_round(row.avg_pm10),
            avg_no2=_round(row.avg_no2),
            avg_o3=_round(row.avg_o3),
            avg_co=_round(row.avg_co),
            avg_so2=_round(row.avg_so2),
            avg_temperature=_round(row.avg_temperature),
            avg_humidity=_round(row.avg_humidity),
            avg_wind_speed=_round(row.avg_wind_speed),
            avg_pressure=_round(row.avg_pressure),
            min_pm25=_round(row.min_pm25),
            max_pm25=_round(row.max_pm25),
        )
