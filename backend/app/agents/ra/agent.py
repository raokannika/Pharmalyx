"""
Public interface and facade for Retrieval Agent (RA).
Exposes RetrievalAgent class and retrieve_evidence() entry point.
"""

import logging
from typing import Optional

from app.agents.ra.service import RetrievalService
from app.models.evidence import RetrievedEvidenceSet
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)

_default_service = RetrievalService()


def retrieve_evidence(
    structured_query: StructuredQuery, service: Optional[RetrievalService] = None
) -> RetrievedEvidenceSet:
    """Public entry point for Retrieval Agent to fetch evidence records for a StructuredQuery.

    Args:
        structured_query: StructuredQuery Pydantic model.
        service: Optional RetrievalService override for testing.

    Returns:
        RetrievedEvidenceSet Pydantic model.
    """
    logger.info("retrieve_evidence public interface called")
    active_service = service or _default_service
    return active_service.retrieve(structured_query)


class RetrievalAgent:
    """Agent class facade for RA."""

    def __init__(self, service: Optional[RetrievalService] = None):
        self.service = service or _default_service

    def retrieve(self, structured_query: StructuredQuery) -> RetrievedEvidenceSet:
        """Execute RA agent retrieval workflow."""
        return self.service.retrieve(structured_query)
