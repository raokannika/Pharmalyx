"""
Public interface and facade for Evidence Ranking Agent (ERA).
Exposes EvidenceRankingAgent class and rank_evidence() entry point.
"""

import logging
from typing import List, Optional

from app.agents.era.service import EvidenceRankingService
from app.models.evidence import RetrievedEvidenceSet
from app.models.ranking import EvidenceRankingResult

logger = logging.getLogger(__name__)

_default_service = EvidenceRankingService()


def rank_evidence(
    retrieved_evidence: RetrievedEvidenceSet,
    query_keywords: Optional[List[str]] = None,
    service: Optional[EvidenceRankingService] = None,
) -> EvidenceRankingResult:
    """Public entry point for Evidence Ranking Agent.

    Args:
        retrieved_evidence: RetrievedEvidenceSet Pydantic model.
        query_keywords: Optional query keywords for semantic matching.
        service: Optional EvidenceRankingService override for testing.

    Returns:
        EvidenceRankingResult Pydantic model.
    """
    logger.info("rank_evidence public interface called")
    active_service = service or _default_service
    return active_service.rank(retrieved_evidence, query_keywords=query_keywords)


class EvidenceRankingAgent:
    """Agent class facade for ERA."""

    def __init__(self, service: Optional[EvidenceRankingService] = None):
        self.service = service or _default_service

    def rank(
        self,
        retrieved_evidence: RetrievedEvidenceSet,
        query_keywords: Optional[List[str]] = None,
    ) -> EvidenceRankingResult:
        """Execute ERA agent ranking workflow."""
        return self.service.rank(retrieved_evidence, query_keywords=query_keywords)
