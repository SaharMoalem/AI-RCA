"""Unit tests for report generation service."""

from __future__ import annotations

from datetime import datetime

import pytest

from app.db.models import EvidenceType, IncidentStatus
from app.services.analysis.report_generation import ReportGenerationService


@pytest.fixture
def report_service():
    """Create report generation service instance."""
    return ReportGenerationService()


@pytest.fixture
def sample_incident():
    """Create a sample incident model - using a simple class that matches the interface."""
    class MockIncident:
        def __init__(self):
            self.incident_id = 1
            self.created_at = datetime(2024, 1, 15, 10, 0, 0)
            self.updated_at = datetime(2024, 1, 15, 10, 5, 0)
            class MockStatus:
                value = "completed"
            self.status = MockStatus()
            self.time_window_start = datetime(2024, 1, 15, 9, 0, 0)
            self.time_window_end = datetime(2024, 1, 15, 11, 0, 0)
            self.error_message = None

    return MockIncident()


@pytest.fixture
def sample_hypotheses():
    """Create sample hypotheses - using a simple class that matches the interface."""
    class MockHypothesis:
        def __init__(self, hypothesis_id, incident_id, rank, confidence_score, description, explanation):
            self.hypothesis_id = hypothesis_id
            self.incident_id = incident_id
            self.rank = rank
            self.confidence_score = confidence_score
            self.description = description
            self.explanation = explanation

    return [
        MockHypothesis(
            hypothesis_id=1,
            incident_id=1,
            rank=1,
            confidence_score=0.9,
            description="Database connection issue",
            explanation="High number of database connection errors detected",
        ),
        MockHypothesis(
            hypothesis_id=2,
            incident_id=1,
            rank=2,
            confidence_score=0.6,
            description="Memory exhaustion",
            explanation="Memory usage spike detected",
        ),
    ]


@pytest.fixture
def sample_evidence_by_hypothesis():
    """Create sample evidence grouped by hypothesis."""
    return {
        1: [
            {
                "evidence_type": EvidenceType.LOG_CLUSTER.value,
                "log_cluster_id": 1,
                "metric_anomaly_id": None,
                "timeline_event_id": None,
                "relevance_score": 1.0,
            },
        ],
        2: [
            {
                "evidence_type": EvidenceType.METRIC_ANOMALY.value,
                "log_cluster_id": None,
                "metric_anomaly_id": 1,
                "timeline_event_id": None,
                "relevance_score": 0.8,
            },
        ],
    }


@pytest.fixture
def sample_timeline_events():
    """Create sample timeline events."""
    return [
        {
            "timestamp": "2024-01-15T09:00:00",
            "event_type": "incident_created",
            "description": "Incident analysis started",
        },
        {
            "timestamp": "2024-01-15T09:30:00",
            "event_type": "log_cluster",
            "description": "Log cluster: database_error (10 logs)",
        },
        {
            "timestamp": "2024-01-15T10:00:00",
            "event_type": "metric_anomaly",
            "description": "Metric anomaly: database_connections",
        },
    ]


def test_generate_report_with_hypotheses(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test report generation with hypotheses."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        sample_timeline_events,
    )

    assert report
    assert "# Incident Analysis Report" in report
    assert "**Incident ID:** 1" in report or "Incident ID" in report
    assert "Database connection issue" in report
    assert "Memory exhaustion" in report
    assert "Timeline Analysis" in report
    assert "Recommendations" in report


def test_generate_report_without_hypotheses(
    report_service,
    sample_incident,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test report generation without hypotheses."""
    report = report_service.generate_report(
        sample_incident,
        [],
        {},
        sample_timeline_events,
    )

    assert report
    assert "# Incident Analysis Report" in report
    assert "No hypotheses were generated" in report or "No hypotheses generated" in report


def test_generate_report_includes_confidence_scores(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test that report includes confidence scores."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        sample_timeline_events,
    )

    # Check for confidence score representation (90.00% format)
    assert "90.00%" in report or "90%" in report or "0.90" in report  # Top hypothesis confidence


def test_generate_report_includes_timeline(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test that report includes timeline."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        sample_timeline_events,
    )

    assert "Timeline Analysis" in report
    assert "Incident analysis started" in report
    assert "database_error" in report or "database_connections" in report


def test_generate_report_includes_evidence(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test that report includes evidence."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        sample_timeline_events,
    )

    assert "Supporting Evidence" in report or "Evidence" in report


def test_generate_report_includes_recommendations(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test that report includes recommendations."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        sample_timeline_events,
    )

    assert "Recommendations" in report
    assert "Database connection issue" in report  # Top hypothesis should be recommended


def test_generate_report_with_empty_timeline(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
):
    """Test report generation with empty timeline."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        [],
    )

    assert report
    assert "Timeline Analysis" in report
    # Should handle empty timeline gracefully


def test_generate_report_incident_metadata(
    report_service,
    sample_incident,
    sample_hypotheses,
    sample_evidence_by_hypothesis,
    sample_timeline_events,
):
    """Test that report includes incident metadata."""
    report = report_service.generate_report(
        sample_incident,
        sample_hypotheses,
        sample_evidence_by_hypothesis,
        sample_timeline_events,
    )

    assert "**Incident ID:** 1" in report or "Incident ID" in report
    assert "Status:" in report and ("completed" in report.lower() or "COMPLETED" in report)
    assert "2024-01-15" in report  # Date should appear

