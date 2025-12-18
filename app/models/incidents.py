"""Incident request and response models."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.db.models import IncidentStatus


class IncidentCreateRequest(BaseModel):
    """Request model for creating an incident analysis."""

    time_window_start: datetime = Field(..., description="Start of time window for analysis")
    time_window_end: datetime = Field(..., description="End of time window for analysis")
    logs: list[dict[str, Any]] = Field(..., description="Log entries in JSON format")
    metrics: list[dict[str, Any]] | None = Field(
        None,
        description="Metric data points (CSV or JSON format)",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "time_window_start": "2024-01-15T10:00:00Z",
                    "time_window_end": "2024-01-15T11:00:00Z",
                    "logs": [{"timestamp": "2024-01-15T10:05:00Z", "level": "ERROR", "message": "Connection failed"}],
                    "metrics": [{"timestamp": "2024-01-15T10:05:00Z", "cpu": 95.0, "memory": 80.0}],
                }
            ]
        }
    }


class IncidentResponse(BaseModel):
    """Response model for incident information."""

    incident_id: int
    created_at: datetime
    updated_at: datetime
    status: IncidentStatus
    time_window_start: datetime
    time_window_end: datetime
    error_message: str | None = None

    model_config = {"from_attributes": True}


class IncidentStatusResponse(BaseModel):
    """Response model for incident status."""

    incident_id: int
    status: IncidentStatus
    error_message: str | None = None

    model_config = {"from_attributes": True}

