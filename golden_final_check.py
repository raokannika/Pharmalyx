import sys
import json
sys.path.insert(0, 'backend')

from app.api.consolidated import process_consolidated_query, ConsolidatedQueryRequest

req = ConsolidatedQueryRequest(raw_query="Can Metformin be repurposed for Alzheimer's disease?")
res = process_consolidated_query(req)

print("=== FINAL GOLDEN QUERY OUTPUT SUMMARY ===")
print("Primary Molecule:", res.get("primary_molecule"))
print("Target Indication:", res.get("target_indication"))
print("Total Sources Retrieved:", res.get("total_sources_retrieved"))
print("Strategic Decision:", res.get("strategic_decision"))
print("Evidence Strength Rationale:", res.get("evidence_strength_rationale"))
print("Contradiction Alerts Count:", len(res.get("contradiction_alerts", [])))

print("\n=== COMPLETE STRUCTURED SYNTHESIS (17 SECTIONS) ===")
syn = res.get("structured_synthesis", {})

ordering_map = [
    ("1. Executive Summary", "executive_summary"),
    ("2. Molecule Overview", "molecule_overview"),
    ("3. Current Approved Uses", "approved_uses"),
    ("4. Target Indication Analysis", "target_indication_analysis"),
    ("5. Unmet Medical Need", "unmet_medical_need"),
    ("6. Repurposing Opportunity Assessment", "repurposing_assessment"),
    ("7. Final Decision & Recommendation", "strategic_decision_go_no_go"),
    ("8. Clinical Evidence Synthesis", "clinical_evidence"),
    ("9. Ongoing & Completed Trials", "active_trials"),
    ("10. Evidence Strength & Rationale", "evidence_strength"),
    ("11. Risks & Limitations", "safety_risks"),
    ("12. Contradictions & Uncertainties", "contradictions_summary"),
    ("13. Patent & IP Landscape", "patent_landscape"),
    ("14. Freedom-To-Operate (FTO) Considerations", "freedom_to_operate"),
    ("15. Market Opportunity", "market_opportunity"),
    ("16. Competitive Landscape", "competitive_landscape"),
    ("17. Regulatory Feasibility", "regulatory_feasibility"),
]

for title, key in ordering_map:
    print(f"\n[{title}] (key: {key})")
    print(syn.get(key, ""))
