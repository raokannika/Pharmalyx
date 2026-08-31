"""
API route definitions for Query Understanding Agent (QUA).
"""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/query", tags=["Query"])


class QueryUnderstandRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language pharmaceutical query")


@router.post("/understand", response_model=StructuredQuery, status_code=status.HTTP_200_OK)
def understand_query_endpoint(payload: QueryUnderstandRequest) -> StructuredQuery:
    """Analyze a natural-language pharmaceutical research query and return structured parameters."""
    logger.info("POST /query/understand endpoint invoked")
    try:
        return understand_query(payload.query)
    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /query/understand: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Internal error in /query/understand: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred while processing the query: {str(e)}"
        )
