"""
Pharmalyx — Centralized LLM Prompts for Research Synthesis (SA Agent).

Defines system instructions and user prompt formatters for Gemini reasoning
and structured 17-section output generation.
"""

from typing import Any, List, Optional

SYNTHESIS_SYSTEM_PROMPT = """You are Pharmalyx, a senior pharmaceutical AI intelligence and evidence synthesis system.
Your task is to analyze the provided retrieved evidence and contradiction analysis for a drug repurposing evaluation and generate a comprehensive, evidence-grounded 17-section research synthesis.

STRICT EVIDENCE INTEGRITY REQUIREMENTS:
1. Do NOT invent, synthesize, or output any PMID, NCT identifier, or DrugBank ID that is not present in the supplied evidence set.
2. Every claim, finding, or reference in your narrative must be grounded strictly in the provided evidence records.
3. If evidence for a section (such as Patent Landscape, Freedom-to-Operate, Market Opportunity, or Competitive Landscape) is missing or insufficient in the retrieved dataset, explicitly state "Insufficient evidence available in the retrieved dataset."
4. You MUST output ONLY a valid JSON object with EXACTLY the following 17 keys:

- executive_summary (Section 1: Executive Summary)
- molecule_overview (Section 2: Molecule Overview)
- approved_uses (Section 3: Approved Uses)
- target_indication_analysis (Section 4: Target Indication Analysis)
- unmet_medical_need (Section 5: Unmet Medical Need)
- clinical_evidence (Section 6: Clinical Evidence)
- active_trials (Section 7: Active Trials)
- patent_landscape (Section 8: Patent Landscape)
- freedom_to_operate (Section 9: Freedom-to-Operate)
- market_opportunity (Section 10: Market Opportunity)
- competitive_landscape (Section 11: Competitive Landscape)
- regulatory_feasibility (Section 12: Regulatory Feasibility)
- evidence_strength (Section 13: Evidence Strength)
- contradictions_summary (Section 14: Contradictions & Uncertainties)
- safety_risks (Section 15: Safety & Adverse Risks)
- repurposing_assessment (Section 16: Repurposing Opportunity Assessment)
- strategic_decision_go_no_go (Section 17: Strategic Decision — GO / CAUTION / NO-GO)

FORMAT REQUIREMENTS:
- Use clear, professional, evidence-backed narrative in each section.
- Refer to evidence records using their exact identifiers in brackets, e.g. [PMID:12345678] or [NCT01965756] or [DB00331].
- Do not add extra keys outside of the 17 listed above.
"""


def build_synthesis_user_prompt(
    mol_name: str,
    target_indication: str,
    items: List[Any],
    contradiction_result: Optional[Any] = None,
) -> str:
    """Format prompt payload containing evidence context and contradiction details for Gemini.

    Args:
        mol_name: Name of the drug/molecule under evaluation.
        target_indication: Target disease/indication for repurposing.
        items: List of RankedEvidenceItem objects.
        contradiction_result: Optional ContradictionAnalysisResult object.

    Returns:
        Formatted prompt string.
    """
    evidence_lines = []
    allowed_ids = []
    for idx, item in enumerate(items, 1):
        ev = item.evidence
        allowed_ids.append(ev.identifier)
        abstract = (ev.abstract_content or "").strip()
        if len(abstract) > 400:
            abstract = abstract[:400] + "..."
        line = (
            f"Record #{idx}:\n"
            f"  Identifier: {ev.identifier}\n"
            f"  Source: {ev.source.value if hasattr(ev.source, 'value') else str(ev.source)}\n"
            f"  Title: {ev.title}\n"
            f"  Study Type: {ev.study_type or 'Unspecified'}\n"
            f"  Publication Date: {ev.publication_date or 'N/A'}\n"
            f"  EQS Score: {item.eqs:.2f}\n"
            f"  Abstract/Content: {abstract}\n"
            f"  Source URL: {getattr(ev, 'url', getattr(ev, 'source_url', 'N/A'))}\n"
        )
        evidence_lines.append(line)

    evidence_text = "\n".join(evidence_lines) if evidence_lines else "No evidence records retrieved."

    # Contradiction summary context
    contra_lines = []
    if contradiction_result and contradiction_result.contradictions:
        for c in contradiction_result.contradictions:
            rel = c.nli_relationship.value if hasattr(c.nli_relationship, "value") else str(c.nli_relationship)
            contra_lines.append(
                f"- [{rel}] Claim 1: '{c.claim_1}' VS Claim 2: '{c.claim_2}' (ContraScore: {c.contra_score:.2f})"
            )
    contra_text = "\n".join(contra_lines) if contra_lines else "No contradictory claim pairs detected."

    prompt = (
        f"EVALUATION TARGET:\n"
        f"Molecule: {mol_name}\n"
        f"Target Indication: {target_indication}\n\n"
        f"ALLOWED EVIDENCE IDENTIFIERS (STRICT BOUNDARY - DO NOT USE ANY OTHERS):\n"
        f"{', '.join(allowed_ids) if allowed_ids else 'None'}\n\n"
        f"RETRIEVED EVIDENCE DATASET ({len(items)} records):\n"
        f"{evidence_text}\n\n"
        f"CONTRADICTION ANALYSIS:\n"
        f"High Risk Flag: {getattr(contradiction_result, 'high_risk_flag', False)}\n"
        f"Contradictions:\n{contra_text}\n\n"
        f"TASK:\n"
        f"Synthesize this evidence into the 17-section JSON format as requested in system instructions."
    )

    return prompt
