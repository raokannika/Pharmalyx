from typing import List
from pydantic import BaseModel, Field
from app.models.evidence import EvidenceRecord


class RankedEvidenceItem(BaseModel):
    evidence: EvidenceRecord
    semantic_similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    impact_factor: float = Field(default=0.0, ge=0.0)
    recency_score: float = Field(default=0.0, ge=0.0, le=1.0)
    citation_score: float = Field(default=0.0, ge=0.0)
    study_type_score: float = Field(default=0.0, ge=0.0, le=1.0)
    eqs: float = Field(default=0.0, ge=0.0, le=1.0, description="Evidence Quality Score (0-1)")
    ranking_position: int = Field(..., gt=0, description="1-indexed rank position")
    relevance_category: str = Field(default="DIRECT TARGET-INDICATION EVIDENCE", description="Relevance and directness classification")


class EvidenceRankingResult(BaseModel):
    query_id: str
    ranked_items: List[RankedEvidenceItem] = Field(default_factory=list)
