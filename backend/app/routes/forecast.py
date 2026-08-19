"""
backend/app/routes/forecast.py
--------------------------------
FastAPI routes for Phase 4D — Environmental Forecasting Foundation.
Endpoint: GET /api/v1/forecast/{location}
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.schemas.forecast import ForecastResponse
from app.services.forecasting import (
    DEFAULT_HORIZON,
    FORECAST_METRICS,
    MAX_HORIZON,
    MIN_OBSERVATIONS,
    ForecastingService,
)

router = APIRouter(prefix="/api/v1", tags=["Forecasting"])


@router.get(
    "/forecast/{location}",
    response_model=ForecastResponse,
    summary="Short-Term Environmental Metric Forecast for Location",
    description=(
        "Produces a short-term forecast for a single environmental metric using "
        "Ordinary Least Squares (OLS) linear trend extrapolation on PostgreSQL historical readings. "
        "Supports PM2.5 and temperature. Configurable forecast horizon (1-24 future points). "
        "Returns a graceful empty state when insufficient historical data exists. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_forecast(
    location: str,
    metric: str = Query(
        "pm25",
        description=(
            "Environmental metric to forecast. "
            f"Supported values: {', '.join(sorted(FORECAST_METRICS.keys()))}."
        ),
    ),
    horizon: int = Query(
        DEFAULT_HORIZON,
        description=f"Number of future data points to forecast (1–{MAX_HORIZON}). Default: {DEFAULT_HORIZON}.",
    ),
    db: Session = Depends(get_db),
) -> ForecastResponse:
    """Generate a short-term environmental forecast for a monitored location."""
    # 1. Location validation
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    # 2. Metric validation
    metric_key = metric.strip().lower()
    if metric_key not in FORECAST_METRICS:
        supported = ", ".join(sorted(FORECAST_METRICS.keys()))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported metric '{metric}'. Supported metrics for forecasting: {supported}.",
        )

    # 3. Horizon validation
    if horizon < 1 or horizon > MAX_HORIZON:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Horizon must be between 1 and {MAX_HORIZON}.",
        )

    service = ForecastingService(db)
    return service.get_forecast(
        location_name=target_location.name,
        metric=metric_key,
        horizon=horizon,
    )
