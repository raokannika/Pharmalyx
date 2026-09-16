"""
API endpoints for Response Generation / Assembly Agent (RGA).
"""

import logging
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.cda.agent import detect_contradictions
from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.agents.ra.agent import retrieve_evidence
from app.agents.rga.agent import generate_response
from app.agents.rga.utils import format_bibtex_citations, format_csv_citations, validate_report_for_export
from app.agents.sa.agent import synthesize_research
from app.models.contradiction import ContradictionAnalysisResult
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult
from app.models.response import ReportValidationResult, ResearchResponse
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/response", tags=["Response Generation"])


class ResearchResponseRequest(BaseModel):
    synthesis: ResearchSynthesis
    ranking_result: Optional[EvidenceRankingResult] = None
    contradiction_result: Optional[ContradictionAnalysisResult] = None
    structured_query: Optional[StructuredQuery] = None


class ResponseQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language pharmaceutical query")


class ExportValidationRequest(BaseModel):
    response: ResearchResponse


@router.post("/generate", response_model=ResearchResponse, status_code=status.HTTP_200_OK)
def generate_response_endpoint(payload: ResearchResponseRequest) -> ResearchResponse:
    """Assemble upstream research artifacts into a unified ResearchResponse."""
    logger.info("POST /response/generate endpoint invoked")
    try:
        return generate_response(
            synthesis=payload.synthesis,
            ranking_result=payload.ranking_result,
            contradiction_result=payload.contradiction_result,
            structured_query=payload.structured_query,
        )
    except Exception as e:
        logger.error(f"Error in /response/generate: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while assembling research response: {str(e)}",
        )


@router.post("/generate/pipeline", response_model=ResearchResponse, status_code=status.HTTP_200_OK)
def generate_response_pipeline_endpoint(payload: ResponseQueryRequest) -> ResearchResponse:
    """Complete 6-agent pipeline execution: Raw Query -> QUA -> RA -> ERA -> CDA -> SA -> RGA."""
    logger.info("POST /response/generate/pipeline endpoint invoked")
    try:
        structured_query = understand_query(payload.query)
        evidence_set = retrieve_evidence(structured_query)
        ranking_result = rank_evidence(evidence_set, query_keywords=structured_query.extracted_keywords)
        contradiction_result = detect_contradictions(ranking_result)
        synthesis_result = synthesize_research(
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )
        response_result = generate_response(
            synthesis=synthesis_result,
            ranking_result=ranking_result,
            contradiction_result=contradiction_result,
            structured_query=structured_query,
        )
        return response_result
    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /response/generate/pipeline: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error in /response/generate/pipeline: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during full research pipeline execution: {str(e)}",
        )


@router.post("/export/validate", response_model=ReportValidationResult, status_code=status.HTTP_200_OK)
def validate_export_endpoint(payload: ExportValidationRequest) -> ReportValidationResult:
    """Pre-PDF export validation endpoint checking report completeness and grounding."""
    logger.info("POST /response/export/validate endpoint invoked")
    try:
        return validate_report_for_export(payload.response)
    except Exception as e:
        logger.error(f"Error in /response/export/validate: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while validating report for export: {str(e)}",
        )


@router.post("/export/bibtex", response_model=Dict[str, str], status_code=status.HTTP_200_OK)
def export_bibtex_endpoint(payload: ExportValidationRequest) -> Dict[str, str]:
    """Export BibTeX string for citations attached to research response."""
    logger.info("POST /response/export/bibtex endpoint invoked")
    try:
        bibtex_str = format_bibtex_citations(payload.response.citations)
        return {"bibtex": bibtex_str, "total_citations": str(len(payload.response.citations))}
    except Exception as e:
        logger.error(f"Error in /response/export/bibtex: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while formatting BibTeX export: {str(e)}",
        )


@router.post("/export/csv", response_model=Dict[str, str], status_code=status.HTTP_200_OK)
def export_csv_endpoint(payload: ExportValidationRequest) -> Dict[str, str]:
    """Export CSV string for citations attached to research response."""
    logger.info("POST /response/export/csv endpoint invoked")
    try:
        csv_str = format_csv_citations(payload.response.citations)
        return {"csv": csv_str, "total_citations": str(len(payload.response.citations))}
    except Exception as e:
        logger.error(f"Error in /response/export/csv: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while formatting CSV export: {str(e)}",
        )
