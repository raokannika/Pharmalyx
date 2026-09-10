"""
Service layer for Summarisation Agent (SA).
Synthesizes EvidenceRankingResult and ContradictionAnalysisResult into a structured 17-section ResearchSynthesis.
"""

import logging
from typing import Optional

from app.agents.sa.utils import (
    INSUFFICIENT_EVIDENCE_MSG,
    evaluate_strategic_decision,
    extract_active_trials_summary,
    extract_clinical_evidence_summary,
    extract_evidence_strength,
    format_contradictions_summary,
)
from app.models.common import SourceType, NLIRelationship
from app.models.contradiction import ContradictionAnalysisResult
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult
from app.models.synthesis import ResearchSynthesis

logger = logging.getLogger(__name__)


class SummarisationService:
    """Business logic service executing structured research synthesis."""

    def synthesize(
        self,
        ranking_result: EvidenceRankingResult,
        contradiction_result: Optional[ContradictionAnalysisResult] = None,
        structured_query: Optional[StructuredQuery] = None,
    ) -> ResearchSynthesis:
        """Synthesize ranked evidence and contradiction analysis into ResearchSynthesis.

        Args:
            ranking_result: Input EvidenceRankingResult Pydantic model.
            contradiction_result: Optional ContradictionAnalysisResult model.
            structured_query: Optional StructuredQuery model for query metadata context.

        Returns:
            ResearchSynthesis Pydantic model.
        """
        logger.info(f"SummarisationService synthesizing research for query ID: {ranking_result.query_id}")

        items = ranking_result.ranked_items

        # Extract molecule names if available
        molecule_names = []
        if structured_query and structured_query.molecules:
            molecule_names = [m.name for m in structured_query.molecules]
        elif items:
            for item in items:
                if item.evidence.source == SourceType.DRUGBANK:
                    # e.g., "DrugBank Monograph: Metformin Pharmacokinetics..."
                    title_parts = item.evidence.title.split(":")
                    if len(title_parts) > 1:
                        mol_candidate = title_parts[1].strip().split()[0]
                        if mol_candidate and mol_candidate not in molecule_names:
                            molecule_names.append(mol_candidate)

        mol_str = ", ".join(molecule_names) if molecule_names else "Target Compound"

        # Extract target indication
        indication_str = (
            structured_query.target_indication
            if structured_query and structured_query.target_indication
            else "Target Clinical Indication"
        )

        # 1. Executive Summary
        if not items:
            exec_summary = INSUFFICIENT_EVIDENCE_MSG
        elif contradiction_result and (contradiction_result.high_risk_flag or any(
            c.nli_relationship == NLIRelationship.CONTRADICTION for c in (contradiction_result.contradictions or [])
        )):
            exec_summary = (
                f"Executive Summary for {mol_str} in {indication_str}: "
                f"Retrieved dataset contains {len(items)} evidence records. "
                f"WARNING: Contradictory findings detected across study sources. Evidence is conflicting and requires risk mitigation."
            )
        else:
            top_title = items[0].evidence.title
            exec_summary = (
                f"Executive Summary for {mol_str} in {indication_str}: "
                f"Retrieved dataset contains {len(items)} ranked evidence records. "
                f"Top evidence item: '{top_title}' (EQS: {items[0].eqs:.2f}). Evidence presents consistent clinical findings."
            )

        # 2. Molecule Overview
        db_items = [i for i in items if i.evidence.source == SourceType.DRUGBANK]
        if db_items:
            mol_overview = f"Molecule Profile ({mol_str}): {db_items[0].evidence.abstract_content or db_items[0].evidence.title}"
        elif items:
            mol_overview = f"Molecule Profile ({mol_str}): Identified in scientific literature records."
        else:
            mol_overview = INSUFFICIENT_EVIDENCE_MSG

        # 3. Approved Uses
        approved_uses = mol_overview if db_items else INSUFFICIENT_EVIDENCE_MSG

        # 4. Target Indication Analysis
        target_indication_analysis = (
            f"Target Indication: {indication_str}. Evaluated across {len(items)} evidence records."
            if items
            else INSUFFICIENT_EVIDENCE_MSG
        )

        # 5. Unmet Medical Need
        unmet_medical_need = INSUFFICIENT_EVIDENCE_MSG

        # 6. Clinical Evidence
        clinical_evidence = extract_clinical_evidence_summary(items)

        # 7. Active Trials
        active_trials = extract_active_trials_summary(items)

        # 8. Patent Landscape
        patent_landscape = INSUFFICIENT_EVIDENCE_MSG

        # 9. Freedom-to-Operate
        freedom_to_operate = INSUFFICIENT_EVIDENCE_MSG

        # 10. Market Opportunity
        market_opportunity = INSUFFICIENT_EVIDENCE_MSG

        # 11. Competitive Landscape
        competitive_landscape = INSUFFICIENT_EVIDENCE_MSG

        # 12. Regulatory Feasibility
        ct_items = [i for i in items if i.evidence.source == SourceType.CLINICAL_TRIALS]
        if ct_items:
            regulatory_feasibility = f"Regulatory Phase Progress: {ct_items[0].evidence.study_type or 'Clinical Trial'} logged in registry [{ct_items[0].evidence.identifier}]."
        else:
            regulatory_feasibility = INSUFFICIENT_EVIDENCE_MSG

        # 13. Evidence Strength
        evidence_strength = extract_evidence_strength(items)

        # 14. Contradictions Summary
        contradictions_summary = format_contradictions_summary(contradiction_result)

        # 15. Safety Risks
        safety_risks = (
            "Safety and adverse risk metrics evaluated during contradiction analysis."
            if contradiction_result
            else INSUFFICIENT_EVIDENCE_MSG
        )

        # 16. Repurposing Assessment
        if not items:
            repurposing_assessment = INSUFFICIENT_EVIDENCE_MSG
        elif contradiction_result and (contradiction_result.high_risk_flag or any(
            c.nli_relationship == NLIRelationship.CONTRADICTION for c in (contradiction_result.contradictions or [])
        )):
            repurposing_assessment = (
                f"Repurposing Assessment for {mol_str} in {indication_str}: "
                f"HIGH RISK due to conflicting findings detected in literature."
            )
        else:
            repurposing_assessment = (
                f"Repurposing Assessment for {mol_str} in {indication_str}: "
                f"FEASIBLE based on consistent preclinical and clinical trial evidence."
            )

        # 17. Strategic Decision — GO / NO-GO
        strategic_decision_go_no_go = evaluate_strategic_decision(items, contradiction_result)

        logger.info(f"Synthesized ResearchSynthesis successfully. Strategic Decision: {strategic_decision_go_no_go}")

        return ResearchSynthesis(
            executive_summary=exec_summary,
            molecule_overview=mol_overview,
            approved_uses=approved_uses,
            target_indication_analysis=target_indication_analysis,
            unmet_medical_need=unmet_medical_need,
            clinical_evidence=clinical_evidence,
            active_trials=active_trials,
            patent_landscape=patent_landscape,
            freedom_to_operate=freedom_to_operate,
            market_opportunity=market_opportunity,
            competitive_landscape=competitive_landscape,
            regulatory_feasibility=regulatory_feasibility,
            evidence_strength=evidence_strength,
            contradictions_summary=contradictions_summary,
            safety_risks=safety_risks,
            repurposing_assessment=repurposing_assessment,
            strategic_decision_go_no_go=strategic_decision_go_no_go,
        )
