from typing import Optional
from pydantic import BaseModel, Field


class ResearchSynthesis(BaseModel):
    executive_summary: str = Field(default="", description="1. Executive Summary")
    molecule_overview: str = Field(default="", description="2. Molecule Overview")
    approved_uses: str = Field(default="", description="3. Approved Uses")
    target_indication_analysis: str = Field(default="", description="4. Target Indication Analysis")
    unmet_medical_need: str = Field(default="", description="5. Unmet Medical Need")
    clinical_evidence: str = Field(default="", description="6. Clinical Evidence")
    active_trials: str = Field(default="", description="7. Active Trials")
    patent_landscape: str = Field(default="", description="8. Patent Landscape")
    freedom_to_operate: str = Field(default="", description="9. Freedom-to-Operate")
    market_opportunity: str = Field(default="", description="10. Market Opportunity")
    competitive_landscape: str = Field(default="", description="11. Competitive Landscape")
    regulatory_feasibility: str = Field(default="", description="12. Regulatory Feasibility")
    evidence_strength: str = Field(default="", description="13. Evidence Strength")
    contradictions_summary: str = Field(default="", description="14. Contradictions")
    safety_risks: str = Field(default="", description="15. Safety Risks")
    repurposing_assessment: str = Field(default="", description="16. Repurposing Assessment")
    strategic_decision_go_no_go: str = Field(default="", description="17. Strategic Decision — GO/NO-GO")
    generation_mode: str = Field(default="deterministic_fallback", description="Generation mode: 'gemini' or 'deterministic_fallback'")
    llm_model: Optional[str] = Field(default=None, description="Model name used if generation_mode is 'gemini'")
