"""
Service layer for Response Generation / Assembly Agent (RGA).
Assembles outputs from QUA, RA, ERA, CDA, and SA into a unified ResearchResponse.
"""

import logging
from typing import Optional

from app.agents.rga.utils import (
    assemble_final_answer,
    build_citations,
    build_evidence_cards,
    format_bibtex_citations,
    format_csv_citations,
    generate_followup_queries,
    validate_report_for_export,
)
from app.models.contradiction import ContradictionAnalysisResult
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult
from app.models.response import ResearchResponse
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)


class ResponseService:
    """Business logic service executing final response generation and assembly."""

    def assemble_response(
        self,
        synthesis: ResearchSynthesis,
        ranking_result: Optional[EvidenceRankingResult] = None,
        contradiction_result: Optional[ContradictionAnalysisResult] = None,
        structured_query: Optional[StructuredQuery] = None,
    ) -> ResearchResponse:
        """Assemble all upstream agent artifacts into a comprehensive ResearchResponse.

        Args:
            synthesis: Input ResearchSynthesis from SA.
            ranking_result: Optional EvidenceRankingResult from ERA.
            contradiction_result: Optional ContradictionAnalysisResult from CDA.
            structured_query: Optional StructuredQuery from QUA.

        Returns:
            ResearchResponse Pydantic model.
        """
        query_id = (
            ranking_result.query_id
            if ranking_result
            else (contradiction_result.query_id if contradiction_result else (structured_query.query_id if structured_query else "unknown_query"))
        )

        logger.info(f"ResponseService assembling ResearchResponse for query ID: {query_id}")

        # 1. Assembled human-readable Markdown answer
        final_answer = assemble_final_answer(
            synthesis=synthesis,
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )

        # 2. Extract Evidence Records summary
        evidence_summary = (
            [item.evidence for item in ranking_result.ranked_items]
            if ranking_result and ranking_result.ranked_items
            else []
        )

        # 3. Extract Contradiction Alerts
        contradiction_alerts = (
            contradiction_result.contradictions
            if contradiction_result and contradiction_result.contradictions
            else []
        )

        # 4. Build Evidence Cards for UI rendering
        evidence_cards = build_evidence_cards(ranking_result)

        # 5. Build Citations list
        citations = build_citations(ranking_result, evidence_summary)

        # 6. Generate Suggested Follow-up Queries
        suggested_followups = generate_followup_queries(
            structured_query=structured_query,
            synthesis=synthesis,
            contradiction_result=contradiction_result,
        )

        # 7. Strategic Decision
        decision = synthesis.strategic_decision_go_no_go or "GO"

        # 8. Export Metadata (BibTeX & CSV)
        export_metadata = {
            "bibtex": format_bibtex_citations(citations),
            "csv": format_csv_citations(citations),
            "total_citations": str(len(citations)),
            "total_evidence_cards": str(len(evidence_cards)),
            "total_contradictions": str(len(contradiction_alerts)),
            "strategic_decision": decision,
        }

        # Draft response before pre-PDF validation
        response = ResearchResponse(
            query_id=query_id,
            final_answer=final_answer,
            structured_synthesis=synthesis,
            evidence_summary=evidence_summary,
            contradiction_alerts=contradiction_alerts,
            citations=citations,
            evidence_cards=evidence_cards,
            suggested_followups=suggested_followups,
            strategic_decision=decision,
            generation_mode=getattr(synthesis, "generation_mode", "deterministic_fallback"),
            llm_model=getattr(synthesis, "llm_model", None),
            export_metadata=export_metadata,
        )

        # 9. Execute Pre-PDF Export Validation
        validation_res = validate_report_for_export(response, structured_query)
        response.validation_result = validation_res

        logger.info(f"Assembled ResearchResponse successfully. Validation valid: {validation_res.is_valid}")

        return response
