from datetime import datetime
from typing import List, Optional
from uuid import uuid4
from pydantic import BaseModel, Field, field_validator
from app.models.common import MoleculeEntity


class StructuredQuery(BaseModel):
    query_id: str = Field(default_factory=lambda: str(uuid4()))
    original_query: str = Field(..., min_length=1, description="Raw user research query")
    intent: str = Field(default="general_research", description="Identified query intent")
    molecules: List[MoleculeEntity] = Field(default_factory=list)
    target_indication: Optional[str] = None
    temporal_information: Optional[str] = None
    extracted_keywords: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("original_query")
    @classmethod
    def validate_non_empty_query(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("original_query must not be empty or blank")
        return v.strip()
