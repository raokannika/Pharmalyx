from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4
from pydantic import BaseModel, Field
from app.models.common import Citation
from app.models.contradiction import ContradictionItem
from app.models.evidence import EvidenceRecord
from app.models.synthesis import ResearchSynthesis


class ResearchResponse(BaseModel):
    response_id: str = Field(default_factory=lambda: str(uuid4()))
    query_id: str = Field(..., description="Associated research query ID")
    final_answer: str = Field(default="", description="Final synthesized research answer")
    structured_synthesis: ResearchSynthesis = Field(default_factory=ResearchSynthesis)
    evidence_summary: List[EvidenceRecord] = Field(default_factory=list)
    contradiction_alerts: List[ContradictionItem] = Field(default_factory=list)
    citations: List[Citation] = Field(default_factory=list)
    export_metadata: Optional[Dict[str, str]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
