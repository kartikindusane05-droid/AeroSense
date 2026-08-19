"""
backend/app/schemas/forecast.py
---------------------------------
Pydantic schemas for Phase 4D & Phase 6 — Environmental Forecasting with Uncertainty.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ForecastDataPoint(BaseModel):
    """A single predicted future value for an environmental metric with uncertainty bounds."""
    timestamp: datetime = Field(..., description="Predicted future timestamp (UTC)")
    predicted_value: float = Field(..., description="Predicted metric value at this timestamp")
    metric: str = Field(..., description="Environmental metric key (e.g. pm25, temperature)")
    unit: str = Field(..., description="Measurement unit (e.g. µg/m³, °C)")
    confidence_score: Optional[float] = Field(
        None, description="Forecast confidence score (0.0 - 1.0) based on sample size, fit, and horizon"
    )
    lower_bound: Optional[float] = Field(
        None, description="Lower prediction bound for the confidence interval"
    )
    upper_bound: Optional[float] = Field(
        None, description="Upper prediction bound for the confidence interval"
    )


class ForecastResponse(BaseModel):
    """Response schema for GET /api/v1/forecast/{location}."""
    location: str = Field(..., description="Monitored location name")
    metric: str = Field(..., description="Environmental metric being forecast")
    unit: str = Field(..., description="Measurement unit for the metric")
    has_data: bool = Field(
        ..., description="Whether sufficient historical data was available for forecasting"
    )
    horizon: int = Field(..., description="Number of future data points forecast")
    data_points_used: int = Field(
        ..., description="Number of historical readings used to fit the trend model"
    )
    interval_seconds: Optional[int] = Field(
        None, description="Estimated median interval between readings (seconds)"
    )
    method: str = Field(
        "weighted_linear_regression",
        description="Forecasting method applied. Default: 'weighted_linear_regression' with exponential recency weighting and prediction intervals.",
    )
    confidence_level: Optional[float] = Field(
        0.95, description="Nominal confidence level for prediction bounds (e.g. 0.95 for 95% CI)"
    )
    average_confidence: Optional[float] = Field(
        None, description="Average confidence score across the forecast horizon (0.0 - 1.0)"
    )
    forecast: List[ForecastDataPoint] = Field(
        default_factory=list, description="List of forecast data points ordered by ascending timestamp"
    )
    message: Optional[str] = Field(
        None, description="Informational message (e.g. insufficient data explanation)"
    )
