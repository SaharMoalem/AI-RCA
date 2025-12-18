"""Report generation service for creating markdown reports from analysis results."""

from __future__ import annotations

from app.core.logging import get_logger

logger = get_logger(__name__)


class ReportGenerationService:
    """Service for generating markdown reports from analysis results."""

    def generate_report(
        self,
        incident,
        hypotheses,
        evidence_by_hypothesis,
        timeline_events,
    ) -> str:
        """Generate a markdown report from analysis results.

        Args:
            incident: Incident database model
            hypotheses: List of hypothesis database models (ordered by rank)
            evidence_by_hypothesis: Dict mapping hypothesis_id to list of evidence links
            timeline_events: List of timeline events

        Returns:
            Markdown report content
        """
        logger.info(
            f"Generating report for incident {incident.incident_id}",
            extra={"stage": "report_generation"},
        )

        lines = []
        lines.append(f"# Incident Analysis Report")
        lines.append("")
        lines.append(f"**Incident ID:** {incident.incident_id}")
        lines.append(f"**Status:** {incident.status.value}")
        lines.append(f"**Time Window:** {incident.time_window_start} to {incident.time_window_end}")
        lines.append(f"**Created:** {incident.created_at}")
        if incident.updated_at:
            lines.append(f"**Last Updated:** {incident.updated_at}")
        if incident.error_message:
            lines.append(f"**Error:** {incident.error_message}")
        lines.append("")

        # Executive Summary
        lines.append("## Executive Summary")
        lines.append("")
        if hypotheses:
            top_hypothesis = hypotheses[0]
            lines.append(
                f"The analysis identified {len(hypotheses)} potential root-cause hypothesis(es). "
                f"The highest-ranked hypothesis (confidence: {top_hypothesis.confidence_score:.2%}) is: "
                f"**{top_hypothesis.description}**"
            )
        else:
            lines.append("No hypotheses were generated for this incident.")
        lines.append("")

        # Root-Cause Hypotheses
        lines.append("## Root-Cause Hypotheses")
        lines.append("")
        if not hypotheses:
            lines.append("*No hypotheses generated.*")
        else:
            for idx, hypothesis in enumerate(hypotheses, start=1):
                lines.append(f"### {idx}. {hypothesis.description}")
                lines.append("")
                lines.append(f"**Confidence Score:** {hypothesis.confidence_score:.2%}")
                lines.append(f"**Rank:** {hypothesis.rank}")
                lines.append("")
                if hypothesis.explanation:
                    lines.append(f"**Explanation:** {hypothesis.explanation}")
                    lines.append("")

                # Add evidence for this hypothesis
                evidence_links = evidence_by_hypothesis.get(hypothesis.hypothesis_id, [])
                if evidence_links:
                    lines.append("**Supporting Evidence:**")
                    lines.append("")
                    for evidence in evidence_links:
                        evidence_type = evidence.get("evidence_type", "unknown")
                        if evidence_type == "log_cluster":
                            lines.append(f"- Log Cluster #{evidence.get('log_cluster_id')} (relevance: {evidence.get('relevance_score', 1.0):.2f})")
                        elif evidence_type == "metric_anomaly":
                            lines.append(f"- Metric Anomaly #{evidence.get('metric_anomaly_id')} (relevance: {evidence.get('relevance_score', 1.0):.2f})")
                        elif evidence_type == "timeline_event":
                            lines.append(f"- Timeline Event #{evidence.get('timeline_event_id')} (relevance: {evidence.get('relevance_score', 1.0):.2f})")
                    lines.append("")
                lines.append("---")
                lines.append("")

        # Timeline Analysis
        lines.append("## Timeline Analysis")
        lines.append("")
        if not timeline_events:
            lines.append("*No timeline events recorded.*")
        else:
            lines.append("Chronological sequence of events:")
            lines.append("")
            for event in timeline_events:
                timestamp = event.get("timestamp", "Unknown")
                event_type = event.get("event_type", "unknown")
                description = event.get("description", "No description")
                lines.append(f"- **{timestamp}** [{event_type}]: {description}")
            lines.append("")

        # Recommendations
        lines.append("## Recommendations")
        lines.append("")
        if hypotheses:
            top_hypothesis = hypotheses[0]
            lines.append(f"1. **Primary Focus:** Investigate the highest-ranked hypothesis: {top_hypothesis.description}")
            lines.append("")
            if top_hypothesis.explanation:
                lines.append(f"   {top_hypothesis.explanation}")
                lines.append("")
            if len(hypotheses) > 1:
                lines.append(f"2. **Secondary Investigation:** Review {len(hypotheses) - 1} additional hypothesis(es) if primary hypothesis does not resolve the issue.")
        else:
            lines.append("No specific recommendations can be provided as no hypotheses were generated.")
        lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append(f"*Report generated at {incident.updated_at or incident.created_at}*")

        report_content = "\n".join(lines)
        logger.info(
            f"Generated report with {len(lines)} lines for incident {incident.incident_id}",
            extra={"stage": "report_generation"},
        )

        return report_content


