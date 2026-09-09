"""
Public interface and facade for Contradiction Detection Agent (CDA).
Exposes ContradictionDetectionAgent class and detect_contradictions() entry point.
"""

import logging
from typing import Optional

from app.agents.cda.service import ContradictionDetectionService
from app.models.contradiction import ContradictionAnalysisResult
from app.models.ranking import EvidenceRankingResult

logger = logging.getLogger(__name__)

_default_service = ContradictionDetectionService()


def detect_contradictions(
    ranking_result: EvidenceRankingResult,
    service: Optional[ContradictionDetectionService] = None,
) -> ContradictionAnalysisResult:
    """Public entry point for Contradiction Detection Agent.

    Args:
        ranking_result: EvidenceRankingResult Pydantic model.
        service: Optional ContradictionDetectionService override for testing.

    Returns:
        ContradictionAnalysisResult Pydantic model.
    """
    logger.info("detect_contradictions public interface called")
    active_service = service or _default_service
    return active_service.detect_contradictions(ranking_result)


class ContradictionDetectionAgent:
    """Agent class facade for CDA."""

    def __init__(self, service: Optional[ContradictionDetectionService] = None):
        self.service = service or _default_service

    def detect(self, ranking_result: EvidenceRankingResult) -> ContradictionAnalysisResult:
        """Execute CDA agent contradiction detection workflow."""
        return self.service.detect_contradictions(ranking_result)
