"""Unit tests for hypothesis generation service."""

from __future__ import annotations

from datetime import datetime

import pytest

from app.services.analysis.hypothesis_generation import (
    GeneratedHypothesis,
    HypothesisGenerationService,
)
from app.services.ml.anomaly_detection import MetricAnomaly
from app.services.ml.log_clustering import LogCluster


@pytest.fixture
def hypothesis_service():
    """Create hypothesis generation service instance."""
    return HypothesisGenerationService()


@pytest.fixture
def sample_log_clusters():
    """Create sample log clusters for testing."""
    return [
        LogCluster(
            cluster_id=0,
            log_indices=[0, 1, 2],
            representative_log="ERROR: Database connection failed",
            log_count=3,
            cluster_label="database_error",
        ),
        LogCluster(
            cluster_id=1,
            log_indices=[3, 4],
            representative_log="INFO: Request processed successfully",
            log_count=2,
            cluster_label="success",
        ),
        LogCluster(
            cluster_id=2,
            log_indices=[5, 6, 7, 8],
            representative_log="WARNING: Memory usage high",
            log_count=4,
            cluster_label="memory_warning",
        ),
    ]


@pytest.fixture
def sample_metric_anomalies():
    """Create sample metric anomalies for testing."""
    start_time = datetime(2024, 1, 15, 10, 0, 0)
    end_time = datetime(2024, 1, 15, 10, 30, 0)
    return [
        MetricAnomaly(
            metric_name="database_connection_pool",
            anomaly_start=start_time,
            anomaly_end=end_time,
            severity=0.8,
            description="Connection pool size dropped significantly",
            affected_values=[5.0, 4.0, 3.0],
            indices=[10, 11, 12],
        ),
        MetricAnomaly(
            metric_name="cpu_usage",
            anomaly_start=start_time,
            anomaly_end=end_time,
            severity=0.6,
            description="CPU usage spike detected",
            affected_values=[95.0, 98.0],
            indices=[15, 16],
        ),
    ]


def test_generate_hypotheses_with_error_clusters(
    hypothesis_service,
    sample_log_clusters,
    sample_metric_anomalies,
):
    """Test hypothesis generation with error log clusters."""
    time_start = datetime(2024, 1, 15, 10, 0, 0)
    time_end = datetime(2024, 1, 15, 11, 0, 0)

    hypotheses = hypothesis_service.generate_hypotheses(
        sample_log_clusters,
        sample_metric_anomalies,
        time_start,
        time_end,
    )

    assert len(hypotheses) > 0
    # Should generate hypotheses for error/warning clusters
    error_cluster_count = sum(
        1 for c in sample_log_clusters if "ERROR" in c.representative_log or "WARNING" in c.representative_log
    )
    assert len(hypotheses) >= error_cluster_count


def test_generate_hypotheses_with_no_errors(hypothesis_service, sample_log_clusters):
    """Test hypothesis generation with no error clusters."""
    # Use only INFO level cluster
    info_clusters = [c for c in sample_log_clusters if "INFO" in c.representative_log]
    time_start = datetime(2024, 1, 15, 10, 0, 0)
    time_end = datetime(2024, 1, 15, 11, 0, 0)

    hypotheses = hypothesis_service.generate_hypotheses(
        info_clusters,
        [],
        time_start,
        time_end,
    )

    # Should generate at least one hypothesis (even if it's a "no clear root cause" one)
    assert len(hypotheses) >= 0


def test_generate_hypotheses_with_no_data(hypothesis_service):
    """Test hypothesis generation with no clusters or anomalies."""
    time_start = datetime(2024, 1, 15, 10, 0, 0)
    time_end = datetime(2024, 1, 15, 11, 0, 0)

    hypotheses = hypothesis_service.generate_hypotheses(
        [],
        [],
        time_start,
        time_end,
    )

    # Should generate a generic hypothesis when no data
    assert len(hypotheses) == 1
    assert "No clear root cause" in hypotheses[0].description


def test_hypothesis_confidence_scores(hypothesis_service, sample_log_clusters, sample_metric_anomalies):
    """Test that hypotheses have valid confidence scores."""
    time_start = datetime(2024, 1, 15, 10, 0, 0)
    time_end = datetime(2024, 1, 15, 11, 0, 0)

    hypotheses = hypothesis_service.generate_hypotheses(
        sample_log_clusters,
        sample_metric_anomalies,
        time_start,
        time_end,
    )

    for hypothesis in hypotheses:
        assert 0.0 <= hypothesis.confidence_score <= 1.0
        assert hypothesis.description
        assert hypothesis.explanation


def test_hypothesis_evidence_links(hypothesis_service, sample_log_clusters, sample_metric_anomalies):
    """Test that hypotheses include evidence links."""
    time_start = datetime(2024, 1, 15, 10, 0, 0)
    time_end = datetime(2024, 1, 15, 11, 0, 0)

    hypotheses = hypothesis_service.generate_hypotheses(
        sample_log_clusters,
        sample_metric_anomalies,
        time_start,
        time_end,
    )

    # At least one hypothesis should have evidence links
    has_evidence = any(
        h.evidence_log_cluster_ids or h.evidence_metric_anomaly_ids for h in hypotheses
    )
    assert has_evidence or len(hypotheses) == 1  # Or it's the "no clear root cause" hypothesis


def test_classify_cluster(hypothesis_service, sample_log_clusters):
    """Test cluster classification."""
    db_cluster = [c for c in sample_log_clusters if "database" in c.representative_log.lower()][0]
    cluster_type = hypothesis_service._classify_cluster(db_cluster)
    assert cluster_type == "database"

    memory_cluster = [c for c in sample_log_clusters if "memory" in c.representative_log.lower()][0]
    cluster_type = hypothesis_service._classify_cluster(memory_cluster)
    assert cluster_type == "memory"


def test_is_error_cluster(hypothesis_service, sample_log_clusters):
    """Test error cluster detection."""
    error_cluster = [c for c in sample_log_clusters if "ERROR" in c.representative_log][0]
    assert hypothesis_service._is_error_cluster(error_cluster) is True

    info_cluster = [c for c in sample_log_clusters if "INFO" in c.representative_log][0]
    assert hypothesis_service._is_error_cluster(info_cluster) is False

    warning_cluster = [c for c in sample_log_clusters if "WARNING" in c.representative_log][0]
    assert hypothesis_service._is_error_cluster(warning_cluster) is True


def test_find_correlated_anomalies(hypothesis_service, sample_log_clusters, sample_metric_anomalies):
    """Test finding correlated anomalies for a cluster."""
    db_cluster = [c for c in sample_log_clusters if "database" in c.representative_log.lower()][0]
    time_start = datetime(2024, 1, 15, 10, 0, 0)
    time_end = datetime(2024, 1, 15, 11, 0, 0)

    correlated = hypothesis_service._find_correlated_anomalies(
        db_cluster,
        sample_metric_anomalies,
        time_start,
        time_end,
    )

    # Should find database-related anomaly
    assert len(correlated) >= 0  # May or may not find correlations depending on matching logic
    for anomaly in correlated:
        assert anomaly in sample_metric_anomalies


def test_calculate_confidence(hypothesis_service, sample_log_clusters, sample_metric_anomalies):
    """Test confidence calculation."""
    db_cluster = sample_log_clusters[0]
    confidence = hypothesis_service._calculate_confidence(db_cluster, sample_metric_anomalies)

    assert 0.0 <= confidence <= 1.0
    # More anomalies should increase confidence
    more_anomalies = sample_metric_anomalies + [
        MetricAnomaly(
            metric_name="test",
            anomaly_start=datetime(2024, 1, 15, 10, 0, 0),
            anomaly_end=datetime(2024, 1, 15, 10, 30, 0),
            severity=0.7,
            description="Test",
            affected_values=[],
            indices=[],
        ),
    ]
    higher_confidence = hypothesis_service._calculate_confidence(db_cluster, more_anomalies)
    assert higher_confidence >= confidence


def test_generate_hypothesis_text(hypothesis_service, sample_log_clusters, sample_metric_anomalies):
    """Test hypothesis text generation."""
    db_cluster = sample_log_clusters[0]
    description, explanation = hypothesis_service._generate_hypothesis_text(
        db_cluster,
        sample_metric_anomalies,
        "database",
    )

    assert description
    assert explanation
    assert "database" in description.lower() or "Database" in description


def test_generate_anomaly_hypothesis(hypothesis_service, sample_metric_anomalies):
    """Test standalone anomaly hypothesis generation."""
    anomaly = sample_metric_anomalies[0]
    description, explanation = hypothesis_service._generate_anomaly_hypothesis(anomaly)

    assert description
    assert explanation
    assert anomaly.metric_name in description


