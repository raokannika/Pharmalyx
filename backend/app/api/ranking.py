"""
API endpoints for Evidence Ranking Agent (ERA).
"""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.agents.ra.agent import retrieve_evidence
from app.models.evidence import RetrievedEvidenceSet
from app.models.ranking import EvidenceRankingResult

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rank", tags=["Ranking"])


class RankingQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language pharmaceutical query")


@router.post("/evidence", response_model=EvidenceRankingResult, status_code=status.HTTP_200_OK)
def rank_evidence_endpoint(payload: RetrievedEvidenceSet) -> EvidenceRankingResult:
    """Rank a given RetrievedEvidenceSet using ERA."""
    logger.info(f"POST /rank/evidence endpoint invoked for query ID: {payload.query_id}")
    try:
        return rank_evidence(payload)
    except Exception as e:
        logger.error(f"Error in /rank/evidence: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while ranking evidence: {str(e)}",
        )


@router.post("/evidence/pipeline", response_model=EvidenceRankingResult, status_code=status.HTTP_200_OK)
def rank_evidence_pipeline_endpoint(payload: RankingQueryRequest) -> EvidenceRankingResult:
    """End-to-end pipeline execution: Raw Query -> QUA -> RA -> ERA."""
    logger.info("POST /rank/evidence/pipeline endpoint invoked")
    try:
        structured_query = understand_query(payload.query)
        evidence_set = retrieve_evidence(structured_query)
        ranked_result = rank_evidence(evidence_set, query_keywords=structured_query.extracted_keywords)
        return ranked_result
    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /rank/evidence/pipeline: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error in /rank/evidence/pipeline: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during ranking pipeline: {str(e)}",
        )
