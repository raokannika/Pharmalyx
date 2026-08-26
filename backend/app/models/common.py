from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class SourceType(str, Enum):
    PUBMED = "PUBMED"
    CLINICAL_TRIALS = "CLINICAL_TRIALS"
    DRUGBANK = "DRUGBANK"
    OTHER = "OTHER"


class AgentStatus(str, Enum):
    IDLE = "IDLE"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class NLIRelationship(str, Enum):
    CONTRADICTION = "CONTRADICTION"
    ENTAILMENT = "ENTAILMENT"
    NEUTRAL = "NEUTRAL"


class Citation(BaseModel):
    id: str
    source_type: SourceType
    identifier: str
    title: str = Field(min_length=1)
    url: Optional[str] = None
    authors: List[str] = Field(default_factory=list)
    publication_date: Optional[str] = None


class MoleculeEntity(BaseModel):
    name: str = Field(min_length=1)
    chemical_formula: Optional[str] = None
    cas_number: Optional[str] = None
    drugbank_id: Optional[str] = None
    synonyms: List[str] = Field(default_factory=list)
    target_mechanism: Optional[str] = None
