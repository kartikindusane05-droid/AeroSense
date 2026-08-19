"""
backend/app/routes/anomalies.py
--------------------------------
FastAPI route for Phase 4A — Environmental Anomaly Detection Foundation.
Endpoint: GET /api/v1/anomalies/{location}
"""

import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.locations import get_location_by_name
from app.schemas.anomalies import (
    AnomalyResponse,
    StoredAnomaliesResponse,
    AnomalyInsightsResponse,
)
from app.services.anomalies import (
    ANOMALY_METRICS,
    DEFAULT_Z_SCORE_THRESHOLD,
    AnomalyDetectionService,
)
from app.services.anomaly_insights import AnomalyInsightsService


VALID_SEVERITIES = {"low", "medium", "high", "critical"}

router = APIRouter(prefix="/api/v1", tags=["Anomalies"])


@router.get(
    "/anomalies/{location}",
    response_model=AnomalyResponse,
    summary="Detect Environmental Anomalies for Location",
    description=(
        "Detects statistical anomalies across historical PostgreSQL readings for a monitored location "
        "using Z-score deviation from sample baseline statistics. "
        "Analyzes PM2.5, PM10, AQI, temperature, and humidity. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_anomalies(
    location: str,
    metric: Optional[str] = Query(
        None,
        description="Optional metric to filter on (pm25, pm10, aqi, temperature, humidity). If omitted, all 5 are analyzed.",
    ),
    limit: int = Query(
        50,
        description="Number of recent historical readings to analyze (1-100).",
    ),
    threshold: float = Query(
        DEFAULT_Z_SCORE_THRESHOLD,
        description="Z-score cutoff threshold for flagging an anomaly (must be > 0, default: 2.0).",
    ),
    db: Session = Depends(get_db),
) -> AnomalyResponse:
    """Retrieve statistical environmental anomalies for a monitored location."""
    # 1. Location validation
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    # 2. Limit validation
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100.",
        )

    # 3. Threshold validation
    if threshold <= 0 or math.isnan(threshold):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Threshold must be a positive number greater than 0.",
        )

    # 4. Metric validation if provided
    metric_key: Optional[str] = None
    if metric is not None:
        metric_key = metric.strip().lower()
        if metric_key not in ANOMALY_METRICS:
            supported_str = ", ".join(sorted(ANOMALY_METRICS.keys()))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported metric '{metric}'. Supported metrics: {supported_str}.",
            )

    service = AnomalyDetectionService(db)
    return service.detect_anomalies(
        location_name=target_location.name,
        metric=metric_key,
        limit=limit,
        threshold=threshold,
    )


@router.get(
    "/anomalies/{location}/stored",
    response_model=StoredAnomaliesResponse,
    summary="Get Stored Environmental Anomalies for Location",
    description=(
        "Retrieves previously persisted environmental anomaly records for a monitored location from PostgreSQL. "
        "Supports limit clamping (1-100), metric filtering, and severity filtering. "
        "Does NOT call OpenWeather API."
    ),
)
def get_stored_location_anomalies(
    location: str,
    limit: int = Query(
        20,
        description="Number of recent stored anomalies to retrieve (1-100).",
    ),
    metric: Optional[str] = Query(
        None,
        description="Optional metric filter (pm25, pm10, aqi, temperature, humidity).",
    ),
    severity: Optional[str] = Query(
        None,
        description="Optional severity filter (low, medium, high, critical).",
    ),
    db: Session = Depends(get_db),
) -> StoredAnomaliesResponse:
    """Retrieve persisted environmental anomalies for a monitored location."""
    # 1. Location validation
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    # 2. Limit validation
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100.",
        )

    # 3. Metric validation if provided
    metric_key: Optional[str] = None
    if metric is not None:
        metric_key = metric.strip().lower()
        if metric_key not in ANOMALY_METRICS:
            supported_str = ", ".join(sorted(ANOMALY_METRICS.keys()))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported metric '{metric}'. Supported metrics: {supported_str}.",
            )

    # 4. Severity validation if provided
    severity_key: Optional[str] = None
    if severity is not None:
        severity_key = severity.strip().lower()
        if severity_key not in VALID_SEVERITIES:
            supported_sev = ", ".join(sorted(VALID_SEVERITIES))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported severity '{severity}'. Supported severities: {supported_sev}.",
            )

    service = AnomalyDetectionService(db)
    return service.get_stored_anomalies(
        location_name=target_location.name,
        limit=limit,
        metric=metric_key,
        severity=severity_key,
    )


@router.get(
    "/anomalies/{location}/insights",
    response_model=AnomalyInsightsResponse,
    summary="Get Environmental Anomaly Intelligence and Insights for Location",
    description=(
        "Analyzes persisted environmental anomalies from PostgreSQL to derive intelligence: "
        "metric frequencies, severity distributions, dominant anomaly drivers, peak severity events, "
        "temporal trend trajectory, and a human-readable intelligence narrative. "
        "Does NOT call OpenWeather API."
    ),
)
def get_location_anomaly_insights(
    location: str,
    limit: int = Query(
        100,
        description="Maximum number of recent stored anomaly events to analyze (1-100).",
    ),
    db: Session = Depends(get_db),
) -> AnomalyInsightsResponse:
    """Retrieve environmental anomaly intelligence and insights for a monitored location."""
    # 1. Location validation
    target_location = get_location_by_name(location)
    if not target_location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitored location '{location}' not found.",
        )

    # 2. Limit validation
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100.",
        )

    service = AnomalyInsightsService(db)
    return service.get_location_insights(
        location_name=target_location.name,
        limit=limit,
    )


