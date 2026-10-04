"""
Utility functions for Response Generation / Assembly Agent (RGA).
Provides citation building, evidence card formatting, follow-up query generation,
pre-PDF export report validation, and markdown answer assembly.
"""

import logging
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.models.common import Citation, SourceType
from app.models.contradiction import ContradictionAnalysisResult
from app.models.evidence import EvidenceRecord
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult
from app.models.response import ReportValidationResult, ResearchResponse
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)


def build_evidence_cards(ranking_result: Optional[EvidenceRankingResult]) -> List[Dict[str, Any]]:
    """Build structured evidence cards for UI display from ranked evidence items."""
    if not ranking_result or not ranking_result.ranked_items:
        return []

    cards: List[Dict[str, Any]] = []
    for item in ranking_result.ranked_items:
        ev = item.evidence
        card = {
            "card_id": str(uuid4()),
            "ranking_position": item.ranking_position,
            "eqs": round(item.eqs, 4),
            "identifier": ev.identifier,
            "title": ev.title,
            "source": ev.source.value if isinstance(ev.source, SourceType) else str(ev.source),
            "study_type": ev.study_type or "Unspecified Study",
            "citation_count": ev.citation_count if ev.citation_count is not None else 0,
            "publication_date": ev.publication_date or "N/A",
            "url": ev.url or "",
            "abstract_content": ev.abstract_content or "",
            "relevance_category": getattr(item, "relevance_category", "DIRECT TARGET-INDICATION EVIDENCE"),
            "score_components": {
                "semantic_similarity": round(item.semantic_similarity, 4),
                "study_type_score": round(item.study_type_score, 4),
                "recency_score": round(item.recency_score, 4),
                "citation_score": round(item.citation_score, 4),
                "impact_factor": round(item.impact_factor, 4),
            },
        }
        cards.append(card)

    return cards


def build_citations(
    ranking_result: Optional[EvidenceRankingResult],
    evidence_summary: Optional[List[EvidenceRecord]] = None,
) -> List[Citation]:
    """Generate Citation objects preserving original evidence metadata and identifiers."""
    citations: List[Citation] = []
    seen_identifiers = set()

    records_to_process: List[EvidenceRecord] = []
    if ranking_result and ranking_result.ranked_items:
        records_to_process.extend([item.evidence for item in ranking_result.ranked_items])
    if evidence_summary:
        records_to_process.extend(evidence_summary)

    for ev in records_to_process:
        if ev.identifier in seen_identifiers:
            continue
        seen_identifiers.add(ev.identifier)

        cit = Citation(
            id=ev.evidence_id,
            source_type=ev.source if isinstance(ev.source, SourceType) else SourceType.OTHER,
            identifier=ev.identifier,
            title=ev.title,
            url=ev.url,
            authors=ev.authors or [],
            publication_date=ev.publication_date,
        )
        citations.append(cit)

    return citations


def generate_followup_queries(
    structured_query: Optional[StructuredQuery],
    synthesis: ResearchSynthesis,
    contradiction_result: Optional[ContradictionAnalysisResult] = None,
) -> List[str]:
    """Generate relevant follow-up research queries based on pipeline context."""
    mol_name = (
        structured_query.molecules[0].name
        if (structured_query and structured_query.molecules)
        else "Target Compound"
    )
    indication = (
        structured_query.target_indication
        if (structured_query and structured_query.target_indication)
        else "Target Indication"
    )

    followups: List[str] = [
        f"What are the specific molecular mechanism details and binding affinities of {mol_name} in {indication}?",
        f"Are there active Phase 3 clinical trials or observational cohorts for {mol_name} in {indication}?",
        f"What primary adverse drug reactions or toxicity profiles are associated with {mol_name} repurposing?",
    ]

    if contradiction_result and (
        contradiction_result.high_risk_flag or contradiction_result.contradictions
    ):
        followups.append(
            f"How do conflicting trial outcomes for {mol_name} compare across dosage levels and patient sub-cohorts?"
        )

    return followups


def validate_report_for_export(
    response: ResearchResponse,
    structured_query: Optional[StructuredQuery] = None,
) -> ReportValidationResult:
    """Execute pre-PDF export validation to ensure report meets quality rules."""
    missing_fields: List[str] = []
    issues: List[str] = []

    synthesis = response.structured_synthesis

    # Rule 1: Executive Summary presence
    if not synthesis or not synthesis.executive_summary or not synthesis.executive_summary.strip():
        missing_fields.append("executive_summary")
        issues.append("Executive summary is missing or blank.")

    # Rule 2: Grounding / Query presence
    if not response.query_id:
        missing_fields.append("query_id")
        issues.append("Associated research query_id is missing.")

    # Rule 3: Evidence cards or citations presence when dataset non-empty
    if not response.evidence_cards and not response.citations and not response.evidence_summary:
        if synthesis and "Insufficient evidence" not in synthesis.executive_summary:
            issues.append("Report has synthesis content but no evidence cards or citations are attached.")

    # Rule 4: Strategic decision presence
    decision = response.strategic_decision or (synthesis.strategic_decision_go_no_go if synthesis else "")
    if not decision or not decision.strip():
        missing_fields.append("strategic_decision")
        issues.append("Strategic decision (GO / CAUTION / NO-GO) is unassigned.")

    is_valid = len(missing_fields) == 0 and len([i for i in issues if "missing" in i.lower()]) == 0
    can_export = is_valid and (synthesis is not None and bool(synthesis.executive_summary))

    return ReportValidationResult(
        is_valid=is_valid,
        missing_fields=missing_fields,
        validation_issues=issues,
        can_export_pdf=can_export,
    )


def format_bibtex_citations(citations: List[Citation]) -> str:
    """Format citations list as a standard BibTeX string for reference managers."""
    if not citations:
        return "% No citations available for export\n"

    entries: List[str] = []
    for cit in citations:
        cite_key = cit.identifier.replace(":", "_").replace("-", "_")
        author_str = " and ".join(cit.authors) if cit.authors else "Pharmalyx Research Group"
        year_str = cit.publication_date[:4] if cit.publication_date and len(cit.publication_date) >= 4 else "2024"
        entry = (
            f"@article{{{cite_key},\n"
            f"  author = {{{author_str}}},\n"
            f"  title = {{{cit.title}}},\n"
            f"  journal = {{{cit.source_type.value}}},\n"
            f"  year = {{{year_str}}},\n"
            f"  note = {{Identifier: {cit.identifier}}}\n"
            f"}}"
        )
        entries.append(entry)

    return "\n\n".join(entries)


def format_csv_citations(citations: List[Citation]) -> str:
    """Format citations list as a CSV string for tabular export."""
    headers = "ID,Identifier,Source_Type,Title,Publication_Date,URL"
    if not citations:
        return f"{headers}\n"

    lines: List[str] = [headers]
    for cit in citations:
        title_clean = f'"{cit.title.replace(chr(34), chr(34)+chr(34))}"'
        pub_date = cit.publication_date or ""
        url = cit.url or ""
        lines.append(f"{cit.id},{cit.identifier},{cit.source_type.value},{title_clean},{pub_date},{url}")

    return "\n".join(lines)


def assemble_final_answer(
    synthesis: ResearchSynthesis,
    ranking_result: Optional[EvidenceRankingResult] = None,
    contradiction_result: Optional[ContradictionAnalysisResult] = None,
    structured_query: Optional[StructuredQuery] = None,
) -> str:
    """Assemble final human-readable peer-reviewed research answer in markdown format."""
    mol_name = (
        structured_query.molecules[0].name
        if (structured_query and structured_query.molecules)
        else "Target Compound"
    )
    indication = (
        structured_query.target_indication
        if (structured_query and structured_query.target_indication)
        else "Target Clinical Indication"
    )

    decision = synthesis.strategic_decision_go_no_go or "GO"

    sections: List[str] = [
        f"# PHARMALYX RESEARCH REPORT: {mol_name.upper()} FOR {indication.upper()}",
        f"**Strategic Decision:** `{decision}`",
        "",
        "## 1. Executive Summary",
        synthesis.executive_summary,
        "",
        "## 2. Molecule & Approved Uses Overview",
        f"- **Molecule Overview:** {synthesis.molecule_overview}",
        f"- **Approved Indications:** {synthesis.approved_uses}",
        "",
        "## 3. Target Indication & Clinical Evidence",
        f"### Target Indication Analysis",
        synthesis.target_indication_analysis,
        "",
        f"### Clinical Evidence Breakdown",
        synthesis.clinical_evidence,
        "",
        f"### Active Clinical Trials",
        synthesis.active_trials,
        "",
        "## 4. Evidence Strength & Contradiction Analysis",
        f"### Evidence Strength",
        synthesis.evidence_strength,
        "",
        f"### Contradiction Detection Findings",
        synthesis.contradictions_summary,
        "",
        f"### Safety & Adverse Risk Assessment",
        synthesis.safety_risks,
        "",
        "## 5. Repurposing & Regulatory Feasibility",
        f"- **Regulatory Feasibility:** {synthesis.regulatory_feasibility}",
        f"- **Repurposing Assessment:** {synthesis.repurposing_assessment}",
    ]

    return "\n".join(sections)
