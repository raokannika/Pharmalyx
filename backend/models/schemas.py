"""
Pharmalyx — Production-Grade Pydantic Data Models & Contracts.

Defines strict schemas for all 6 pipeline agents, molecule grounding,
source provenance, contradiction reporting, and report validation.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# =============================================================================
# ENUMS
# =============================================================================

class IntentType(str, Enum):
    DRUG_REPURPOSING = "drug_repurposing"
    EVIDENCE_RETRIEVAL = "evidence_retrieval"
    DRUG_INTERACTION = "drug_interaction"
    CLINICAL_TRIAL = "clinical_trial"
    CONTRADICTION_CHECK = "contradiction_check"
    DRUG_COMPARISON = "drug_comparison"
    GENERAL_SUMMARY = "general_summary"


class EvidenceStrength(str, Enum):
    STRONG = "Strong"
    MODERATE = "Moderate"
    WEAK = "Weak"
    INSUFFICIENT = "Insufficient"


class DocumentSource(str, Enum):
    PUBMED = "pubmed"
    CLINICALTRIALS = "clinicaltrials"
    DRUGBANK = "drugbank"
    PATENT = "patent"
    IQVIA = "iqvia"


class SourceStatus(str, Enum):
    SUCCESS = "success"
    UNAVAILABLE = "unavailable"
    EMPTY = "empty"
    TIMEOUT = "timeout"
    ERROR = "error"


class Severity(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# =============================================================================
# MOLECULE GROUNDING & QUERY CONTEXT
# =============================================================================

class MoleculeGrounding(BaseModel):
    """
    Non-negotiable query anchoring context preserved across all 6 downstream agents.
    Prevents LLMs from losing molecule context or drifting into generic reports.
    """
    primary_molecule: str = "Unspecified Molecule"
    molecule_identified: bool = False
    target_indication: str = "Unspecified Indication"
    patient_population: str = "General Population"
    therapy_area: str = "General Medicine"
    geography: str = "Global"
    time_horizon: str = "5 Years"
    user_intent: IntentType = IntentType.DRUG_REPURPOSING


class ConversationMessage(BaseModel):
    role: str = "user"  # "user" | "assistant"
    content: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class UserPreferences(BaseModel):
    verbosity: str = "standard"  # brief | standard | detailed
    temporal_preference: str = "recent"  # recent | all
    study_type_preference: list[str] = Field(default_factory=lambda: ["all"])


class QueryRequest(BaseModel):
    """Incoming research request from Flutter frontend."""
    raw_query: str
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_history: list[ConversationMessage] = Field(default_factory=list)
    user_preferences: UserPreferences = Field(default_factory=UserPreferences)
    bypass_cache: bool = False


# =============================================================================
# AGENT 1: QUERY UNDERSTANDING AGENT (QUA) CONTRACT
# =============================================================================

class ExtractedEntity(BaseModel):
    entity_text: str = ""
    entity_type: str = ""  # Drug, Disease, Gene, Protein, Outcome, Population, Procedure
    canonical_name: str = ""
    mesh_id: str | None = ""
    confidence: float = 0.0


class TemporalFilter(BaseModel):
    from_year: int = 2018
    to_year: int = 2025
    recency_bias: bool = True


class StructuredQuery(BaseModel):
    """Output contract for Agent 1 (QUA)."""
    grounding: MoleculeGrounding = Field(default_factory=MoleculeGrounding)
    entities: list[ExtractedEntity] = Field(default_factory=list)
    expanded_terms: dict[str, list[str]] = Field(default_factory=dict)
    temporal_filter: TemporalFilter = Field(default_factory=TemporalFilter)
    comparison_mode: bool = False
    comparison_entities: list[str] = Field(default_factory=list)
    pubmed_query_string: str = ""
    clinicaltrials_params: dict[str, str] = Field(default_factory=dict)
    is_followup: bool = False
    resolved_from_history: bool = False
    processing_time_ms: int = 0


# =============================================================================
# AGENT 2: RETRIEVAL AGENT (RA) CONTRACT & PROVENANCE
# =============================================================================

class UnifiedDocument(BaseModel):
    """Normalised document schema with full provenance and simulation flags."""
    doc_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: DocumentSource = DocumentSource.PUBMED
    pmid: str | None = None
    doi: str | None = None
    nct_id: str | None = None
    drugbank_id: str | None = None
    patent_id: str | None = None

    title: str = ""
    abstract: str = ""
    full_text: str | None = None
    authors: list[str] = Field(default_factory=list)
    journal: str | None = None
    publication_date: str | None = None
    publication_year: int | None = None
    study_type_raw: str | None = None

    mesh_terms: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    citation_count: int = 0
    impact_factor: float = 0.0
    url: str = ""

    # Relevance & Provenance
    molecule_relevance: float = 0.0
    indication_relevance: float = 0.0
    relevance_tier: int = 1  # 1=Direct Primary, 2=Comparator/Combo, 3=Background/Concomitant, 4=Indirect/Indication-only, 5=Unrelated
    relevance_label: str = "Direct Primary Evidence"
    query_relevance_score: float = 1.0
    is_simulated: bool = False  # Explicit distinction between real vs prototype data
    retrieval_method: str = "api_keyword"


class RetrievalStats(BaseModel):
    pubmed_status: SourceStatus = SourceStatus.SUCCESS
    clinicaltrials_status: SourceStatus = SourceStatus.SUCCESS
    drugbank_status: SourceStatus = SourceStatus.SUCCESS
    patents_status: SourceStatus = SourceStatus.SUCCESS

    pubmed_fetched: int = 0
    clinicaltrials_fetched: int = 0
    drugbank_fetched: int = 0
    patents_fetched: int = 0

    total_after_dedup: int = 0
    retrieval_time_ms: int = 0

    # Staged Query Relaxation tracking
    relaxation_applied: bool = False
    relaxation_stage: int = 0
    relaxation_notes: str = ""


class RetrievalResult(BaseModel):
    """Output contract for Agent 2 (RA)."""
    documents: list[UnifiedDocument] = Field(default_factory=list)
    stats: RetrievalStats = Field(default_factory=RetrievalStats)


# =============================================================================
# AGENT 3: EVIDENCE RANKING AGENT (ERA) CONTRACT
# =============================================================================

class EQSComponents(BaseModel):
    semantic_similarity: float = 0.0
    journal_impact: float = 0.0
    recency: float = 0.0
    citation_impact: float = 0.0
    study_quality: float = 0.0
    journal_impact_available: bool = True
    citation_impact_available: bool = True
    renormalized: bool = False
    calculation_basis: str = ""


class RankedDocument(UnifiedDocument):
    """Ranked document contract with EQS composite score and justification."""
    eqs_score: float = 0.0
    final_rank_score: float = 0.0
    eqs_components: EQSComponents = Field(default_factory=EQSComponents)
    study_type: str = "unknown"
    relevance_explanation: str = ""


# =============================================================================
# AGENT 4: CONTRADICTION DETECTION AGENT (CDA) CONTRACT
# =============================================================================

class ContradictionPair(BaseModel):
    pair_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    claim_1_text: str = ""
    claim_1_source: str = ""
    claim_1_pmid: str | None = None
    claim_2_text: str = ""
    claim_2_source: str = ""
    claim_2_pmid: str | None = None
    shared_entity: str = ""
    contra_score: float = 0.0
    nli_label: str = ""
    nli_confidence: float = 0.0
    topic_overlap: float = 0.0
    is_potential_contradiction: bool = True
    explanation: str = ""
    endpoint: str = ""
    difference_summary: str = ""
    conflict_nature: str = ""


class ContradictionReport(BaseModel):
    """Output contract for Agent 4 (CDA)."""
    contradiction_pairs: list[ContradictionPair] = Field(default_factory=list)
    contradiction_alert: bool = False
    contradiction_count: int = 0
    high_confidence_count: int = 0
    analysis_performed: bool = False
    insufficient_evidence: bool = False
    status_message: str = ""


# =============================================================================
# AGENT 5: SUMMARISATION AGENT (SA) CONTRACT — 17 REPURPOSING SECTIONS
# =============================================================================

class KeyFinding(BaseModel):
    finding: str = ""
    citation: str = ""
    pmid: str | None = None
    evidence_level: str = "Moderate"  # High | Moderate | Low


class RecommendedReading(BaseModel):
    title: str = ""
    citation: str = ""
    pmid: str | None = None
    justification: str = ""


class EvidenceSummary(BaseModel):
    """
    Output contract for Agent 5 (SA).
    Provides structured drug-repurposing insights across 17 sections.
    """
    # Molecule & Indication Anchors
    primary_molecule: str = ""
    target_indication: str = ""
    molecule_identified: bool = True

    # 17 Repurposing Sections
    executive_summary: str = ""
    molecule_overview: str = ""
    current_approved_uses: str = ""
    target_indication_analysis: str = ""
    unmet_medical_need: str = ""
    clinical_evidence_synthesis: str = ""
    ongoing_completed_trials: str = ""
    patent_ip_landscape: str = ""
    fto_considerations: str = ""
    market_opportunity: str = ""
    competitive_landscape: str = ""
    regulatory_feasibility: str = ""
    evidence_strength: EvidenceStrength = EvidenceStrength.MODERATE
    evidence_strength_rationale: str = ""
    contradictions_uncertainties: str = ""
    risks_limitations: str = ""
    repurposing_opportunity_assessment: str = ""
    final_decision_recommendation: str = ""

    # Legacy fields
    main_summary: str = ""
    key_findings: list[KeyFinding] = Field(default_factory=list)
    study_populations: str = ""
    methodological_limitations: str = ""
    conflict_summary: str | None = None
    recommended_readings: list[RecommendedReading] = Field(default_factory=list)
    processing_time_ms: int = 0
    primary_synthesis_count: int = 0
    safety_relevant_count: int = 0
    unique_studies_count: int = 0


# =============================================================================
# AGENT 6: RESPONSE GENERATION AGENT (RGA) CONTRACT & FRONTEND CARDS
# =============================================================================

class EvidenceCard(BaseModel):
    doc_id: str = ""
    title: str = ""
    authors_short: str = ""
    journal: str = ""
    year: int = 0
    pmid: str | None = None
    doi: str | None = None
    url: str = ""
    abstract_excerpt: str = ""
    study_type: str = ""
    eqs_score: float = 0.0
    final_rank_score: float = 0.0
    relevance_tier: int = 1
    relevance_label: str = ""
    query_relevance_score: float = 1.0
    eqs_components: EQSComponents = Field(default_factory=EQSComponents)
    source: str = ""
    is_simulated: bool = False
    has_contradiction: bool = False
    contradiction_badge: str | None = None


class ContradictionAlert(BaseModel):
    alert_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    severity: Severity = Severity.MEDIUM
    entity: str = ""
    headline: str = ""
    claim_1_excerpt: str = ""
    claim_1_source: str = ""
    claim_2_excerpt: str = ""
    claim_2_source: str = ""
    contra_score: float = 0.0
    explanation: str = ""
    endpoint: str = ""
    difference_summary: str = ""
    conflict_nature: str = ""


class QueryResponse(BaseModel):
    """Final validated response returned to Flutter frontend."""
    # Anchors
    primary_molecule: str = ""
    target_indication: str = ""
    molecule_identified: bool = True

    # Main Response
    response_text: str = ""
    intent_label: str = ""
    entity_labels: list[str] = Field(default_factory=list)

    evidence_cards: list[EvidenceCard] = Field(default_factory=list)
    contradiction_alerts: list[ContradictionAlert] = Field(default_factory=list)

    follow_up_suggestions: list[str] = Field(default_factory=list)
    evidence_strength: str = ""
    evidence_strength_rationale: str = ""

    # Structured Summary & 17 Sections
    evidence_summary: EvidenceSummary = Field(default_factory=EvidenceSummary)

    # Legacy fields
    main_summary: str = ""
    key_findings: list[KeyFinding] = Field(default_factory=list)
    study_populations: str = ""
    methodological_limitations: str = ""
    recommended_readings: list[RecommendedReading] = Field(default_factory=list)

    # Source Health Status
    source_statuses: dict[str, str] = Field(default_factory=dict)

    # Metadata
    total_sources_retrieved: int = 0
    sources_analysed: int = 0
    processing_time_ms: int = 0
    session_id: str = ""
    relaxation_applied: bool = False
    relaxation_notes: str = ""

    # Export
    is_valid_for_pdf: bool = True
    validation_warnings: list[str] = Field(default_factory=list)
    bibtex: str = ""
    csv_rows: list[dict[str, Any]] = Field(default_factory=list)


# =============================================================================
# REPORT VALIDATION FOR PDF EXPORT
# =============================================================================

class ReportValidationResult(BaseModel):
    """Validation report used before PDF export."""
    is_valid: bool = True
    molecule_identified: bool = True
    primary_molecule: str = ""
    target_indication: str = ""
    missing_fields: list[str] = Field(default_factory=list)
    validation_warnings: list[str] = Field(default_factory=list)


class SessionContext(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_history: list[ConversationMessage] = Field(default_factory=list)
    user_preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
