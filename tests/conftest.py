"""Pytest configuration and fixtures."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Generator

import pytest
from sqlalchemy.orm import Session
from sqlalchemy import create_engine

from app.db.base import Base
from app.db.models import Incident


@pytest.fixture(scope="session")
def test_db_engine():
    """Create a test database engine."""
    import tempfile
    
    # Import models to register them with Base
    from app.db import models  # noqa: F401
    
    # Use temporary file-based SQLite for tests (in-memory doesn't work across connections)
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
    
    test_engine = create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        connect_args={"check_same_thread": False},  # Allow multi-threaded access
    )
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)
    
    # Clean up temp file
    import os
    try:
        os.unlink(db_path)
    except OSError:
        pass


@pytest.fixture
def db_session(test_db_engine):
    """Create a database session for tests."""
    with Session(test_db_engine) as session:
        yield session
        session.rollback()


@pytest.fixture
def sample_logs() -> list[dict]:
    """Sample log entries for testing."""
    return [
        {"timestamp": "2024-01-15T10:00:00Z", "level": "ERROR", "message": "Connection failed"},
        {"timestamp": "2024-01-15T10:01:00Z", "level": "ERROR", "message": "Connection failed"},
        {"timestamp": "2024-01-15T10:02:00Z", "level": "INFO", "message": "Service started"},
        {"timestamp": "2024-01-15T10:03:00Z", "level": "ERROR", "message": "Connection timeout"},
        {"timestamp": "2024-01-15T10:04:00Z", "level": "WARNING", "message": "High memory usage"},
    ]


@pytest.fixture
def sample_metrics() -> list[dict]:
    """Sample metric data points for testing."""
    return [
        {"timestamp": "2024-01-15T10:00:00Z", "cpu": 45.0, "memory": 60.0},
        {"timestamp": "2024-01-15T10:01:00Z", "cpu": 50.0, "memory": 65.0},
        {"timestamp": "2024-01-15T10:02:00Z", "cpu": 95.0, "memory": 90.0},  # Anomaly
        {"timestamp": "2024-01-15T10:03:00Z", "cpu": 98.0, "memory": 92.0},  # Anomaly
        {"timestamp": "2024-01-15T10:04:00Z", "cpu": 48.0, "memory": 62.0},
    ]


@pytest.fixture
def temp_storage():
    """Create a temporary storage manager for tests."""
    from app.storage.manager import ArtifactStorageManager
    with tempfile.TemporaryDirectory() as tmpdir:
        storage_root = Path(tmpdir) / "artifacts"
        storage_manager = ArtifactStorageManager(storage_root=storage_root)
        yield storage_manager


@pytest.fixture
def embedding_service():
    """Create an embedding service for tests (lazy import to avoid slow startup)."""
    from app.services.ml.embeddings import EmbeddingService
    return EmbeddingService()


@pytest.fixture
def log_clustering_service(embedding_service):
    """Create a log clustering service for tests (lazy import to avoid slow startup)."""
    from app.services.ml.log_clustering import LogClusteringService
    return LogClusteringService(embedding_service=embedding_service, eps=0.5, min_samples=2)


@pytest.fixture
def anomaly_detection_service():
    """Create an anomaly detection service for tests (lazy import to avoid slow startup)."""
    from app.services.ml.anomaly_detection import AnomalyDetectionService
    return AnomalyDetectionService(contamination=0.2, random_state=42)


@pytest.fixture
def sample_incident(db_session):
    """Create a sample incident in the database."""
    from datetime import datetime

    from app.db.models import IncidentStatus

    incident = Incident(
        time_window_start=datetime(2024, 1, 15, 10, 0, 0),
        time_window_end=datetime(2024, 1, 15, 11, 0, 0),
        status=IncidentStatus.PENDING,
    )
    db_session.add(incident)
    db_session.commit()
    db_session.refresh(incident)
    return incident

