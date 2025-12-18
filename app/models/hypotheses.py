"""Hypothesis response models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HypothesisResponse(BaseModel):
    """Response model for a hypothesis."""

    hypothesis_id: int
    rank: int = Field(..., description="Ranking order (1 = most likely)")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence score between 0 and 1")
    description: str = Field(..., description="Human-readable hypothesis description")
    explanation: str | None = Field(None, description="Explanation of ranking")

    model_config = {"from_attributes": True}


class HypothesisListResponse(BaseModel):
    """Response model for list of hypotheses."""

    hypotheses: list[HypothesisResponse]



