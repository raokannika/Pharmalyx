"""
RGA — Response Generation / Assembly Agent Package
"""

from app.agents.rga.agent import ResponseAgent, generate_response
from app.agents.rga.service import ResponseService
from app.agents.rga.utils import (
    build_citations,
    build_evidence_cards,
    format_bibtex_citations,
    format_csv_citations,
    generate_followup_queries,
    validate_report_for_export,
)

__all__ = [
    "ResponseAgent",
    "ResponseService",
    "generate_response",
    "build_evidence_cards",
    "build_citations",
    "generate_followup_queries",
    "validate_report_for_export",
    "format_bibtex_citations",
    "format_csv_citations",
]
