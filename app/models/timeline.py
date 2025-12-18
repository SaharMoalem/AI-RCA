"""Timeline response models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TimelineEvent(BaseModel):
    """Timeline event model."""

    event_id: int | None = None
    timestamp: datetime
    event_type: str = Field(..., description="Type of event (log, metric, etc.)")
    description: str
    source: str = Field(..., description="Source of the event")

    model_config = {"from_attributes": True}


class TimelineResponse(BaseModel):
    """Response model for timeline analysis."""

    incident_id: int
    events: list[TimelineEvent] = Field(..., description="Chronological sequence of events")



