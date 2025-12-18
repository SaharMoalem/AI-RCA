"""Hypothesis ranking service for sorting hypotheses by confidence and importance."""

from __future__ import annotations

from app.core.logging import get_logger

logger = get_logger(__name__)


class HypothesisRankingService:
    """Service for ranking hypotheses by confidence and importance."""

    def rank_hypotheses(
        self,
        hypotheses: list,
    ) -> list:
        """Rank hypotheses by confidence score and additional factors.

        Args:
            hypotheses: List of hypotheses to rank (with confidence_score attribute)

        Returns:
            List of hypotheses sorted by rank (highest confidence first)
        """
        logger.info(
            f"Ranking {len(hypotheses)} hypotheses",
            extra={"stage": "ranking"},
        )

        # Sort by confidence score (descending)
        ranked = sorted(hypotheses, key=lambda h: h.confidence_score, reverse=True)

        logger.info(
            f"Ranked {len(ranked)} hypotheses",
            extra={"stage": "ranking"},
        )

        return ranked


