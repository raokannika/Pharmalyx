"""
API endpoints for Retrieval Agent (RA).
"""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.agents.ra.agent import retrieve_evidence
from app.models.evidence import RetrievedEvidenceSet

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/retrieve", tags=["Retrieval"])


class RetrievalRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language pharmaceutical query")


@router.post("/evidence", response_model=RetrievedEvidenceSet, status_code=status.HTTP_200_OK)
def retrieve_evidence_endpoint(payload: RetrievalRequest) -> RetrievedEvidenceSet:
    """Analyze query via QUA and retrieve evidence records from all supported data sources via RA."""
    logger.info("POST /retrieve/evidence endpoint invoked")
    try:
        # 1. Run QUA to convert raw query to StructuredQuery
        structured_query = understand_query(payload.query)
        logger.debug(f"StructuredQuery generated: {structured_query.query_id}")

        # 2. Run RA to fetch evidence records
        evidence_set = retrieve_evidence(structured_query)
        logger.info(f"Retrieved {evidence_set.total_retrieved} evidence records")
        return evidence_set
    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /retrieve/evidence: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Internal error in /retrieve/evidence: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving evidence: {str(e)}"
        )
