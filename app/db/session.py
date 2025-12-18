"""Database session factory for dependency injection."""

from __future__ import annotations

from typing import Generator

from sqlalchemy.orm import Session

from app.db.base import engine


def get_session() -> Generator[Session, None, None]:
    """Create database session for dependency injection.

    Yields:
        Database session
    """
    with Session(engine) as session:
        yield session


