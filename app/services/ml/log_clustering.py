"""Log clustering service using embedding-based similarity analysis."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
from sklearn.cluster import DBSCAN

from app.core.config import get_settings
from app.core.exceptions import AnalysisError
from app.core.logging import get_logger

if TYPE_CHECKING:
    from app.services.ml.embeddings import EmbeddingService

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class LogCluster:
    """Represents a cluster of similar log entries."""

    cluster_id: int
    log_indices: list[int]  # Indices of logs in this cluster
    representative_log: str  # Example log entry from cluster
    log_count: int  # Number of logs in cluster
    cluster_label: str  # Descriptive label for the cluster


class LogClusteringService:
    """Service for clustering log entries using embedding-based similarity."""

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        eps: float = 0.5,
        min_samples: int = 2,
    ) -> None:
        """Initialize log clustering service.

        Args:
            embedding_service: Embedding service instance. If None, creates new instance.
            eps: Maximum distance between samples in the same cluster (DBSCAN parameter)
            min_samples: Minimum number of samples in a cluster (DBSCAN parameter)
        """
        from app.services.ml.embeddings import EmbeddingService as EmbeddingServiceClass
        self.embedding_service = embedding_service or EmbeddingServiceClass()
        self.eps = eps
        self.min_samples = min_samples
        # Set random seed for reproducibility
        np.random.seed(settings.random_seed)

    def cluster_logs(
        self,
        logs: list[dict[str, Any]],
        log_text_extractor: Any | None = None,
    ) -> list[LogCluster]:
        """Cluster log entries based on text similarity.

        Args:
            logs: List of log entry dictionaries
            log_text_extractor: Optional function to extract text from log dict.
                               If None, uses default extractor that looks for 'message' field

        Returns:
            List of LogCluster objects

        Raises:
            AnalysisError: If clustering fails
        """
        if not logs:
            logger.warning("Empty log list provided for clustering")
            return []

        try:
            logger.info(f"Clustering {len(logs)} log entries")

            # Extract log texts
            if log_text_extractor is None:
                log_texts = [self._extract_log_text(log) for log in logs]
            else:
                log_texts = [log_text_extractor(log) for log in logs]

            # Generate embeddings
            embeddings = self.embedding_service.embed_texts(log_texts)

            # Perform clustering using DBSCAN
            clusterer = DBSCAN(eps=self.eps, min_samples=self.min_samples, metric="cosine")
            cluster_labels = clusterer.fit_predict(embeddings)

            # Build cluster objects
            clusters = self._build_clusters(logs, log_texts, cluster_labels)

            logger.info(f"Created {len(clusters)} log clusters")
            return clusters

        except AnalysisError:
            raise
        except Exception as e:
            error_msg = f"Failed to cluster logs: {str(e)}"
            logger.error(error_msg)
            raise AnalysisError(error_msg, stage="clustering") from e

    def _extract_log_text(self, log: dict[str, Any]) -> str:
        """Extract text representation from a log entry.

        Args:
            log: Log entry dictionary

        Returns:
            Text representation of the log entry
        """
        # Prefer 'message' field, fallback to concatenating key-value pairs
        if "message" in log:
            return str(log["message"])
        elif "msg" in log:
            return str(log["msg"])
        else:
            # Concatenate key-value pairs as fallback
            parts = [f"{k}={v}" for k, v in log.items() if k != "timestamp"]
            return " ".join(parts)

    def _build_clusters(
        self,
        logs: list[dict[str, Any]],
        log_texts: list[str],
        cluster_labels: np.ndarray,
    ) -> list[LogCluster]:
        """Build LogCluster objects from cluster labels.

        Args:
            logs: Original log entries
            log_texts: Text representations of logs
            cluster_labels: Cluster labels from DBSCAN (-1 for noise)

        Returns:
            List of LogCluster objects
        """
        # Group logs by cluster label
        cluster_groups: dict[int, list[int]] = {}
        for idx, label in enumerate(cluster_labels):
            if label not in cluster_groups:
                cluster_groups[label] = []
            cluster_groups[label].append(idx)

        clusters = []
        cluster_id = 0

        for label, indices in cluster_groups.items():
            # Skip noise points (label == -1) if they form small groups
            if label == -1 and len(indices) < self.min_samples:
                continue

            # Select representative log (first log in cluster)
            representative_idx = indices[0]
            representative_log = log_texts[representative_idx]

            # Generate cluster label (simple approach: use representative log prefix)
            cluster_label = self._generate_cluster_label(log_texts[representative_idx])

            cluster = LogCluster(
                cluster_id=cluster_id,
                log_indices=indices,
                representative_log=representative_log,
                log_count=len(indices),
                cluster_label=cluster_label,
            )
            clusters.append(cluster)
            cluster_id += 1

        # Sort clusters by size (largest first)
        clusters.sort(key=lambda c: c.log_count, reverse=True)

        return clusters

    def _generate_cluster_label(self, log_text: str) -> str:
        """Generate a descriptive label for a cluster.

        Args:
            log_text: Representative log text

        Returns:
            Cluster label
        """
        # Simple approach: use first 50 characters or first line
        label = log_text.split("\n")[0][:50]
        if len(log_text) > 50:
            label += "..."
        return label

