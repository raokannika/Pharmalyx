from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4
from pydantic import BaseModel, Field
from app.models.common import Citation
from app.models.contradiction import ContradictionItem
from app.models.evidence import EvidenceRecord
from app.models.synthesis import ResearchSynthesis


class ReportValidationResult(BaseModel):
    is_valid: bool = Field(default=True, description="Whether the report satisfies pre-PDF export rules")
    missing_fields: List[str] = Field(default_factory=list, description="Fields missing required research content")
    validation_issues: List[str] = Field(default_factory=list, description="Detailed validation warnings or errors")
    can_export_pdf: bool = Field(default=True, description="Flag indicating if PDF export is allowed")


class ResearchResponse(BaseModel):
    response_id: str = Field(default_factory=lambda: str(uuid4()))
    query_id: str = Field(..., description="Associated research query ID")
    final_answer: str = Field(default="", description="Final synthesized research answer")
    structured_synthesis: ResearchSynthesis = Field(default_factory=ResearchSynthesis)
    evidence_summary: List[EvidenceRecord] = Field(default_factory=list)
    contradiction_alerts: List[ContradictionItem] = Field(default_factory=list)
    citations: List[Citation] = Field(default_factory=list)
    evidence_cards: List[Dict[str, Any]] = Field(default_factory=list, description="Structured evidence cards for UI rendering")
    suggested_followups: List[str] = Field(default_factory=list, description="Recommended follow-up research queries")
    strategic_decision: str = Field(default="", description="GO / CAUTION / NO-GO decision")
    generation_mode: str = Field(default="deterministic_fallback", description="Generation mode: 'gemini' or 'deterministic_fallback'")
    llm_model: Optional[str] = Field(default=None, description="Model name used if generation_mode is 'gemini'")
    validation_result: Optional[ReportValidationResult] = Field(default=None, description="Pre-PDF export validation result")
    export_metadata: Optional[Dict[str, str]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
