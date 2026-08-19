"""
backend/app/models/environmental_anomaly.py
---------------------------------------------
SQLAlchemy 2.x ORM model for persisted environmental anomaly events.
Represents a statistically anomalous observation detected in historical readings.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Integer,
    String,
    Float,
    DateTime,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EnvironmentalAnomaly(Base):
    """
    SQLAlchemy ORM model representing persisted environmental anomaly events in PostgreSQL.
    Table: environmental_anomalies
    """

    __tablename__ = "environmental_anomalies"

    # Primary key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Location Metadata
    location_name: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False, default="India")

    # Anomaly Characteristics
    metric: Mapped[str] = mapped_column(String(50), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Statistical Measures
    observed_value: Mapped[float] = mapped_column(Float, nullable=False)
    baseline: Mapped[float] = mapped_column(Float, nullable=False)
    deviation: Mapped[float] = mapped_column(Float, nullable=False)
    z_score: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    # Record Audit Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        # Prevent duplicate anomaly events for the exact same observation timestamp and metric
        UniqueConstraint(
            "location_name",
            "timestamp",
            "metric",
            name="uq_environmental_anomalies_location_timestamp_metric",
        ),
        # Index for fast location-based anomaly queries
        Index(
            "ix_environmental_anomalies_location_timestamp",
            "location_name",
            "timestamp",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<EnvironmentalAnomaly(id={self.id}, location='{self.location_name}', "
            f"metric='{self.metric}', z_score={self.z_score}, severity='{self.severity}')>"
        )
