from typing import List, Optional
from uuid import uuid4
from pydantic import BaseModel, Field, field_validator
from app.models.common import SourceType


class EvidenceRecord(BaseModel):
    evidence_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str = Field(..., min_length=1, description="Title of scientific paper or trial")
    source: SourceType = Field(default=SourceType.OTHER)
    identifier: str = Field(..., description="PMID, NCT ID, or DrugBank ID")
    abstract_content: Optional[str] = None
    publication_date: Optional[str] = None
    authors: List[str] = Field(default_factory=list)
    citation_count: Optional[int] = Field(default=None, ge=0)
    study_type: Optional[str] = None
    url: Optional[str] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("title must not be empty or blank")
        return v.strip()


class RetrievedEvidenceSet(BaseModel):
    query_id: str
    records: List[EvidenceRecord] = Field(default_factory=list)
    total_retrieved: int = Field(default=0, ge=0)
