"""Custom exception classes for application error handling."""

from __future__ import annotations


class AIRCAException(Exception):
    """Base exception for all AI-RCA application errors."""

    pass


class ValidationError(AIRCAException):
    """Raised when input validation fails."""

    def __init__(self, message: str, field_errors: dict[str, list[str]] | None = None) -> None:
        """Initialize validation error.

        Args:
            message: Error message
            field_errors: Optional field-level validation errors
        """
        super().__init__(message)
        self.message = message
        self.field_errors = field_errors or {}


class NotFoundError(AIRCAException):
    """Raised when a requested resource is not found."""

    def __init__(self, resource_type: str, resource_id: str | int) -> None:
        """Initialize not found error.

        Args:
            resource_type: Type of resource (e.g., "incident", "hypothesis")
            resource_id: Identifier of the resource
        """
        message = f"{resource_type} with id {resource_id} not found"
        super().__init__(message)
        self.resource_type = resource_type
        self.resource_id = resource_id


class AnalysisError(AIRCAException):
    """Raised when analysis processing fails."""

    def __init__(self, message: str, stage: str | None = None) -> None:
        """Initialize analysis error.

        Args:
            message: Error message
            stage: Optional analysis stage where error occurred
        """
        super().__init__(message)
        self.message = message
        self.stage = stage


class StorageError(AIRCAException):
    """Raised when storage operations fail."""

    pass



