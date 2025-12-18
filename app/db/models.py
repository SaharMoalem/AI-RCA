"""SQLAlchemy database models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from collections.abc import Sequence


class IncidentStatus(str, Enum):
    """Incident analysis status values."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class EvidenceType(str, Enum):
    """Evidence link types."""

    LOG_CLUSTER = "log_cluster"
    METRIC_ANOMALY = "metric_anomaly"
    TIMELINE_EVENT = "timeline_event"


class Incident(Base):
    """Incident analysis job model."""

    __tablename__ = "incidents"

    incident_id: Mapped[int | None] = mapped_column(primary_key=True, default=None)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, server_default=func.utcnow())
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow, server_default=func.utcnow())
    status: Mapped[IncidentStatus] = mapped_column(default=IncidentStatus.PENDING)
    time_window_start: Mapped[datetime]
    time_window_end: Mapped[datetime]
    logs_path: Mapped[str | None] = mapped_column(default=None)
    metrics_path: Mapped[str | None] = mapped_column(default=None)
    error_message: Mapped[str | None] = mapped_column(default=None)

    # Relationships
    hypotheses: Mapped[list["Hypothesis"]] = relationship(back_populates="incident", lazy="selectin")
    log_clusters: Mapped[list["LogCluster"]] = relationship(back_populates="incident", lazy="selectin")
    metric_anomalies: Mapped[list["MetricAnomaly"]] = relationship(back_populates="incident", lazy="selectin")


class Hypothesis(Base):
    """Root-cause hypothesis model."""

    __tablename__ = "hypotheses"

    hypothesis_id: Mapped[int | None] = mapped_column(primary_key=True, default=None)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.incident_id"))
    rank: Mapped[int]
    confidence_score: Mapped[float] = mapped_column()  # 0.0 to 1.0
    description: Mapped[str]
    explanation: Mapped[str | None] = mapped_column(default=None)

    # Relationships
    incident: Mapped["Incident"] = relationship(back_populates="hypotheses")
    evidence_links: Mapped[list["EvidenceLink"]] = relationship(back_populates="hypothesis", lazy="selectin")


class LogCluster(Base):
    """Log cluster model."""

    __tablename__ = "log_clusters"

    cluster_id: Mapped[int | None] = mapped_column(primary_key=True, default=None)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.incident_id"))
    cluster_label: Mapped[str]
    log_count: Mapped[int]
    representative_log: Mapped[str]
    cluster_path: Mapped[str | None] = mapped_column(default=None)

    # Relationships
    incident: Mapped["Incident"] = relationship(back_populates="log_clusters")
    evidence_links: Mapped[list["EvidenceLink"]] = relationship(back_populates="log_cluster", lazy="selectin")


class MetricAnomaly(Base):
    """Metric anomaly model."""

    __tablename__ = "metric_anomalies"

    anomaly_id: Mapped[int | None] = mapped_column(primary_key=True, default=None)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.incident_id"))
    metric_name: Mapped[str]
    anomaly_start: Mapped[datetime]
    anomaly_end: Mapped[datetime]
    severity: Mapped[float] = mapped_column()  # 0.0 to 1.0
    description: Mapped[str]
    anomaly_path: Mapped[str | None] = mapped_column(default=None)

    # Relationships
    incident: Mapped["Incident"] = relationship(back_populates="metric_anomalies")
    evidence_links: Mapped[list["EvidenceLink"]] = relationship(back_populates="metric_anomaly", lazy="selectin")


class EvidenceLink(Base):
    """Evidence link connecting hypotheses to supporting evidence."""

    __tablename__ = "evidence_links"

    evidence_link_id: Mapped[int | None] = mapped_column(primary_key=True, default=None)
    hypothesis_id: Mapped[int] = mapped_column(ForeignKey("hypotheses.hypothesis_id"))
    evidence_type: Mapped[EvidenceType]
    log_cluster_id: Mapped[int | None] = mapped_column(ForeignKey("log_clusters.cluster_id"), default=None)
    metric_anomaly_id: Mapped[int | None] = mapped_column(ForeignKey("metric_anomalies.anomaly_id"), default=None)
    timeline_event_id: Mapped[int | None] = mapped_column(default=None)
    relevance_score: Mapped[float] = mapped_column(default=1.0)

    # Relationships
    hypothesis: Mapped["Hypothesis"] = relationship(back_populates="evidence_links")
    log_cluster: Mapped["LogCluster | None"] = relationship(back_populates="evidence_links")
    metric_anomaly: Mapped["MetricAnomaly | None"] = relationship(back_populates="evidence_links")

