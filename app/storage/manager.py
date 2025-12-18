"""Artifact storage manager for logs, metrics, and analysis results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.core.exceptions import StorageError
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class ArtifactStorageManager:
    """Manages file-based storage for analysis artifacts."""

    def __init__(self, storage_root: Path | None = None) -> None:
        """Initialize storage manager.

        Args:
            storage_root: Root directory for artifact storage. Defaults to settings.storage_root
        """
        self.storage_root = storage_root or settings.storage_root
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure all required storage directories exist."""
        directories = [
            self.storage_root / "logs",
            self.storage_root / "metrics",
            self.storage_root / "clusters",
            self.storage_root / "reports",
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def save_logs(self, incident_id: int, logs: list[dict[str, Any]]) -> Path:
        """Save log artifacts to file.

        Args:
            incident_id: Incident identifier
            logs: List of log entries

        Returns:
            Path to saved log file

        Raises:
            StorageError: If saving fails
        """
        try:
            log_file = self.storage_root / "logs" / f"incident_{incident_id}_logs.json"
            with log_file.open("w") as f:
                json.dump(logs, f, indent=2, default=str)
            logger.info(f"Saved {len(logs)} logs to {log_file}")
            return log_file
        except Exception as e:
            error_msg = f"Failed to save logs for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def load_logs(self, incident_id: int) -> list[dict[str, Any]]:
        """Load log artifacts from file.

        Args:
            incident_id: Incident identifier

        Returns:
            List of log entries

        Raises:
            StorageError: If loading fails or file not found
        """
        try:
            log_file = self.storage_root / "logs" / f"incident_{incident_id}_logs.json"
            if not log_file.exists():
                raise StorageError(f"Log file not found for incident {incident_id}")

            with log_file.open("r") as f:
                logs = json.load(f)
            logger.info(f"Loaded {len(logs)} logs from {log_file}")
            return logs
        except StorageError:
            raise
        except Exception as e:
            error_msg = f"Failed to load logs for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def save_metrics(self, incident_id: int, metrics: list[dict[str, Any]]) -> Path:
        """Save metric artifacts to file.

        Args:
            incident_id: Incident identifier
            metrics: List of metric data points

        Returns:
            Path to saved metric file

        Raises:
            StorageError: If saving fails
        """
        try:
            metric_file = self.storage_root / "metrics" / f"incident_{incident_id}_metrics.json"
            with metric_file.open("w") as f:
                json.dump(metrics, f, indent=2, default=str)
            logger.info(f"Saved {len(metrics)} metrics to {metric_file}")
            return metric_file
        except Exception as e:
            error_msg = f"Failed to save metrics for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def load_metrics(self, incident_id: int) -> list[dict[str, Any]]:
        """Load metric artifacts from file.

        Args:
            incident_id: Incident identifier

        Returns:
            List of metric data points

        Raises:
            StorageError: If loading fails or file not found
        """
        try:
            metric_file = self.storage_root / "metrics" / f"incident_{incident_id}_metrics.json"
            if not metric_file.exists():
                raise StorageError(f"Metric file not found for incident {incident_id}")

            with metric_file.open("r") as f:
                metrics = json.load(f)
            logger.info(f"Loaded {len(metrics)} metrics from {metric_file}")
            return metrics
        except StorageError:
            raise
        except Exception as e:
            error_msg = f"Failed to load metrics for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def save_metric_anomalies(self, incident_id: int, anomalies: list[dict[str, Any]]) -> Path:
        """Save metric anomaly artifacts to file.

        Args:
            incident_id: Incident identifier
            anomalies: List of metric anomaly data

        Returns:
            Path to saved anomaly file

        Raises:
            StorageError: If saving fails
        """
        try:
            anomaly_file = self.storage_root / "anomalies" / f"incident_{incident_id}_anomalies.json"
            anomaly_file.parent.mkdir(parents=True, exist_ok=True)

            with anomaly_file.open("w") as f:
                json.dump(anomalies, f, indent=2, default=str)
            logger.info(f"Saved {len(anomalies)} metric anomalies to {anomaly_file}")
            return anomaly_file
        except Exception as e:
            error_msg = f"Failed to save metric anomalies for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def save_clusters(self, incident_id: int, clusters: list[dict[str, Any]]) -> Path:
        """Save log cluster artifacts to file.

        Args:
            incident_id: Incident identifier
            clusters: List of cluster data

        Returns:
            Path to saved cluster file

        Raises:
            StorageError: If saving fails
        """
        try:
            cluster_file = self.storage_root / "clusters" / f"incident_{incident_id}_clusters.json"
            with cluster_file.open("w") as f:
                json.dump(clusters, f, indent=2, default=str)
            logger.info(f"Saved {len(clusters)} clusters to {cluster_file}")
            return cluster_file
        except Exception as e:
            error_msg = f"Failed to save clusters for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def save_report(self, incident_id: int, report_content: str) -> Path:
        """Save markdown report to file.

        Args:
            incident_id: Incident identifier
            report_content: Markdown report content

        Returns:
            Path to saved report file

        Raises:
            StorageError: If saving fails
        """
        try:
            report_file = self.storage_root / "reports" / f"incident_{incident_id}_report.md"
            with report_file.open("w") as f:
                f.write(report_content)
            logger.info(f"Saved report to {report_file}")
            return report_file
        except Exception as e:
            error_msg = f"Failed to save report for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e

    def load_report(self, incident_id: int) -> str:
        """Load markdown report from file.

        Args:
            incident_id: Incident identifier

        Returns:
            Report content

        Raises:
            StorageError: If loading fails or file not found
        """
        try:
            report_file = self.storage_root / "reports" / f"incident_{incident_id}_report.md"
            if not report_file.exists():
                raise StorageError(f"Report file not found for incident {incident_id}")

            with report_file.open("r") as f:
                content = f.read()
            logger.info(f"Loaded report from {report_file}")
            return content
        except StorageError:
            raise
        except Exception as e:
            error_msg = f"Failed to load report for incident {incident_id}: {str(e)}"
            logger.error(error_msg)
            raise StorageError(error_msg) from e


