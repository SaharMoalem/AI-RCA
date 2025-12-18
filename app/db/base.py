"""SQLAlchemy declarative base and database configuration."""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from app.core.config import get_settings

settings = get_settings()

# Create engine
database_url = settings.database_url

# For SQLite, ensure the directory exists before creating the database
if database_url.startswith("sqlite:///"):
    from pathlib import Path
    
    # Extract file path from SQLite URL
    db_path = database_url.replace("sqlite:///", "")
    if db_path != ":memory:":
        db_file = Path(db_path)
        # Create parent directory if it doesn't exist
        db_file.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    database_url,
    echo=False,
    connect_args={"check_same_thread": False},  # Required for SQLite
)


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


def init_db() -> None:
    """Initialize database by creating all tables."""
    from app.db import models  # noqa: F401
    
    Base.metadata.create_all(engine)

