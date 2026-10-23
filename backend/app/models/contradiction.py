from typing import List
from uuid import uuid4
from pydantic import BaseModel, Field, field_validator
from app.models.common import NLIRelationship


class ContradictionItem(BaseModel):
    contradiction_id: str = Field(default_factory=lambda: str(uuid4()))
    claim_1: str = Field(..., min_length=1, description="First scientific claim")
    claim_2: str = Field(..., min_length=1, description="Second scientific claim")
    nli_relationship: NLIRelationship = Field(default=NLIRelationship.CONTRADICTION)
    contradiction_probability: float = Field(default=0.0, ge=0.0, le=1.0)
    topic_overlap: float = Field(default=0.0, ge=0.0, le=1.0)
    contra_score: float = Field(default=0.0, ge=0.0, le=1.0, description="ContraScore (0-1)")
    alert_status: bool = Field(default=False, description="Flag for significant contradiction")
    explanation: str | None = Field(default=None, description="Detailed evidence-grounded contradiction explanation")
    endpoint: str | None = Field(default=None, description="Specific endpoint or clinical outcome being compared")
    difference_summary: str | None = Field(default=None, description="Differences in population, dosage, or study design")
    conflict_nature: str | None = Field(default=None, description="Assessment: genuine conflict vs different questions")

    @field_validator("claim_1", "claim_2")
    @classmethod
    def validate_non_empty_claims(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Claim strings must not be empty or blank")
        return v.strip()


class ContradictionAnalysisResult(BaseModel):
    query_id: str
    contradictions: List[ContradictionItem] = Field(default_factory=list)
    high_risk_flag: bool = Field(default=False)
