"""
backend/app/routes/live_dashboard.py
-------------------------------------
FastAPI endpoint for live, on-demand dashboard data for any city.
"""

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status, Query

from app.locations import Location
from app.services.geocoding import GeocodingService
from app.services.data_collector import DataCollector
from app.services.aqi_insights import get_aqi_info
from app.services.alerts import evaluate_alerts
from app.schemas.dashboard import (
    DashboardSummaryResponse,
    LatestReadingSnapshot,
    AQIInsightSnapshot,
    AlertSnapshot,
)

router = APIRouter(prefix="/api/v1", tags=["Live Dashboard"])


@router.get(
    "/dashboard/live",
    response_model=DashboardSummaryResponse,
    summary="Get Live Dashboard Summary for Any City",
    description=(
        "Retrieves real-time environmental data for any city name using OpenWeather Geocoding, "
        "Weather, and Air Pollution APIs. "
        "Returns a dashboard summary identical in structure to the monitored locations dashboard, "
        "but without historical statistics."
    ),
)
def get_live_dashboard(
    q: str = Query(..., min_length=2, description="Name of the city to search for"),
) -> DashboardSummaryResponse:
    """Retrieve live dashboard data for a searched city."""
    geocoding_service = GeocodingService()
    collector = DataCollector()
    generated_at = datetime.now(timezone.utc)

    # 1. Resolve city name to coordinates
    try:
        geo_data = geocoding_service.get_coordinates(q)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to geocode city: {str(e)}"
        )

    if not geo_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"City '{q}' could not be found."
        )

    # 2. Construct temporary Location
    location = Location(
        name=geo_data.name,
        country=geo_data.country,
        latitude=geo_data.latitude,
        longitude=geo_data.longitude,
    )

    # 3. Fetch live environmental data
    try:
        record = collector.get_environmental_record(location)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch live environmental data: {str(e)}"
        )

    # 4. Map to LatestReadingSnapshot (using air quality timestamp as primary)
    latest_snapshot = LatestReadingSnapshot(
        reading_id=0,  # Live data has no DB ID
        timestamp=record.air_quality.timestamp,
        pm25=round(record.air_quality.pm25, 2),
        pm10=round(record.air_quality.pm10, 2),
        aqi=record.air_quality.aqi,
        temperature=round(record.weather.temperature, 2),
        humidity=round(record.weather.humidity, 2),
        wind_speed=round(record.weather.wind_speed, 2),
    )

    # 5. Evaluate Alerts
    triggered_alerts = evaluate_alerts(
        pm25=record.air_quality.pm25,
        pm10=record.air_quality.pm10,
        aqi=record.air_quality.aqi,
    )
    alert_snapshots = [
        AlertSnapshot(
            severity=a.severity,
            metric=a.metric,
            current_value=a.current_value,
            threshold=a.threshold,
            message=a.message,
        )
        for a in triggered_alerts
    ]

    # 6. Evaluate AQI Insights
    aqi_snapshot = None
    if record.air_quality.aqi is not None:
        try:
            category, description, recommendation = get_aqi_info(record.air_quality.aqi)
            aqi_snapshot = AQIInsightSnapshot(
                aqi=record.air_quality.aqi,
                category=category,
                description=description,
                recommendation=recommendation,
            )
        except ValueError:
            pass

    # 7. Assemble DashboardSummaryResponse
    # historical_stats remains None
    return DashboardSummaryResponse(
        location=location.name,  # Use geocoded normalized name
        has_data=True,
        generated_at=generated_at,
        latest_reading=latest_snapshot,
        aqi_insight=aqi_snapshot,
        alert_count=len(alert_snapshots),
        alerts=alert_snapshots,
        historical_stats=None,
    )
