"""Metric anomaly detection service using scikit-learn."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

from app.core.config import get_settings
from app.core.exceptions import AnalysisError
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class MetricAnomaly:
    """Represents a detected metric anomaly."""

    metric_name: str
    anomaly_start: datetime
    anomaly_end: datetime
    severity: float  # Severity score between 0.0 and 1.0
    description: str
    affected_values: list[float]  # The anomalous metric values
    indices: list[int]  # Indices of anomalous data points


class AnomalyDetectionService:
    """Service for detecting anomalies in metric data."""

    def __init__(
        self,
        contamination: float = 0.1,
        random_state: int | None = None,
    ) -> None:
        """Initialize anomaly detection service.

        Args:
            contamination: Expected proportion of outliers (0.0 to 0.5)
            random_state: Random seed for reproducibility. Defaults to settings.random_seed
        """
        self.contamination = contamination
        self.random_state = random_state or settings.random_seed
        np.random.seed(self.random_state)

    def detect_anomalies(
        self,
        metrics: list[dict[str, Any]],
        timestamp_field: str = "timestamp",
        metric_fields: list[str] | None = None,
    ) -> list[MetricAnomaly]:
        """Detect anomalies in metric data.

        Args:
            metrics: List of metric data point dictionaries
            timestamp_field: Name of the timestamp field in metric dicts
            metric_fields: List of metric field names to analyze. If None, uses all numeric fields except timestamp

        Returns:
            List of MetricAnomaly objects

        Raises:
            AnalysisError: If anomaly detection fails
        """
        if not metrics:
            logger.warning("Empty metrics list provided for anomaly detection")
            return []

        try:
            logger.info(f"Detecting anomalies in {len(metrics)} metric data points")

            # Convert to DataFrame
            df = pd.DataFrame(metrics)

            # Parse timestamps
            df[timestamp_field] = pd.to_datetime(df[timestamp_field])

            # Identify metric fields if not provided
            if metric_fields is None:
                metric_fields = self._identify_metric_fields(df, timestamp_field)

            if not metric_fields:
                logger.warning("No metric fields found for anomaly detection")
                return []

            # Detect anomalies for each metric field
            all_anomalies: list[MetricAnomaly] = []
            for metric_field in metric_fields:
                anomalies = self._detect_metric_anomalies(
                    df,
                    metric_field,
                    timestamp_field,
                )
                all_anomalies.extend(anomalies)

            logger.info(f"Detected {len(all_anomalies)} metric anomalies")
            return all_anomalies

        except AnalysisError:
            raise
        except Exception as e:
            error_msg = f"Failed to detect metric anomalies: {str(e)}"
            logger.error(error_msg)
            raise AnalysisError(error_msg, stage="anomaly_detection") from e

    def _identify_metric_fields(self, df: pd.DataFrame, timestamp_field: str) -> list[str]:
        """Identify numeric metric fields in the dataframe.

        Args:
            df: DataFrame containing metric data
            timestamp_field: Name of timestamp field to exclude

        Returns:
            List of metric field names
        """
        numeric_fields = df.select_dtypes(include=[np.number]).columns.tolist()
        # Exclude timestamp field if it was converted to numeric
        return [f for f in numeric_fields if f != timestamp_field]

    def _detect_metric_anomalies(
        self,
        df: pd.DataFrame,
        metric_field: str,
        timestamp_field: str,
    ) -> list[MetricAnomaly]:
        """Detect anomalies for a specific metric field.

        Args:
            df: DataFrame containing metric data
            metric_field: Name of the metric field to analyze
            timestamp_field: Name of the timestamp field

        Returns:
            List of MetricAnomaly objects
        """
        # Extract metric values
        values = df[metric_field].values.reshape(-1, 1)

        # Standardize the values
        scaler = StandardScaler()
        values_scaled = scaler.fit_transform(values)

        # Apply Isolation Forest
        isolation_forest = IsolationForest(
            contamination=self.contamination,
            random_state=self.random_state,
        )
        anomaly_labels = isolation_forest.fit_predict(values_scaled)

        # Get anomaly scores (convert to 0-1 scale, where 1 = most anomalous)
        anomaly_scores = isolation_forest.score_samples(values_scaled)
        # Normalize scores to 0-1 range (lower scores = more anomalous)
        min_score = anomaly_scores.min()
        max_score = anomaly_scores.max()
        if max_score > min_score:
            severity_scores = 1.0 - (anomaly_scores - min_score) / (max_score - min_score)
        else:
            severity_scores = np.zeros_like(anomaly_scores)

        # Find anomaly regions (consecutive anomalous points)
        anomalies = []
        anomaly_indices = np.where(anomaly_labels == -1)[0]

        if len(anomaly_indices) == 0:
            return []

        # Group consecutive anomalies
        anomaly_groups = self._group_consecutive_indices(anomaly_indices)

        for group_indices in anomaly_groups:
            # Convert list to numpy array for indexing if needed
            group_indices_array = np.array(group_indices)
            timestamps = df.iloc[group_indices][timestamp_field].values
            anomaly_start = pd.Timestamp(timestamps.min()).to_pydatetime()
            anomaly_end = pd.Timestamp(timestamps.max()).to_pydatetime()

            # Calculate average severity for this group
            avg_severity = float(np.mean(severity_scores[group_indices_array]))

            # Get affected values
            affected_values = [float(df.iloc[idx][metric_field]) for idx in group_indices]

            # Generate description
            description = self._generate_anomaly_description(
                metric_field,
                affected_values,
                anomaly_start,
                anomaly_end,
            )

            anomaly = MetricAnomaly(
                metric_name=metric_field,
                anomaly_start=anomaly_start,
                anomaly_end=anomaly_end,
                severity=avg_severity,
                description=description,
                affected_values=affected_values,
                indices=group_indices,  # Already a list, no need for .tolist()
            )
            anomalies.append(anomaly)

        # Sort by severity (most severe first)
        anomalies.sort(key=lambda a: a.severity, reverse=True)

        return anomalies

    def _group_consecutive_indices(self, indices: np.ndarray) -> list[list[int]]:
        """Group consecutive indices into ranges.

        Args:
            indices: Array of indices

        Returns:
            List of index groups
        """
        if len(indices) == 0:
            return []

        sorted_indices = np.sort(indices)
        groups = []
        current_group = [int(sorted_indices[0])]

        for i in range(1, len(sorted_indices)):
            if sorted_indices[i] == sorted_indices[i - 1] + 1:
                current_group.append(int(sorted_indices[i]))
            else:
                groups.append(current_group)
                current_group = [int(sorted_indices[i])]

        groups.append(current_group)
        return groups

    def _generate_anomaly_description(
        self,
        metric_name: str,
        values: list[float],
        start_time: datetime,
        end_time: datetime,
    ) -> str:
        """Generate a human-readable description of the anomaly.

        Args:
            metric_name: Name of the metric
            values: Anomalous values
            start_time: Start time of anomaly
            end_time: End time of anomaly

        Returns:
            Description string
        """
        avg_value = np.mean(values)
        min_value = np.min(values)
        max_value = np.max(values)

        duration_seconds = (end_time - start_time).total_seconds()
        duration_str = f"{duration_seconds:.1f}s" if duration_seconds < 60 else f"{duration_seconds/60:.1f}min"

        return (
            f"Anomaly in {metric_name}: average={avg_value:.2f}, "
            f"range=[{min_value:.2f}, {max_value:.2f}], duration={duration_str}"
        )

