"""Incident API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db_session
from app.db.models import Incident, IncidentStatus
from app.models.errors import ErrorResponse
from app.models.incidents import IncidentCreateRequest, IncidentResponse
from app.services.analysis.orchestrator import AnalysisOrchestrator
from app.storage.manager import ArtifactStorageManager

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def create_incident(
    request: IncidentCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db_session),
) -> IncidentResponse:
    """Create a new incident analysis job.

    Args:
        request: Incident creation request with time window and data
        background_tasks: FastAPI background tasks for async processing
        db: Database session

    Returns:
        Created incident response
    """
    # Create incident record
    incident = Incident(
        time_window_start=request.time_window_start,
        time_window_end=request.time_window_end,
        status=IncidentStatus.PENDING,
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    # Store log and metric artifacts
    storage_manager = ArtifactStorageManager()
    if request.logs:
        log_path = storage_manager.save_logs(incident.incident_id, request.logs)
        incident.logs_path = str(log_path)
    if request.metrics:
        metric_path = storage_manager.save_metrics(incident.incident_id, request.metrics)
        incident.metrics_path = str(metric_path)

    db.add(incident)
    db.commit()

    # Start analysis in background task
    orchestrator = AnalysisOrchestrator(storage_manager=storage_manager)
    background_tasks.add_task(orchestrator.analyze_incident, incident.incident_id)

    return IncidentResponse.model_validate(incident)


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Incident not found"},
    },
)
async def get_incident(
    incident_id: int,
    db: Session = Depends(get_db_session),
) -> IncidentResponse:
    """Get incident information by ID.

    Args:
        incident_id: Incident identifier
        db: Database session

    Returns:
        Incident response

    Raises:
        HTTPException: If incident not found
    """
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with id {incident_id} not found",
        )
    return IncidentResponse.model_validate(incident)


@router.get(
    "/{incident_id}/hypotheses",
    responses={
        404: {"model": ErrorResponse, "description": "Incident not found"},
    },
)
async def get_hypotheses(
    incident_id: int,
    db: Session = Depends(get_db_session),
) -> dict:
    """Get ranked hypotheses for an incident.

    Args:
        incident_id: Incident identifier
        db: Database session

    Returns:
        List of hypotheses

    Raises:
        HTTPException: If incident not found
    """
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with id {incident_id} not found",
        )

    # Get hypotheses ordered by rank
    from app.db.models import Hypothesis
    from app.models.hypotheses import HypothesisResponse

    hypotheses = (
        db.query(Hypothesis)
        .filter(Hypothesis.incident_id == incident_id)
        .order_by(Hypothesis.rank)
        .all()
    )

    hypothesis_responses = [
        HypothesisResponse.model_validate(h) for h in hypotheses
    ]

    return {"hypotheses": [h.model_dump() for h in hypothesis_responses]}


@router.get(
    "/{incident_id}/evidence",
    responses={
        404: {"model": ErrorResponse, "description": "Incident not found"},
    },
)
async def get_evidence(
    incident_id: int,
    db: Session = Depends(get_db_session),
) -> dict:
    """Get evidence supporting hypotheses for an incident.

    Args:
        incident_id: Incident identifier
        db: Database session

    Returns:
        Evidence response

    Raises:
        HTTPException: If incident not found
    """
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with id {incident_id} not found",
        )

    # Get evidence links grouped by hypothesis
    from app.db.models import EvidenceLink, Hypothesis

    hypotheses = (
        db.query(Hypothesis)
        .filter(Hypothesis.incident_id == incident_id)
        .all()
    )

    evidence_by_hypothesis = {}
    for hypothesis in hypotheses:
        evidence_links = (
            db.query(EvidenceLink)
            .filter(EvidenceLink.hypothesis_id == hypothesis.hypothesis_id)
            .all()
        )
        evidence_by_hypothesis[hypothesis.hypothesis_id] = [
            {
                "evidence_link_id": link.evidence_link_id,
                "evidence_type": link.evidence_type.value,
                "log_cluster_id": link.log_cluster_id,
                "metric_anomaly_id": link.metric_anomaly_id,
                "timeline_event_id": link.timeline_event_id,
                "relevance_score": link.relevance_score,
            }
            for link in evidence_links
        ]

    return {"evidence_by_hypothesis": evidence_by_hypothesis}


@router.get(
    "/{incident_id}/timeline",
    responses={
        404: {"model": ErrorResponse, "description": "Incident not found"},
    },
)
async def get_timeline(
    incident_id: int,
    db: Session = Depends(get_db_session),
) -> dict:
    """Get timeline analysis for an incident.

    Args:
        incident_id: Incident identifier
        db: Database session

    Returns:
        Timeline response

    Raises:
        HTTPException: If incident not found
    """
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with id {incident_id} not found",
        )

    # Build timeline events
    from app.db.models import LogCluster, MetricAnomaly

    timeline_events = []
    timeline_events.append({
        "timestamp": incident.created_at.isoformat(),
        "event_type": "incident_created",
        "description": "Incident analysis started",
        "evidence_type": None,
        "evidence_id": None,
    })

    log_clusters = (
        db.query(LogCluster)
        .filter(LogCluster.incident_id == incident_id)
        .all()
    )
    for cluster in log_clusters:
        timeline_events.append({
            "timestamp": incident.time_window_start.isoformat(),
            "event_type": "log_cluster",
            "description": f"Log cluster detected: {cluster.cluster_label} ({cluster.log_count} logs)",
            "evidence_type": "log_cluster",
            "evidence_id": cluster.cluster_id,
        })

    metric_anomalies = (
        db.query(MetricAnomaly)
        .filter(MetricAnomaly.incident_id == incident_id)
        .all()
    )
    for anomaly in metric_anomalies:
        timeline_events.append({
            "timestamp": anomaly.anomaly_start.isoformat(),
            "event_type": "metric_anomaly",
            "description": f"Metric anomaly: {anomaly.metric_name} - {anomaly.description}",
            "evidence_type": "metric_anomaly",
            "evidence_id": anomaly.anomaly_id,
        })

    timeline_events.sort(key=lambda x: x["timestamp"])
    return {"timeline": timeline_events}


@router.get(
    "/{incident_id}/report",
    responses={
        404: {"model": ErrorResponse, "description": "Incident not found"},
    },
)
async def get_report(
    incident_id: int,
    db: Session = Depends(get_db_session),
) -> str:
    """Get markdown report for an incident.

    Args:
        incident_id: Incident identifier
        db: Database session

    Returns:
        Markdown report content

    Raises:
        HTTPException: If incident not found
    """
    from app.db.models import EvidenceLink, Hypothesis, LogCluster, MetricAnomaly
    from app.services.analysis.report_generation import ReportGenerationService

    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with id {incident_id} not found",
        )

    # Get hypotheses ordered by rank
    hypotheses = (
        db.query(Hypothesis)
        .filter(Hypothesis.incident_id == incident_id)
        .order_by(Hypothesis.rank)
        .all()
    )

    # Get evidence links grouped by hypothesis
    evidence_by_hypothesis = {}
    for hypothesis in hypotheses:
        evidence_links = (
            db.query(EvidenceLink)
            .filter(EvidenceLink.hypothesis_id == hypothesis.hypothesis_id)
            .all()
        )
        evidence_by_hypothesis[hypothesis.hypothesis_id] = [
            {
                "evidence_type": link.evidence_type.value,
                "log_cluster_id": link.log_cluster_id,
                "metric_anomaly_id": link.metric_anomaly_id,
                "timeline_event_id": link.timeline_event_id,
                "relevance_score": link.relevance_score,
            }
            for link in evidence_links
        ]

    # Build timeline events
    timeline_events = []
    timeline_events.append({
        "timestamp": incident.created_at.isoformat(),
        "event_type": "incident_created",
        "description": "Incident analysis started",
    })
    log_clusters = db.query(LogCluster).filter(LogCluster.incident_id == incident_id).all()
    for cluster in log_clusters:
        timeline_events.append({
            "timestamp": incident.time_window_start.isoformat(),
            "event_type": "log_cluster",
            "description": f"Log cluster: {cluster.cluster_label} ({cluster.log_count} logs)",
        })
    metric_anomalies = db.query(MetricAnomaly).filter(MetricAnomaly.incident_id == incident_id).all()
    for anomaly in metric_anomalies:
        timeline_events.append({
            "timestamp": anomaly.anomaly_start.isoformat(),
            "event_type": "metric_anomaly",
            "description": f"Metric anomaly: {anomaly.metric_name}",
        })
    timeline_events.sort(key=lambda x: x["timestamp"])

    # Generate report
    report_service = ReportGenerationService()
    report_content = report_service.generate_report(
        incident,
        hypotheses,
        evidence_by_hypothesis,
        timeline_events,
    )

    return report_content

