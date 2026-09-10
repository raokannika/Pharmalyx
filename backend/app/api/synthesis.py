"""
API endpoints for Summarisation Agent (SA).
"""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agents.cda.agent import detect_contradictions
from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.qua.validator import QueryValidationError
from app.agents.ra.agent import retrieve_evidence
from app.agents.sa.agent import synthesize_research
from app.models.contradiction import ContradictionAnalysisResult
from app.models.ranking import EvidenceRankingResult
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/synthesize", tags=["Summarisation"])


class ResearchSynthesisRequest(BaseModel):
    ranking_result: EvidenceRankingResult
    contradiction_result: Optional[ContradictionAnalysisResult] = None


class SynthesisQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language pharmaceutical query")


@router.post("/research", response_model=ResearchSynthesis, status_code=status.HTTP_200_OK)
def synthesize_research_endpoint(payload: ResearchSynthesisRequest) -> ResearchSynthesis:
    """Synthesize evidence and contradiction analysis into a 17-section ResearchSynthesis report."""
    logger.info(f"POST /synthesize/research endpoint invoked for query ID: {payload.ranking_result.query_id}")
    try:
        return synthesize_research(
            ranking_result=payload.ranking_result,
            contradiction_result=payload.contradiction_result,
        )
    except Exception as e:
        logger.error(f"Error in /synthesize/research: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while synthesizing research: {str(e)}",
        )


@router.post("/research/pipeline", response_model=ResearchSynthesis, status_code=status.HTTP_200_OK)
def synthesize_research_pipeline_endpoint(payload: SynthesisQueryRequest) -> ResearchSynthesis:
    """End-to-end pipeline execution: Raw Query -> QUA -> RA -> ERA -> CDA -> SA."""
    logger.info("POST /synthesize/research/pipeline endpoint invoked")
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
        return synthesis_result
    except (QueryValidationError, ValueError) as e:
        logger.warning(f"Bad request in /synthesize/research/pipeline: {str(e)}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error in /synthesize/research/pipeline: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during research synthesis pipeline: {str(e)}",
        )
