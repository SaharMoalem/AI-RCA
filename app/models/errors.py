"""Error response models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Standard error response model."""

    detail: str = Field(..., description="Error message")
    code: str | None = Field(None, description="Error code")
    field_errors: dict[str, list[str]] | None = Field(
        None,
        description="Field-level validation errors",
    )

    model_config = {"json_schema_extra": {"examples": [{"detail": "Resource not found", "code": "NOT_FOUND"}]}}


class FieldError(BaseModel):
    """Field validation error model."""

    field: str
    errors: list[str]



