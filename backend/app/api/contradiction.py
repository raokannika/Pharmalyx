"""
API endpoints for Contradiction Detection Agent (CDA).
"""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.cda.agent import detect_contradictions
from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.agents.ra.agent import retrieve_evidence
from app.models.contradiction import ContradictionAnalysisResult
from app.models.ranking import EvidenceRankingResult

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/detect", tags=["Contradiction Detection"])


class ContradictionQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language pharmaceutical query")


@router.post("/contradictions", response_model=ContradictionAnalysisResult, status_code=status.HTTP_200_OK)
def detect_contradictions_endpoint(payload: EvidenceRankingResult) -> ContradictionAnalysisResult:
    """Analyze an EvidenceRankingResult for contradictions using CDA."""
    logger.info(f"POST /detect/contradictions endpoint invoked for query ID: {payload.query_id}")
    try:
        return detect_contradictions(payload)
    except Exception as e:
        logger.error(f"Error in /detect/contradictions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while detecting contradictions: {str(e)}",
        )


@router.post("/contradictions/pipeline", response_model=ContradictionAnalysisResult, status_code=status.HTTP_200_OK)
def detect_contradictions_pipeline_endpoint(payload: ContradictionQueryRequest) -> ContradictionAnalysisResult:
    """End-to-end pipeline execution: Raw Query -> QUA -> RA -> ERA -> CDA."""
    logger.info("POST /detect/contradictions/pipeline endpoint invoked")
    try:
        structured_query = understand_query(payload.query)
        evidence_set = retrieve_evidence(structured_query)
        ranking_result = rank_evidence(evidence_set, query_keywords=structured_query.extracted_keywords)
        contradiction_result = detect_contradictions(ranking_result)
        return contradiction_result
    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /detect/contradictions/pipeline: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error in /detect/contradictions/pipeline: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during contradiction pipeline: {str(e)}",
        )
