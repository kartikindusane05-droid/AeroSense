"""
backend/app/schemas/predictive_insights.py
-------------------------------------------
Pydantic schemas for Phase 4E & Phase 6 — Advanced Predictive Environmental Intelligence.
"""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from app.schemas.dashboard import LatestReadingSnapshot


class PredictiveForecastSummary(BaseModel):
    """Summarized short-term trajectory for an individual environmental metric."""
    metric: str = Field(..., description="Environmental metric key (e.g. pm25, temperature)")
    unit: str = Field(..., description="Measurement unit (e.g. µg/m³, °C)")
    current_value: Optional[float] = Field(None, description="Most recently observed value")
    predicted_end_value: Optional[float] = Field(
        None, description="Predicted value at the end of the forecast horizon"
    )
    delta: Optional[float] = Field(
        None, description="Projected absolute change over the horizon (predicted - current)"
    )
    trend: str = Field(
        ..., description="Forecast trajectory: 'increasing', 'decreasing', or 'stable'"
    )
    confidence_score: Optional[float] = Field(
        None, description="Forecast confidence score (0.0 - 1.0) based on sample size and fit"
    )
    lower_bound: Optional[float] = Field(
        None, description="Lower prediction bound at horizon end"
    )
    upper_bound: Optional[float] = Field(
        None, description="Upper prediction bound at horizon end"
    )


class AnomalyIntelligenceSummary(BaseModel):
    """Summary of recent anomaly events and patterns for predictive evaluation."""
    total_anomalies: int = Field(..., description="Total anomalies recorded in recent window")
    dominant_metric: Optional[str] = Field(
        None, description="Metric with the highest historical anomaly frequency"
    )
    anomaly_trend: str = Field(
        ..., description="Anomaly temporal frequency trajectory: 'increasing', 'decreasing', or 'stable'"
    )
    peak_severity: Optional[str] = Field(
        None, description="Highest severity among recent anomalies ('low', 'medium', 'high', 'critical')"
    )


class EnvironmentalRiskScore(BaseModel):
    """Composite 0-100 Environmental Risk Score synthesizing AQI, anomalies, and forecasting."""
    score: int = Field(..., ge=0, le=100, description="Overall composite risk score (0-100)")
    category: str = Field(..., description="Risk category: 'low', 'moderate', 'high', or 'critical'")
    air_quality_factor: float = Field(..., description="Risk points from AQI and particulate levels (0-40)")
    anomaly_factor: float = Field(..., description="Risk points from anomaly frequency and severity (0-35)")
    trajectory_factor: float = Field(..., description="Risk points from short-term forecast trajectory (0-25)")
    summary: str = Field(..., description="Brief explainability breakdown of score drivers")


class PredictiveInsightsResponse(BaseModel):
    """Consolidated predictive environmental intelligence response."""
    location: str = Field(..., description="Monitored location name")
    has_data: bool = Field(
        ..., description="Whether sufficient historical data exists for predictive evaluation"
    )
    generated_at: datetime = Field(
        ..., description="Timestamp when predictive insights were generated (UTC)"
    )
    overall_condition: str = Field(
        ..., description="Overall environmental condition: 'improving', 'worsening', or 'stable'"
    )
    primary_risk: Optional[str] = Field(
        None, description="Primary identified current or projected environmental risk"
    )
    risk_severity: str = Field(
        "low", description="Overall risk severity: 'low', 'moderate', 'high', or 'critical'"
    )
    risk_score: Optional[EnvironmentalRiskScore] = Field(
        None, description="Composite 0-100 Environmental Risk Score"
    )
    outlook: str = Field(
        ..., description="Concise human-readable predictive environmental outlook narrative"
    )
    recommendation: str = Field(
        ..., description="Actionable health and activity recommendation based on current & projected state"
    )
    latest_reading: Optional[LatestReadingSnapshot] = Field(
        None, description="Snapshot of the most recent environmental reading"
    )
    forecast_summary: Dict[str, PredictiveForecastSummary] = Field(
        default_factory=dict, description="Summary of short-term metric forecasts"
    )
    anomaly_summary: Optional[AnomalyIntelligenceSummary] = Field(
        None, description="Summary of recent anomaly intelligence"
    )
    message: Optional[str] = Field(
        None, description="Informational or graceful empty-state message"
    )
