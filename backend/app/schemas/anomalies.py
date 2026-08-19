"""
backend/app/schemas/anomalies.py
---------------------------------
Pydantic schemas for environmental anomaly detection, persistence, and intelligence.
Covers Phase 4A (AnomalyRecord, AnomalyResponse), Phase 4B (StoredAnomalyRecord, StoredAnomaliesResponse),
and Phase 4C (AnomalyInsightsResponse).
"""


from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class AnomalyRecord(BaseModel):
    """Data model representing a single detected environmental anomaly."""
    metric: str = Field(..., description="Environmental metric key (e.g. pm25, pm10, aqi, temperature, humidity)")
    unit: str = Field(..., description="Measurement unit (e.g. µg/m³, °C, %, index)")
    timestamp: datetime = Field(..., description="Timestamp of the anomalous observation")
    observed_value: float = Field(..., description="Observed raw value in historical data")
    baseline: float = Field(..., description="Calculated baseline value (sample mean)")
    deviation: float = Field(..., description="Difference between observed value and baseline")
    z_score: float = Field(..., description="Calculated Z-score (standard deviations from baseline)")
    severity: str = Field(..., description="Anomaly severity level: low, medium, high, critical")
    message: str = Field(..., description="Human-readable summary of the detected anomaly")


class MetricAnomalySummary(BaseModel):
    """Statistical summary for a single analyzed environmental metric."""
    metric: str = Field(..., description="Environmental metric key")
    unit: str = Field(..., description="Measurement unit")
    sample_size: int = Field(..., description="Number of valid readings analyzed for this metric")
    mean: Optional[float] = Field(None, description="Sample mean of the metric")
    std_dev: Optional[float] = Field(None, description="Sample standard deviation")
    anomalies_detected: int = Field(..., description="Total anomalies identified for this metric")


class AnomalyResponse(BaseModel):
    """Response schema for GET /api/v1/anomalies/{location}."""
    location: str = Field(..., description="Monitored location name")
    has_data: bool = Field(..., description="Whether sufficient historical data was available for analysis")
    reading_count: int = Field(..., description="Total historical reading rows analyzed")
    anomaly_count: int = Field(..., description="Total anomalies detected across all evaluated metrics")
    threshold_z: float = Field(..., description="Z-score anomaly threshold applied")
    anomalies: List[AnomalyRecord] = Field(default_factory=list, description="List of detected anomaly records")
    metric_summaries: Dict[str, MetricAnomalySummary] = Field(
        default_factory=dict, description="Summary statistics per evaluated metric"
    )
    message: Optional[str] = Field(
        None, description="Informational message (e.g., if data is insufficient for anomaly detection)"
    )


class StoredAnomalyRecord(BaseModel):
    """Schema representing an anomaly record persisted in PostgreSQL."""
    id: int = Field(..., description="Unique anomaly record ID")
    location_name: str = Field(..., description="Monitored location name")
    country: str = Field(..., description="Country name")
    metric: str = Field(..., description="Environmental metric key")
    unit: str = Field(..., description="Measurement unit")
    timestamp: datetime = Field(..., description="Timestamp of the anomalous observation")
    observed_value: float = Field(..., description="Observed raw value")
    baseline: float = Field(..., description="Baseline sample mean")
    deviation: float = Field(..., description="Observed value deviation from baseline")
    z_score: float = Field(..., description="Z-score deviation")
    severity: str = Field(..., description="Severity tier (low, medium, high, critical)")
    message: str = Field(..., description="Human-readable anomaly description")
    created_at: datetime = Field(..., description="Timestamp when the anomaly was persisted")

    model_config = {"from_attributes": True}


class StoredAnomaliesResponse(BaseModel):
    """Response schema for GET /api/v1/anomalies/{location}/stored."""
    location: str = Field(..., description="Monitored location name")
    has_data: bool = Field(..., description="Whether persisted anomalies exist for this location")
    count: int = Field(..., description="Total stored anomalies returned")
    anomalies: List[StoredAnomalyRecord] = Field(
        default_factory=list, description="List of recent stored anomaly records"
    )
    message: Optional[str] = Field(
        None, description="Informational message"
    )


class AnomalyInsightsResponse(BaseModel):
    """Response schema for GET /api/v1/anomalies/{location}/insights."""
    location: str = Field(..., description="Monitored location name")
    has_anomalies: bool = Field(..., description="Whether stored anomalies exist for this location")
    total_anomalies: int = Field(..., description="Total count of stored anomaly records analyzed")
    frequency_by_metric: Dict[str, int] = Field(
        default_factory=dict, description="Anomaly occurrence count grouped by metric"
    )
    frequency_by_severity: Dict[str, int] = Field(
        default_factory=dict, description="Anomaly occurrence count grouped by severity level"
    )
    most_frequently_anomalous_metric: Optional[str] = Field(
        None, description="Metric with the highest number of anomaly events"
    )
    most_severe_anomaly: Optional[StoredAnomalyRecord] = Field(
        None, description="The most severe anomaly recorded (by severity tier / z-score magnitude)"
    )
    most_recent_anomaly: Optional[StoredAnomalyRecord] = Field(
        None, description="The most recently recorded anomaly event"
    )
    trend: str = Field(
        "stable", description="Anomaly trend trajectory: increasing, decreasing, or stable"
    )
    summary: str = Field(..., description="Human-readable anomaly intelligence summary")


