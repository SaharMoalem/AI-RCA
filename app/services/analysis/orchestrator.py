"""Analysis orchestrator coordinating ML services for incident analysis."""

from __future__ import annotations

import time

from typing import TYPE_CHECKING

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.core.exceptions import AnalysisError
from app.core.logging import get_logger
from app.db.models import EvidenceLink, EvidenceType, Hypothesis, Incident, IncidentStatus, LogCluster, MetricAnomaly
from app.services.analysis.hypothesis_generation import HypothesisGenerationService
from app.services.analysis.hypothesis_ranking import HypothesisRankingService
from app.services.ml.anomaly_detection import AnomalyDetectionService
from app.services.ml.log_clustering import LogClusteringService
from app.storage.manager import ArtifactStorageManager

if TYPE_CHECKING:
    pass

logger = get_logger(__name__)


class AnalysisOrchestrator:
    """Orchestrates the analysis pipeline for incident root-cause analysis."""

    def __init__(
        self,
        log_clustering_service: LogClusteringService | None = None,
        anomaly_detection_service: AnomalyDetectionService | None = None,
        hypothesis_generation_service: HypothesisGenerationService | None = None,
        hypothesis_ranking_service: HypothesisRankingService | None = None,
        storage_manager: ArtifactStorageManager | None = None,
        engine: Engine | None = None,
    ) -> None:
        """Initialize analysis orchestrator.

        Args:
            log_clustering_service: Log clustering service instance
            anomaly_detection_service: Anomaly detection service instance
            hypothesis_generation_service: Hypothesis generation service instance
            hypothesis_ranking_service: Hypothesis ranking service instance
            storage_manager: Artifact storage manager instance
            engine: Database engine (defaults to app.db.base.engine)
        """
        self.log_clustering_service = log_clustering_service or LogClusteringService()
        self.anomaly_detection_service = anomaly_detection_service or AnomalyDetectionService()
        self.hypothesis_generation_service = hypothesis_generation_service or HypothesisGenerationService()
        self.hypothesis_ranking_service = hypothesis_ranking_service or HypothesisRankingService()
        self.storage_manager = storage_manager or ArtifactStorageManager()
        if engine is None:
            from app.db.base import engine as default_engine
            self.engine = default_engine
        else:
            self.engine = engine

    def analyze_incident(self, incident_id: int) -> None:
        """Run complete analysis pipeline for an incident.

        Args:
            incident_id: Incident identifier

        Raises:
            AnalysisError: If analysis fails
        """
        start_time = time.time()

        # Create new session for background task
        with Session(self.engine) as db:
            try:
                # Get incident from database
                incident = db.get(Incident, incident_id)
                if not incident:
                    raise AnalysisError(f"Incident {incident_id} not found", stage="initialization")

                # Update status to processing
                incident.status = IncidentStatus.PROCESSING
                db.add(incident)
                db.commit()

                logger.info(f"Starting analysis for incident {incident_id}", extra={"stage": "initialization"})

                # Load artifacts
                logs = self.storage_manager.load_logs(incident_id) if incident.logs_path else []
                metrics = self.storage_manager.load_metrics(incident_id) if incident.metrics_path else []

                # Stage 1: Log Clustering
                stage_start = time.time()
                logger.info(f"Starting log clustering for incident {incident_id}", extra={"stage": "clustering"})
                log_clusters = self.log_clustering_service.cluster_logs(logs)
                stage_duration = int((time.time() - stage_start) * 1000)
                logger.info(
                    f"Completed log clustering: {len(log_clusters)} clusters",
                    extra={"stage": "clustering", "duration_ms": stage_duration},
                )

                # Save clusters
                cluster_data = [
                    {
                        "cluster_id": c.cluster_id,
                        "log_indices": c.log_indices,
                        "representative_log": c.representative_log,
                        "log_count": c.log_count,
                        "cluster_label": c.cluster_label,
                    }
                    for c in log_clusters
                ]
                cluster_path = self.storage_manager.save_clusters(incident_id, cluster_data)

                # Stage 2: Anomaly Detection (if metrics available)
                metric_anomalies = []
                if metrics:
                    stage_start = time.time()
                    logger.info(
                        f"Starting anomaly detection for incident {incident_id}",
                        extra={"stage": "anomaly_detection"},
                    )
                    detected_anomalies = self.anomaly_detection_service.detect_anomalies(metrics)
                    stage_duration = int((time.time() - stage_start) * 1000)
                    logger.info(
                        f"Completed anomaly detection: {len(detected_anomalies)} anomalies",
                        extra={"stage": "anomaly_detection", "duration_ms": stage_duration},
                    )

                    # Convert to dict format for storage
                    metric_anomalies = [
                        {
                            "metric_name": a.metric_name,
                            "anomaly_start": a.anomaly_start.isoformat(),
                            "anomaly_end": a.anomaly_end.isoformat(),
                            "severity": a.severity,
                            "description": a.description,
                            "affected_values": a.affected_values,
                            "indices": a.indices,
                        }
                        for a in detected_anomalies
                    ]

                # Stage 3: Save clusters and anomalies to database
                db_clusters: list[LogCluster] = []
                for cluster_data_item in cluster_data:
                    db_cluster = LogCluster(
                        incident_id=incident_id,
                        cluster_label=cluster_data_item["cluster_label"],
                        log_count=cluster_data_item["log_count"],
                        representative_log=cluster_data_item["representative_log"],
                        cluster_path=str(cluster_path),
                    )
                    db.add(db_cluster)
                    db.commit()
                    db.refresh(db_cluster)
                    db_clusters.append(db_cluster)

                db_anomalies: list[MetricAnomaly] = []
                if metric_anomalies:
                    anomaly_path = self.storage_manager.save_metric_anomalies(incident_id, metric_anomalies)
                    for anomaly_data in metric_anomalies:
                        from datetime import datetime

                        db_anomaly = MetricAnomaly(
                            incident_id=incident_id,
                            metric_name=anomaly_data["metric_name"],
                            anomaly_start=datetime.fromisoformat(anomaly_data["anomaly_start"]),
                            anomaly_end=datetime.fromisoformat(anomaly_data["anomaly_end"]),
                            severity=anomaly_data["severity"],
                            description=anomaly_data["description"],
                            anomaly_path=str(anomaly_path),
                        )
                        db.add(db_anomaly)
                        db.commit()
                        db.refresh(db_anomaly)
                        db_anomalies.append(db_anomaly)

                # Stage 4: Hypothesis Generation
                stage_start = time.time()
                logger.info(
                    f"Starting hypothesis generation for incident {incident_id}",
                    extra={"stage": "hypothesis_generation"},
                )

                # Convert to service dataclasses for hypothesis generation
                from app.services.ml.anomaly_detection import MetricAnomaly as ServiceMetricAnomaly
                from app.services.ml.log_clustering import LogCluster as ServiceLogCluster

                service_clusters: list[ServiceLogCluster] = []
                for idx, cluster_dict in enumerate(cluster_data):
                    service_clusters.append(
                        ServiceLogCluster(
                            cluster_id=idx,
                            log_indices=cluster_dict["log_indices"],
                            representative_log=cluster_dict["representative_log"],
                            log_count=cluster_dict["log_count"],
                            cluster_label=cluster_dict["cluster_label"],
                        ),
                    )

                service_anomalies: list[ServiceMetricAnomaly] = []
                for idx, anomaly_dict in enumerate(metric_anomalies):
                    from datetime import datetime

                    service_anomalies.append(
                        ServiceMetricAnomaly(
                            metric_name=anomaly_dict["metric_name"],
                            anomaly_start=datetime.fromisoformat(anomaly_dict["anomaly_start"]),
                            anomaly_end=datetime.fromisoformat(anomaly_dict["anomaly_end"]),
                            severity=anomaly_dict["severity"],
                            description=anomaly_dict["description"],
                            affected_values=anomaly_dict["affected_values"],
                            indices=anomaly_dict["indices"],
                        ),
                    )

                generated_hypotheses = self.hypothesis_generation_service.generate_hypotheses(
                    service_clusters,
                    service_anomalies,
                    incident.time_window_start,
                    incident.time_window_end,
                )

                stage_duration = int((time.time() - stage_start) * 1000)
                logger.info(
                    f"Completed hypothesis generation: {len(generated_hypotheses)} hypotheses",
                    extra={"stage": "hypothesis_generation", "duration_ms": stage_duration},
                )

                # Stage 5: Hypothesis Ranking
                stage_start = time.time()
                logger.info(
                    f"Starting hypothesis ranking for incident {incident_id}",
                    extra={"stage": "ranking"},
                )

                ranked_hypotheses = self.hypothesis_ranking_service.rank_hypotheses(generated_hypotheses)

                stage_duration = int((time.time() - stage_start) * 1000)
                logger.info(
                    f"Completed hypothesis ranking: {len(ranked_hypotheses)} hypotheses",
                    extra={"stage": "ranking", "duration_ms": stage_duration},
                )

                # Stage 6: Save hypotheses and evidence links to database
                for rank, gen_hyp in enumerate(ranked_hypotheses, start=1):
                    db_hypothesis = Hypothesis(
                        incident_id=incident_id,
                        rank=rank,
                        confidence_score=gen_hyp.confidence_score,
                        description=gen_hyp.description,
                        explanation=gen_hyp.explanation,
                    )
                    db.add(db_hypothesis)
                    db.commit()
                    db.refresh(db_hypothesis)

                    # Create evidence links for log clusters
                    for cluster_idx in gen_hyp.evidence_log_cluster_ids:
                        if cluster_idx < len(db_clusters):
                            evidence_link = EvidenceLink(
                                hypothesis_id=db_hypothesis.hypothesis_id,
                                evidence_type=EvidenceType.LOG_CLUSTER,
                                log_cluster_id=db_clusters[cluster_idx].cluster_id,
                                relevance_score=1.0,
                            )
                            db.add(evidence_link)

                    # Create evidence links for metric anomalies
                    for anomaly_idx in gen_hyp.evidence_metric_anomaly_ids:
                        if anomaly_idx < len(db_anomalies):
                            evidence_link = EvidenceLink(
                                hypothesis_id=db_hypothesis.hypothesis_id,
                                evidence_type=EvidenceType.METRIC_ANOMALY,
                                metric_anomaly_id=db_anomalies[anomaly_idx].anomaly_id,
                                relevance_score=1.0,
                            )
                            db.add(evidence_link)

                    db.commit()

                # Update incident status to completed
                incident.status = IncidentStatus.COMPLETED
                incident.logs_path = str(cluster_path)
                db.add(incident)
                db.commit()

                total_duration = int((time.time() - start_time) * 1000)
                logger.info(
                    f"Completed analysis for incident {incident_id}",
                    extra={"stage": "completed", "duration_ms": total_duration},
                )

            except AnalysisError:
                # Update incident status to failed
                incident = db.get(Incident, incident_id)
                if incident:
                    incident.status = IncidentStatus.FAILED
                    db.add(incident)
                    db.commit()
                raise
            except Exception as e:
                # Update incident status to failed
                incident = db.get(Incident, incident_id)
                if incident:
                    incident.status = IncidentStatus.FAILED
                    incident.error_message = str(e)
                    db.add(incident)
                    db.commit()

                error_msg = f"Analysis failed for incident {incident_id}: {str(e)}"
                logger.error(error_msg, extra={"stage": "error"})
                raise AnalysisError(error_msg, stage="unknown") from e
