"""Unit tests for hypothesis ranking service."""

from __future__ import annotations

import pytest

from app.services.analysis.hypothesis_generation import GeneratedHypothesis
from app.services.analysis.hypothesis_ranking import HypothesisRankingService


@pytest.fixture
def ranking_service():
    """Create hypothesis ranking service instance."""
    return HypothesisRankingService()


@pytest.fixture
def sample_hypotheses():
    """Create sample hypotheses with different confidence scores."""
    return [
        GeneratedHypothesis(
            description="Low confidence hypothesis",
            explanation="This is less likely",
            confidence_score=0.3,
            evidence_log_cluster_ids=[0],
            evidence_metric_anomaly_ids=[],
        ),
        GeneratedHypothesis(
            description="High confidence hypothesis",
            explanation="This is most likely",
            confidence_score=0.9,
            evidence_log_cluster_ids=[1],
            evidence_metric_anomaly_ids=[0],
        ),
        GeneratedHypothesis(
            description="Medium confidence hypothesis",
            explanation="This is moderately likely",
            confidence_score=0.6,
            evidence_log_cluster_ids=[2],
            evidence_metric_anomaly_ids=[1],
        ),
    ]


def test_rank_hypotheses_by_confidence(ranking_service, sample_hypotheses):
    """Test that hypotheses are ranked by confidence score (highest first)."""
    ranked = ranking_service.rank_hypotheses(sample_hypotheses)

    assert len(ranked) == len(sample_hypotheses)
    # Check that they're sorted by confidence (descending)
    for i in range(len(ranked) - 1):
        assert ranked[i].confidence_score >= ranked[i + 1].confidence_score


def test_rank_hypotheses_preserves_all(ranking_service, sample_hypotheses):
    """Test that all hypotheses are preserved during ranking."""
    ranked = ranking_service.rank_hypotheses(sample_hypotheses)

    assert len(ranked) == len(sample_hypotheses)
    # All descriptions should be present
    original_descriptions = {h.description for h in sample_hypotheses}
    ranked_descriptions = {h.description for h in ranked}
    assert original_descriptions == ranked_descriptions


def test_rank_hypotheses_empty_list(ranking_service):
    """Test ranking empty list."""
    ranked = ranking_service.rank_hypotheses([])
    assert ranked == []


def test_rank_hypotheses_single_hypothesis(ranking_service):
    """Test ranking single hypothesis."""
    hypothesis = GeneratedHypothesis(
        description="Single hypothesis",
        explanation="Only one",
        confidence_score=0.5,
        evidence_log_cluster_ids=[0],
        evidence_metric_anomaly_ids=[],
    )

    ranked = ranking_service.rank_hypotheses([hypothesis])
    assert len(ranked) == 1
    assert ranked[0] == hypothesis


def test_rank_hypotheses_equal_confidence(ranking_service):
    """Test ranking hypotheses with equal confidence scores."""
    hypotheses = [
        GeneratedHypothesis(
            description="Hypothesis A",
            explanation="First",
            confidence_score=0.5,
            evidence_log_cluster_ids=[0],
            evidence_metric_anomaly_ids=[],
        ),
        GeneratedHypothesis(
            description="Hypothesis B",
            explanation="Second",
            confidence_score=0.5,
            evidence_log_cluster_ids=[1],
            evidence_metric_anomaly_ids=[],
        ),
    ]

    ranked = ranking_service.rank_hypotheses(hypotheses)
    assert len(ranked) == 2
    # Both should be preserved (order may vary but both present)
    descriptions = {h.description for h in ranked}
    assert descriptions == {"Hypothesis A", "Hypothesis B"}


