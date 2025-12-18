"""Hypothesis generation service for correlating evidence into root-cause hypotheses."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.core.logging import get_logger

if TYPE_CHECKING:
    from datetime import datetime

from app.services.ml.anomaly_detection import MetricAnomaly
from app.services.ml.log_clustering import LogCluster

logger = get_logger(__name__)


@dataclass
class GeneratedHypothesis:
    """Represents a generated root-cause hypothesis with supporting evidence."""

    description: str
    explanation: str
    confidence_score: float  # 0.0 to 1.0
    evidence_log_cluster_ids: list[int]  # Indices into log_clusters list (will map to DB IDs)
    evidence_metric_anomaly_ids: list[int]  # Indices into metric_anomalies list (will map to DB IDs)


class HypothesisGenerationService:
    """Service for generating root-cause hypotheses from log clusters and metric anomalies."""

    def __init__(self) -> None:
        """Initialize hypothesis generation service."""
        # Keywords that suggest different types of root causes
        self.error_patterns = {
            "database": ["database", "db", "sql", "connection", "query", "transaction", "deadlock"],
            "network": ["network", "timeout", "connection", "unreachable", "dns", "socket"],
            "memory": ["memory", "oom", "out of memory", "leak", "allocation"],
            "cpu": ["cpu", "load", "throttle", "slow", "performance"],
            "disk": ["disk", "i/o", "io", "space", "full", "read", "write"],
            "service": ["service", "endpoint", "api", "request", "response", "500", "503"],
        }

    def generate_hypotheses(
        self,
        log_clusters: list[LogCluster],
        metric_anomalies: list[MetricAnomaly],
        time_window_start: datetime,
        time_window_end: datetime,
    ) -> list[Hypothesis]:
        """Generate hypotheses from log clusters and metric anomalies.

        Args:
            log_clusters: List of log clusters from clustering analysis
            metric_anomalies: List of metric anomalies from anomaly detection
            time_window_start: Start of the incident time window
            time_window_end: End of the incident time window

        Returns:
            List of generated hypotheses with evidence links
        """
        logger.info(
            f"Generating hypotheses from {len(log_clusters)} clusters and {len(metric_anomalies)} anomalies",
            extra={"stage": "hypothesis_generation"},
        )

        hypotheses: list[GeneratedHypothesis] = []

        # Filter clusters to only error/warning level clusters
        error_clusters = [c for c in log_clusters if self._is_error_cluster(c)]

        if not error_clusters and not metric_anomalies:
            # No errors or anomalies - generate a generic hypothesis
            hypotheses.append(
                GeneratedHypothesis(
                    description="No clear root cause identified",
                    explanation="Analysis found no error logs or metric anomalies in the time window.",
                    confidence_score=0.3,
                    evidence_log_cluster_ids=[],
                    evidence_metric_anomaly_ids=[],
                ),
            )
            return hypotheses

        # Generate hypotheses by correlating error clusters with metric anomalies
        for cluster in error_clusters:
            # Find metric anomalies that correlate with this cluster
            correlated_anomalies = self._find_correlated_anomalies(
                cluster,
                metric_anomalies,
                time_window_start,
                time_window_end,
            )

            # Determine hypothesis type based on cluster content
            hypothesis_type = self._classify_cluster(cluster)
            description, explanation = self._generate_hypothesis_text(
                cluster,
                correlated_anomalies,
                hypothesis_type,
            )

            # Calculate confidence based on number of correlated anomalies and cluster size
            confidence = self._calculate_confidence(cluster, correlated_anomalies)

            # Map correlated anomalies to their indices in the original list
            anomaly_indices = [
                metric_anomalies.index(anomaly) for anomaly in correlated_anomalies
            ]

            hypotheses.append(
                GeneratedHypothesis(
                    description=description,
                    explanation=explanation,
                    confidence_score=confidence,
                    evidence_log_cluster_ids=[cluster.cluster_id],  # cluster_id is an index, will map to DB ID
                    evidence_metric_anomaly_ids=anomaly_indices,  # Use indices, will map to DB IDs later
                ),
            )

        # Generate hypotheses for standalone metric anomalies (without error logs)
        # Track which anomaly indices have been used
        used_anomaly_indices: set[int] = set()
        for h in hypotheses:
            used_anomaly_indices.update(h.evidence_metric_anomaly_ids)

        for idx, anomaly in enumerate(metric_anomalies):
            # Check if this anomaly is already covered by a hypothesis
            if idx not in used_anomaly_indices:
                description, explanation = self._generate_anomaly_hypothesis(anomaly)
                hypotheses.append(
                    GeneratedHypothesis(
                        description=description,
                        explanation=explanation,
                        confidence_score=anomaly.severity * 0.8,  # Slightly lower confidence without log correlation
                        evidence_log_cluster_ids=[],
                        evidence_metric_anomaly_ids=[idx],  # Use index, will map to DB ID later
                    ),
                )

        logger.info(
            f"Generated {len(hypotheses)} hypotheses",
            extra={"stage": "hypothesis_generation"},
        )

        return hypotheses

    def _is_error_cluster(self, cluster: LogCluster) -> bool:
        """Check if a cluster represents errors or warnings.

        Args:
            cluster: Log cluster to check

        Returns:
            True if cluster contains errors/warnings
        """
        log_text = cluster.representative_log.lower()
        error_keywords = ["error", "exception", "failed", "failure", "fatal", "critical", "warning", "warn"]
        return any(keyword in log_text for keyword in error_keywords)

    def _classify_cluster(self, cluster: LogCluster) -> str:
        """Classify a cluster by analyzing its content.

        Args:
            cluster: Log cluster to classify

        Returns:
            Hypothesis type (e.g., "database", "network", "memory")
        """
        log_text = cluster.representative_log.lower()
        for hypothesis_type, keywords in self.error_patterns.items():
            if any(keyword in log_text for keyword in keywords):
                return hypothesis_type
        return "unknown"

    def _find_correlated_anomalies(
        self,
        cluster: LogCluster,
        metric_anomalies: list[MetricAnomaly],
        time_window_start: datetime,
        time_window_end: datetime,
    ) -> list[MetricAnomaly]:
        """Find metric anomalies that correlate with a log cluster.

        Args:
            cluster: Log cluster to correlate
            metric_anomalies: List of metric anomalies to search
            time_window_start: Start of time window
            time_window_end: End of time window

        Returns:
            List of correlated metric anomalies
        """
        correlated: list[MetricAnomaly] = []
        cluster_type = self._classify_cluster(cluster)

        for anomaly in metric_anomalies:
            # Check if anomaly metric name matches cluster type
            anomaly_metric_lower = anomaly.metric_name.lower()
            if cluster_type != "unknown":
                type_keywords = self.error_patterns.get(cluster_type, [])
                if any(keyword in anomaly_metric_lower for keyword in type_keywords):
                    # Check time overlap (anomaly overlaps with time window)
                    if (
                        anomaly.anomaly_start <= time_window_end
                        and anomaly.anomaly_end >= time_window_start
                    ):
                        correlated.append(anomaly)
            else:
                # For unknown clusters, include anomalies that overlap in time
                if (
                    anomaly.anomaly_start <= time_window_end
                    and anomaly.anomaly_end >= time_window_start
                ):
                    correlated.append(anomaly)

        return correlated

    def _generate_hypothesis_text(
        self,
        cluster: LogCluster,
        correlated_anomalies: list[MetricAnomaly],
        hypothesis_type: str,
    ) -> tuple[str, str]:
        """Generate hypothesis description and explanation.

        Args:
            cluster: Log cluster providing evidence
            correlated_anomalies: Correlated metric anomalies
            hypothesis_type: Type of hypothesis (e.g., "database", "network")

        Returns:
            Tuple of (description, explanation)
        """
        hypothesis_type_labels = {
            "database": "Database connectivity or performance issue",
            "network": "Network connectivity or latency issue",
            "memory": "Memory exhaustion or leak",
            "cpu": "CPU resource constraint",
            "disk": "Disk I/O or storage issue",
            "service": "Service availability or performance degradation",
            "unknown": "Unclassified system issue",
        }

        description = hypothesis_type_labels.get(hypothesis_type, "System issue detected")
        if correlated_anomalies:
            metric_names = [a.metric_name for a in correlated_anomalies]
            description += f" with correlated metric anomalies: {', '.join(metric_names[:3])}"

        explanation_parts = [
            f"Error cluster contains {cluster.log_count} similar log entries",
            f"Representative log: {cluster.representative_log[:200]}",
        ]

        if correlated_anomalies:
            explanation_parts.append(
                f"Correlated with {len(correlated_anomalies)} metric anomaly(ies) suggesting system-level impact",
            )
            for anomaly in correlated_anomalies[:2]:  # Include details for up to 2 anomalies
                explanation_parts.append(
                    f"- {anomaly.metric_name}: {anomaly.description} (severity: {anomaly.severity:.2f})",
                )

        explanation = " ".join(explanation_parts)

        return description, explanation

    def _generate_anomaly_hypothesis(self, anomaly: MetricAnomaly) -> tuple[str, str]:
        """Generate hypothesis for standalone metric anomaly.

        Args:
            anomaly: Metric anomaly to generate hypothesis for

        Returns:
            Tuple of (description, explanation)
        """
        description = f"Metric anomaly detected: {anomaly.metric_name}"
        explanation = f"{anomaly.description}. Anomaly detected between {anomaly.anomaly_start} and {anomaly.anomaly_end} with severity {anomaly.severity:.2f}."

        return description, explanation

    def _calculate_confidence(
        self,
        cluster: LogCluster,
        correlated_anomalies: list[MetricAnomaly],
    ) -> float:
        """Calculate confidence score for a hypothesis.

        Args:
            cluster: Log cluster providing evidence
            correlated_anomalies: Correlated metric anomalies

        Returns:
            Confidence score between 0.0 and 1.0
        """
        # Base confidence from cluster size (more logs = higher confidence)
        cluster_confidence = min(0.7, 0.3 + (cluster.log_count / 100.0))

        # Boost from correlated anomalies
        anomaly_boost = min(0.3, len(correlated_anomalies) * 0.1)
        if correlated_anomalies:
            # Also factor in average anomaly severity
            avg_severity = sum(a.severity for a in correlated_anomalies) / len(correlated_anomalies)
            anomaly_boost *= (1.0 + avg_severity) / 2.0

        confidence = min(1.0, cluster_confidence + anomaly_boost)
        return confidence

