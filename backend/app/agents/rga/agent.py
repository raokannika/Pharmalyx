"""
Facade module for Response Generation / Assembly Agent (RGA).
"""

import logging
from typing import Optional

from app.agents.rga.service import ResponseService
from app.models.contradiction import ContradictionAnalysisResult
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult
from app.models.response import ResearchResponse
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)


class ResponseAgent:
    """Facade class providing entry point for Response Generation / Assembly Agent."""

    def __init__(self, service: Optional[ResponseService] = None):
        self.service = service or ResponseService()

    def generate_response(
        self,
        synthesis: ResearchSynthesis,
        ranking_result: Optional[EvidenceRankingResult] = None,
        contradiction_result: Optional[ContradictionAnalysisResult] = None,
        structured_query: Optional[StructuredQuery] = None,
    ) -> ResearchResponse:
        """Public entry point for assembling final ResearchResponse."""
        logger.info("ResponseAgent facade processing response generation")
        return self.service.assemble_response(
            synthesis=synthesis,
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )


def generate_response(
    synthesis: ResearchSynthesis,
    ranking_result: Optional[EvidenceRankingResult] = None,
    contradiction_result: Optional[ContradictionAnalysisResult] = None,
    structured_query: Optional[StructuredQuery] = None,
) -> ResearchResponse:
    """Public helper function for RGA response assembly."""
    agent = ResponseAgent()
    return agent.generate_response(
        synthesis=synthesis,
        ranking_result=ranking_result,
        contradiction_result=contradiction_result,
        structured_query=structured_query,
    )
