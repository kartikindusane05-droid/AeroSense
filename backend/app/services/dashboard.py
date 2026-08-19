"""
backend/app/services/dashboard.py
-----------------------------------
DashboardSummaryService — Phase 3F-5.

Orchestrates four existing services/repositories to produce a single consolidated
DashboardSummaryResponse from PostgreSQL data. No OpenWeather API calls are made.

Reuse map (no SQL is duplicated):
  ┌──────────────────────────────────────────────────────────────────────┐
  │  Data piece               │  Delegated to                           │
  ├──────────────────────────────────────────────────────────────────────┤
  │  Latest reading snapshot  │  EnvironmentalReadingRepository          │
  │  AQI risk insight         │  AQIInsightsService                      │
  │  Active alerts            │  AlertsService                           │
  │  Historical statistics    │  AnalyticsService                        │
  └──────────────────────────────────────────────────────────────────────┘

All four calls share the same SQLAlchemy Session (one DB connection per request).
"""

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.repositories.environmental_reading import EnvironmentalReadingRepository
from app.services.aqi_insights import AQIInsightsService
from app.services.alerts import AlertsService
from app.services.analytics import AnalyticsService
from app.schemas.dashboard import (
    DashboardSummaryResponse,
    LatestReadingSnapshot,
    AQIInsightSnapshot,
    AlertSnapshot,
    HistoricalStatsSnapshot,
)


class DashboardSummaryService:
    """
    Aggregates latest reading, AQI insight, active alerts, and historical statistics
    for a monitored location into a single DashboardSummaryResponse.

    Reads exclusively from PostgreSQL — does NOT call the OpenWeather API.
    """

    def __init__(self, db: Session):
        self.db = db
        self._repo = EnvironmentalReadingRepository(db)
        self._aqi_service = AQIInsightsService(db)
        self._alerts_service = AlertsService(db)
        self._analytics_service = AnalyticsService(db)

    def get_dashboard_summary(self, location_name: str) -> DashboardSummaryResponse:
        """
        Build a DashboardSummaryResponse for *location_name*.

        Returns has_data=False with all optional blocks set to None when no
        historical reading exists for the location.
        """
        generated_at = datetime.now(timezone.utc)

        # ── 1. Latest reading ────────────────────────────────────────────
        reading = self._repo.get_latest_reading(location_name)

        if not reading:
            return DashboardSummaryResponse(
                location=location_name,
                has_data=False,
                generated_at=generated_at,
                alert_count=0,
                alerts=[],
                message=(
                    f"No historical environmental reading found for location '{location_name}'."
                ),
            )

        latest_snapshot = LatestReadingSnapshot(
            reading_id=reading.id,
            timestamp=reading.timestamp,
            pm25=round(float(reading.pm25), 2) if reading.pm25 is not None else None,
            pm10=round(float(reading.pm10), 2) if reading.pm10 is not None else None,
            aqi=reading.aqi,
            temperature=round(float(reading.temperature), 2) if reading.temperature is not None else None,
            humidity=round(float(reading.humidity), 2) if reading.humidity is not None else None,
            wind_speed=round(float(reading.wind_speed), 2) if reading.wind_speed is not None else None,
        )

        # ── 2. AQI insight ───────────────────────────────────────────────
        aqi_response = self._aqi_service.get_latest_insights(location_name)
        aqi_snapshot: AQIInsightSnapshot | None = None
        if aqi_response.has_data and aqi_response.aqi is not None:
            aqi_snapshot = AQIInsightSnapshot(
                aqi=aqi_response.aqi,
                category=aqi_response.category,
                description=aqi_response.description,
                recommendation=aqi_response.recommendation,
            )

        # ── 3. Active alerts ─────────────────────────────────────────────
        alerts_response = self._alerts_service.get_location_alerts(location_name)
        alert_snapshots = [
            AlertSnapshot(
                severity=a.severity,
                metric=a.metric,
                current_value=a.current_value,
                threshold=a.threshold,
                message=a.message,
            )
            for a in alerts_response.alerts
        ]

        # ── 4. Historical statistics ─────────────────────────────────────
        analytics = self._analytics_service.get_location_analytics(location_name)
        stats_snapshot: HistoricalStatsSnapshot | None = None
        if analytics.has_data:
            stats_snapshot = HistoricalStatsSnapshot(
                reading_count=analytics.reading_count,
                avg_pm25=analytics.avg_pm25,
                avg_pm10=analytics.avg_pm10,
                avg_temperature=analytics.avg_temperature,
                avg_humidity=analytics.avg_humidity,
                min_pm25=analytics.min_pm25,
                max_pm25=analytics.max_pm25,
            )

        # ── 5. Assemble response ─────────────────────────────────────────
        return DashboardSummaryResponse(
            location=location_name,
            has_data=True,
            generated_at=generated_at,
            latest_reading=latest_snapshot,
            aqi_insight=aqi_snapshot,
            alert_count=len(alert_snapshots),
            alerts=alert_snapshots,
            historical_stats=stats_snapshot,
        )
