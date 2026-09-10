"""
Utility functions for Summarisation Agent (SA).
Provides deterministic evidence aggregation, section formatting, and decision evaluation.
"""

import logging
from typing import List, Optional

from app.models.common import SourceType, NLIRelationship
from app.models.contradiction import ContradictionAnalysisResult
from app.models.ranking import RankedEvidenceItem

logger = logging.getLogger(__name__)

INSUFFICIENT_EVIDENCE_MSG = "Insufficient evidence available in the retrieved dataset."


def extract_clinical_evidence_summary(ranked_items: List[RankedEvidenceItem]) -> str:
    """Format structured clinical evidence list from ranked evidence items."""
    if not ranked_items:
        return INSUFFICIENT_EVIDENCE_MSG

    lines: List[str] = []
    for item in ranked_items:
        ev = item.evidence
        title_str = ev.title
        id_str = ev.identifier
        eqs_str = f"{item.eqs:.2f}"
        st_str = ev.study_type or "Unspecified Study"
        cits_str = f"{ev.citation_count}" if ev.citation_count is not None else "N/A"
        lines.append(
            f"- [{id_str}] Rank #{item.ranking_position} (EQS: {eqs_str}): {title_str} "
            f"({st_str}, Citations: {cits_str})."
        )

    return "\n".join(lines)


def extract_active_trials_summary(ranked_items: List[RankedEvidenceItem]) -> str:
    """Format active clinical trials summary from clinical trial records."""
    trial_items = [
        item for item in ranked_items if item.evidence.source == SourceType.CLINICAL_TRIALS
    ]
    if not trial_items:
        return INSUFFICIENT_EVIDENCE_MSG

    lines: List[str] = []
    for item in trial_items:
        ev = item.evidence
        lines.append(
            f"- [{ev.identifier}] {ev.title} ({ev.study_type or 'Clinical Trial'}, "
            f"Date: {ev.publication_date or 'N/A'})."
        )
    return "\n".join(lines)


def extract_evidence_strength(ranked_items: List[RankedEvidenceItem]) -> str:
    """Summarize overall evidence strength based on top EQS scores and study types."""
    if not ranked_items:
        return INSUFFICIENT_EVIDENCE_MSG

    top_eqs = ranked_items[0].eqs
    count = len(ranked_items)
    study_types = {item.evidence.study_type for item in ranked_items if item.evidence.study_type}

    st_summary = ", ".join(sorted(study_types)) if study_types else "unspecified designs"

    if top_eqs >= 0.70:
        strength = "HIGH"
    elif top_eqs >= 0.50:
        strength = "MODERATE"
    else:
        strength = "LOW"

    return (
        f"Overall evidence strength is assessed as {strength} (Top EQS score: {top_eqs:.2f}). "
        f"Dataset comprises {count} evidence records across: {st_summary}."
    )


def format_contradictions_summary(contradiction_result: Optional[ContradictionAnalysisResult]) -> str:
    """Format summary of contradiction detection findings."""
    if not contradiction_result or not contradiction_result.contradictions:
        return "No significant contradictions or conflicting findings were detected across the analyzed evidence set."

    contradictory_items = [
        c for c in contradiction_result.contradictions if c.nli_relationship == NLIRelationship.CONTRADICTION
    ]

    if not contradictory_items:
        return (
            f"Analyzed {len(contradiction_result.contradictions)} evidence pairs. "
            "No direct contradictory claims detected; findings are supportive or topic-neutral."
        )

    lines: List[str] = [
        f"WARNING: Detected {len(contradictory_items)} contradictory claim pairs (High Risk Flag: {contradiction_result.high_risk_flag}):"
    ]
    for c in contradictory_items:
        lines.append(
            f"- Contradiction ID [{c.contradiction_id[:8]}]: {c.claim_1} VS {c.claim_2} "
            f"(ContraScore: {c.contra_score:.2f}, Alert: {c.alert_status})."
        )

    return "\n".join(lines)


def evaluate_strategic_decision(
    ranked_items: List[RankedEvidenceItem],
    contradiction_result: Optional[ContradictionAnalysisResult],
) -> str:
    """Determine strategic GO / NO-GO recommendation based on evidence strength and contradiction risk."""
    if not ranked_items:
        return "NO-GO (Insufficient Evidence)"

    if contradiction_result and (contradiction_result.high_risk_flag or any(
        c.nli_relationship == NLIRelationship.CONTRADICTION for c in contradiction_result.contradictions
    )):
        return "NO-GO (Conflicting Evidence / High Contradiction Risk)"

    top_eqs = ranked_items[0].eqs
    if top_eqs >= 0.70:
        return "GO (Consistent High-Quality Evidence)"
    elif top_eqs >= 0.50:
        return "CONDITIONAL GO (Requires Further Clinical Validation)"
    else:
        return "NO-GO (Low Evidence Quality Score)"
