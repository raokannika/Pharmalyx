"""
Public interface and facade for Summarisation Agent (SA).
Exposes SummarisationAgent class and synthesize_research() entry point.
"""

import logging
from typing import Optional

from app.agents.sa.service import SummarisationService
from app.models.contradiction import ContradictionAnalysisResult
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)

_default_service = SummarisationService()


def synthesize_research(
    ranking_result: EvidenceRankingResult,
    contradiction_result: Optional[ContradictionAnalysisResult] = None,
    structured_query: Optional[StructuredQuery] = None,
    service: Optional[SummarisationService] = None,
) -> ResearchSynthesis:
    """Public entry point for Summarisation Agent.

    Args:
        ranking_result: EvidenceRankingResult Pydantic model.
        contradiction_result: Optional ContradictionAnalysisResult Pydantic model.
        structured_query: Optional StructuredQuery Pydantic model for context.
        service: Optional SummarisationService override for testing.

    Returns:
        ResearchSynthesis Pydantic model.
    """
    logger.info("synthesize_research public interface called")
    active_service = service or _default_service
    return active_service.synthesize(
        ranking_result=ranking_result,
        contradiction_result=contradiction_result,
        structured_query=structured_query,
    )


class SummarisationAgent:
    """Agent class facade for SA."""

    def __init__(self, service: Optional[SummarisationService] = None):
        self.service = service or _default_service

    def synthesize(
        self,
        ranking_result: EvidenceRankingResult,
        contradiction_result: Optional[ContradictionAnalysisResult] = None,
        structured_query: Optional[StructuredQuery] = None,
    ) -> ResearchSynthesis:
        """Execute SA agent research synthesis workflow."""
        return self.service.synthesize(
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )
