"""Unit tests for anomaly detection service."""

from __future__ import annotations

import pytest


def test_anomaly_detection_service_initialization(anomaly_detection_service):
    """Test anomaly detection service initialization."""
    assert anomaly_detection_service.contamination == 0.2
    assert anomaly_detection_service.random_state == 42


def test_detect_anomalies_basic(anomaly_detection_service, sample_metrics):
    """Test basic anomaly detection functionality."""
    anomalies = anomaly_detection_service.detect_anomalies(sample_metrics)

    assert isinstance(anomalies, list)

    # Verify anomaly structure
    for anomaly in anomalies:
        assert hasattr(anomaly, "metric_name")
        assert hasattr(anomaly, "anomaly_start")
        assert hasattr(anomaly, "anomaly_end")
        assert hasattr(anomaly, "severity")
        assert hasattr(anomaly, "description")
        assert hasattr(anomaly, "affected_values")
        assert hasattr(anomaly, "indices")
        assert 0.0 <= anomaly.severity <= 1.0
        assert len(anomaly.affected_values) > 0
        assert len(anomaly.indices) > 0


def test_detect_anomalies_empty_list(anomaly_detection_service):
    """Test anomaly detection with empty metrics list."""
    anomalies = anomaly_detection_service.detect_anomalies([])
    assert anomalies == []


def test_detect_anomalies_specific_metric_fields(anomaly_detection_service):
    """Test anomaly detection with specific metric fields."""
    metrics = [
        {"timestamp": "2024-01-15T10:00:00Z", "cpu": 50.0, "memory": 60.0},
        {"timestamp": "2024-01-15T10:01:00Z", "cpu": 95.0, "memory": 90.0},
        {"timestamp": "2024-01-15T10:02:00Z", "cpu": 48.0, "memory": 62.0},
    ]

    anomalies = anomaly_detection_service.detect_anomalies(metrics, metric_fields=["cpu"])
    assert isinstance(anomalies, list)
    # Should detect anomalies in cpu field
    for anomaly in anomalies:
        assert anomaly.metric_name == "cpu"


def test_group_consecutive_indices(anomaly_detection_service):
    """Test grouping of consecutive indices."""
    import numpy as np

    indices = np.array([1, 2, 3, 5, 6, 10])
    groups = anomaly_detection_service._group_consecutive_indices(indices)

    assert len(groups) == 3  # [1,2,3], [5,6], [10]
    assert [1, 2, 3] in groups
    assert [5, 6] in groups
    assert [10] in groups


def test_identify_metric_fields(anomaly_detection_service):
    """Test identification of metric fields."""
    import pandas as pd

    df = pd.DataFrame(
        {
            "timestamp": ["2024-01-15T10:00:00Z", "2024-01-15T10:01:00Z"],
            "cpu": [50.0, 60.0],
            "memory": [60.0, 70.0],
            "status": ["ok", "ok"],  # String field, should be excluded
        }
    )

    fields = anomaly_detection_service._identify_metric_fields(df, "timestamp")
    assert "cpu" in fields
    assert "memory" in fields
    assert "timestamp" not in fields
    assert "status" not in fields


