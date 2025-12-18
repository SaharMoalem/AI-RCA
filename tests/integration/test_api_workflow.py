"""Integration tests for API workflow."""

from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.models import IncidentStatus
from app.main import app


@pytest.fixture
def client(db_session, test_db_engine):
    """Create a test client with database session override."""
    # Ensure tables are created
    from app.db.base import Base
    Base.metadata.create_all(test_db_engine)
    
    # Override database dependency
    from app.api.dependencies import get_db_session
    import app.db.base as db_base_module

    def override_get_db():
        yield db_session
    
    # Patch the engine in the db.base module to use test engine
    original_engine = db_base_module.engine
    db_base_module.engine = test_db_engine

    app.dependency_overrides[get_db_session] = override_get_db

    yield TestClient(app)

    # Cleanup
    app.dependency_overrides.clear()
    db_base_module.engine = original_engine


def test_health_check(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_create_incident(client, sample_logs, sample_metrics):
    """Test creating an incident."""
    request_data = {
        "time_window_start": "2024-01-15T10:00:00Z",
        "time_window_end": "2024-01-15T11:00:00Z",
        "logs": sample_logs,
        "metrics": sample_metrics,
    }

    response = client.post("/incidents", json=request_data)
    assert response.status_code == 201

    data = response.json()
    assert "incident_id" in data
    assert data["status"] == IncidentStatus.PENDING.value
    # Timestamps may or may not have Z suffix depending on serialization
    assert data["time_window_start"].startswith("2024-01-15T10:00:00")
    assert data["time_window_end"].startswith("2024-01-15T11:00:00")


def test_get_incident(client, db_session):
    """Test getting an incident by ID."""
    from app.db.models import Incident

    # Create an incident directly in the database
    incident = Incident(
        time_window_start=datetime(2024, 1, 15, 10, 0, 0),
        time_window_end=datetime(2024, 1, 15, 11, 0, 0),
        status=IncidentStatus.PENDING,
    )
    db_session.add(incident)
    db_session.commit()
    db_session.refresh(incident)

    response = client.get(f"/incidents/{incident.incident_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["incident_id"] == incident.incident_id
    assert data["status"] == IncidentStatus.PENDING.value


def test_get_nonexistent_incident(client):
    """Test getting a non-existent incident returns 404."""
    response = client.get("/incidents/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_create_incident_validation_error(client):
    """Test creating an incident with invalid data."""
    request_data = {
        "time_window_start": "invalid-date",
        "time_window_end": "2024-01-15T11:00:00Z",
        "logs": [],
    }

    response = client.post("/incidents", json=request_data)
    assert response.status_code == 422  # Validation error


def test_get_hypotheses_endpoint(client, db_session):
    """Test getting hypotheses endpoint (placeholder)."""
    from app.db.models import Incident

    incident = Incident(
        time_window_start=datetime(2024, 1, 15, 10, 0, 0),
        time_window_end=datetime(2024, 1, 15, 11, 0, 0),
        status=IncidentStatus.COMPLETED,
    )
    db_session.add(incident)
    db_session.commit()
    db_session.refresh(incident)

    response = client.get(f"/incidents/{incident.incident_id}/hypotheses")
    assert response.status_code == 200
    # Currently returns empty list as placeholder
    assert "hypotheses" in response.json()

