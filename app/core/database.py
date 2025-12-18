"""Database engine configuration - DEPRECATED: Use app.db.base instead."""

from __future__ import annotations

# Import from new base module for backwards compatibility
from app.db.base import Base, engine, init_db  # noqa: F401

