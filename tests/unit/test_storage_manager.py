"""Unit tests for storage manager."""

from __future__ import annotations

import pytest

from app.core.exceptions import StorageError


def test_storage_manager_initialization(temp_storage: ArtifactStorageManager):
    """Test storage manager initialization."""
    assert temp_storage.storage_root.exists()
    assert (temp_storage.storage_root / "logs").exists()
    assert (temp_storage.storage_root / "metrics").exists()
    assert (temp_storage.storage_root / "clusters").exists()
    assert (temp_storage.storage_root / "reports").exists()


def test_save_and_load_logs(temp_storage: ArtifactStorageManager, sample_logs: list[dict]):
    """Test saving and loading logs."""
    incident_id = 1
    log_path = temp_storage.save_logs(incident_id, sample_logs)
    assert log_path.exists()

    loaded_logs = temp_storage.load_logs(incident_id)
    assert len(loaded_logs) == len(sample_logs)
    assert loaded_logs == sample_logs


def test_save_and_load_metrics(temp_storage: ArtifactStorageManager, sample_metrics: list[dict]):
    """Test saving and loading metrics."""
    incident_id = 1
    metric_path = temp_storage.save_metrics(incident_id, sample_metrics)
    assert metric_path.exists()

    loaded_metrics = temp_storage.load_metrics(incident_id)
    assert len(loaded_metrics) == len(sample_metrics)
    assert loaded_metrics == sample_metrics


def test_load_nonexistent_logs(temp_storage: ArtifactStorageManager):
    """Test loading non-existent logs raises error."""
    with pytest.raises(StorageError, match="Log file not found"):
        temp_storage.load_logs(999)


def test_load_nonexistent_metrics(temp_storage: ArtifactStorageManager):
    """Test loading non-existent metrics raises error."""
    with pytest.raises(StorageError, match="Metric file not found"):
        temp_storage.load_metrics(999)


def test_save_and_load_clusters(temp_storage: ArtifactStorageManager):
    """Test saving and loading clusters."""
    incident_id = 1
    clusters = [
        {
            "cluster_id": 0,
            "log_indices": [0, 1],
            "representative_log": "Error message",
            "log_count": 2,
            "cluster_label": "Error cluster",
        }
    ]
    cluster_path = temp_storage.save_clusters(incident_id, clusters)
    assert cluster_path.exists()


def test_save_and_load_report(temp_storage: ArtifactStorageManager):
    """Test saving and loading reports."""
    incident_id = 1
    report_content = "# Incident Report\n\nThis is a test report."
    report_path = temp_storage.save_report(incident_id, report_content)
    assert report_path.exists()

    loaded_report = temp_storage.load_report(incident_id)
    assert loaded_report == report_content


def test_load_nonexistent_report(temp_storage: ArtifactStorageManager):
    """Test loading non-existent report raises error."""
    with pytest.raises(StorageError, match="Report file not found"):
        temp_storage.load_report(999)


