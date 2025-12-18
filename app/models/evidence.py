"""Evidence response models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.db.models import EvidenceType


class LogClusterEvidence(BaseModel):
    """Log cluster evidence item."""

    cluster_id: int
    cluster_label: str
    log_count: int
    representative_log: str

    model_config = {"from_attributes": True}


class MetricAnomalyEvidence(BaseModel):
    """Metric anomaly evidence item."""

    anomaly_id: int
    metric_name: str
    anomaly_start: datetime
    anomaly_end: datetime
    severity: float = Field(..., ge=0.0, le=1.0)
    description: str

    model_config = {"from_attributes": True}


class EvidenceLinkResponse(BaseModel):
    """Evidence link response model."""

    evidence_link_id: int
    evidence_type: EvidenceType
    log_cluster: LogClusterEvidence | None = None
    metric_anomaly: MetricAnomalyEvidence | None = None
    relevance_score: float = Field(..., ge=0.0, le=1.0)

    model_config = {"from_attributes": True}


class EvidenceResponse(BaseModel):
    """Response model for evidence supporting a hypothesis."""

    hypothesis_id: int
    evidence_links: list[EvidenceLinkResponse]



