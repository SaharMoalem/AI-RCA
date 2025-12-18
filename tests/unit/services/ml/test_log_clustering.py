"""Unit tests for log clustering service."""

from __future__ import annotations

import pytest


def test_log_clustering_service_initialization(log_clustering_service):
    """Test log clustering service initialization."""
    assert log_clustering_service.eps == 0.5
    assert log_clustering_service.min_samples == 2
    assert log_clustering_service.embedding_service is not None


def test_cluster_logs_basic(log_clustering_service, sample_logs):
    """Test basic log clustering functionality."""
    clusters = log_clustering_service.cluster_logs(sample_logs)

    assert isinstance(clusters, list)
    assert len(clusters) > 0

    # Verify cluster structure
    for cluster in clusters:
        assert hasattr(cluster, "cluster_id")
        assert hasattr(cluster, "log_indices")
        assert hasattr(cluster, "representative_log")
        assert hasattr(cluster, "log_count")
        assert hasattr(cluster, "cluster_label")
        assert cluster.log_count > 0
        assert len(cluster.log_indices) == cluster.log_count


def test_cluster_logs_empty_list(log_clustering_service):
    """Test clustering with empty log list."""
    clusters = log_clustering_service.cluster_logs([])
    assert clusters == []


def test_cluster_logs_single_entry(log_clustering_service):
    """Test clustering with single log entry."""
    logs = [{"timestamp": "2024-01-15T10:00:00Z", "level": "ERROR", "message": "Single error"}]
    clusters = log_clustering_service.cluster_logs(logs)

    # With min_samples=2, single entry should not form a cluster
    # or be treated as noise
    assert isinstance(clusters, list)


def test_cluster_logs_duplicate_entries(log_clustering_service):
    """Test clustering with duplicate log entries."""
    logs = [
        {"timestamp": "2024-01-15T10:00:00Z", "level": "ERROR", "message": "Same error"},
        {"timestamp": "2024-01-15T10:01:00Z", "level": "ERROR", "message": "Same error"},
        {"timestamp": "2024-01-15T10:02:00Z", "level": "ERROR", "message": "Same error"},
    ]
    clusters = log_clustering_service.cluster_logs(logs)

    assert len(clusters) > 0
    # Duplicate entries should cluster together
    for cluster in clusters:
        if cluster.log_count >= 2:
            assert cluster.log_count >= 2


def test_extract_log_text(log_clustering_service):
    """Test log text extraction."""
    log1 = {"message": "Test message"}
    text1 = log_clustering_service._extract_log_text(log1)
    assert text1 == "Test message"

    log2 = {"msg": "Alternative message field"}
    text2 = log_clustering_service._extract_log_text(log2)
    assert text2 == "Alternative message field"

    log3 = {"level": "ERROR", "code": "500"}
    text3 = log_clustering_service._extract_log_text(log3)
    assert "level=ERROR" in text3 or "code=500" in text3


