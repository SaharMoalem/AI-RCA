"""FastAPI dependency injection helpers."""

from __future__ import annotations

from typing import Generator

from sqlalchemy.orm import Session

from app.db.session import get_session


def get_db_session() -> Generator[Session, None, None]:
    """Get database session dependency.

    Yields:
        Database session
    """
    yield from get_session()


