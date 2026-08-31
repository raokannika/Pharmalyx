"""
Public interface for Query Understanding Agent (QUA).
Exposes understand_query() for master orchestrator invocation.
"""

import logging
from typing import Optional

from app.agents.qua.service import QUAService
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)

_default_service = QUAService()


def understand_query(query_text: str, service: Optional[QUAService] = None) -> StructuredQuery:
    """Public entry point for Query Understanding Agent.
    
    Args:
        query_text: Natural language pharmaceutical research query.
        service: Optional QUAService override for testing/dependency injection.
        
    Returns:
        StructuredQuery Pydantic model.
    """
    logger.info("understand_query public interface called")
    active_service = service or _default_service
    return active_service.process_query(query_text)


class QueryUnderstandingAgent:
    """Agent class facade for QUA."""

    def __init__(self, service: Optional[QUAService] = None):
        self.service = service or _default_service

    def understand(self, query_text: str) -> StructuredQuery:
        """Execute QUA agent analysis."""
        return self.service.process_query(query_text)
