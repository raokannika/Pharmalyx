"""
Regression test suite for contradiction explanation and report completeness pipeline.
Validates:
1. Genuine conflicting findings (CDA -> SA -> RGA) with endpoint, disagreeing findings,
   citations, difference summary, conflict nature, and explanations.
2. Differing study cohorts/questions (e.g. pediatric vs adult, differing designs) identified
   without false conflict assertions.
3. Directional consistency (0 contradictions detected after analysis).
4. Insufficient evidence handling (< 2 docs, < 2 claims with abstract).
5. Missing study metadata handling without inventing opposing findings or fake study characteristics.
6. All 17 repurposing report sections verified for completeness and absence of generic repeated boilerplate.
"""

import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock

from models.schemas import (
    StructuredQuery, MoleculeGrounding, RankedDocument,
    ContradictionReport, ContradictionPair, DocumentSource, IntentType,
    EvidenceStrength, EvidenceSummary, ContradictionAlert,
)
from agents.contradiction.agent import ContradictionDetectionAgent
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent


def test_genuine_conflicting_findings_pipeline():
    """CDA detects genuine conflicting findings on the same endpoint, generating rich truthful explanations across SA and RGA."""
    async def _run():
        gemini_mock = MagicMock()
        # Mock NLI to return high contradiction probability for opposing claims
        gemini_mock.nli_inference = AsyncMock(return_value={"contradiction": 0.92, "neutral": 0.05, "entailment": 0.03})
        gemini_mock.generate_text = AsyncMock(side_effect=Exception("API offline - fallback to deterministic"))

        cda = ContradictionDetectionAgent(gemini=gemini_mock)

        doc1 = RankedDocument(
            doc_id="doc_smith_2022",
            pmid="31001",
            title="Efficacy of montelukast in adult asthma patients: a randomized controlled trial",
            authors=["Smith J", "Miller K"],
            publication_year=2022,
            study_type="rct",
            eqs_score=0.88,
            abstract="BACKGROUND: Adult asthma management. RESULTS: Montelukast 10 mg/day significantly improved FEV1 and daytime asthma symptom scores in adult patients. CONCLUSIONS: Montelukast is significantly effective for pulmonary function improvement.",
        )

        doc2 = RankedDocument(
            doc_id="doc_johnson_2023",
            pmid="31002",
            title="Evaluation of montelukast in persistent asthma: a double-blind trial",
            authors=["Johnson L", "Davis R"],
            publication_year=2023,
            study_type="rct",
            eqs_score=0.85,
            abstract="BACKGROUND: Persistent asthma evaluation. RESULTS: Montelukast 10 mg/day failed to show significant improvement in FEV1 and daytime asthma symptom scores compared with placebo in adult patients. CONCLUSIONS: Montelukast was ineffective for pulmonary function improvement.",
        )

        # 1. CDA Processing
        report = await cda.process([doc1, doc2])

        assert report.analysis_performed is True
        assert report.insufficient_evidence is False
        assert report.contradiction_alert is True
        assert report.contradiction_count >= 1

        pair = report.contradiction_pairs[0]
        assert pair.shared_entity == "montelukast"
        # Specific endpoint extracted
        assert "FEV1" in pair.endpoint or "pulmonary function" in pair.endpoint
        # Disagreeing findings with source citations
        assert "Smith et al. (2022)" in pair.claim_1_source
        assert "effective" in pair.claim_1_text.lower() or "improved" in pair.claim_1_text.lower()
        assert "failed" in pair.claim_2_text.lower() or "ineffective" in pair.claim_2_text.lower()
        # Differences analysis (both are adult RCTs at 10 mg/day)
        assert "comparable" in pair.difference_summary.lower() or "no differing" in pair.difference_summary.lower()
        # Conflict nature correctly determined as genuine empirical conflict
        assert "genuine empirical conflict" in pair.conflict_nature.lower()
        # Explanation generated deterministically and contains all key elements
        assert pair.explanation != ""
        assert pair.endpoint in pair.explanation
        assert pair.claim_1_source in pair.explanation
        assert pair.claim_2_source in pair.explanation

        # 2. Summarisation Agent Integration
        sa = SummarisationAgent(gemini=gemini_mock)
        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Montelukast",
                molecule_identified=True,
                target_indication="Asthma",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            )
        )
        summary = sa._fallback_summary(sq, 0.0, [doc1, doc2], contradiction_report=report)

        # Summary contradiction section must include rich details
        assert "Potential contradictions detected" in summary.contradictions_uncertainties
        assert pair.endpoint in summary.contradictions_uncertainties
        assert pair.claim_1_source in summary.contradictions_uncertainties
        assert pair.claim_2_source in summary.contradictions_uncertainties
        assert "Conflict Assessment" in summary.contradictions_uncertainties

        # 3. Response Generation Agent Integration
        rga = ResponseGenerationAgent(gemini=gemini_mock)
        alerts = rga._build_contradiction_alerts(report)
        assert len(alerts) >= 1
        alert = alerts[0]
        assert alert.endpoint == pair.endpoint
        assert alert.difference_summary == pair.difference_summary
        assert alert.conflict_nature == pair.conflict_nature
        assert alert.explanation == pair.explanation

        # Fallback Markdown contains rich contradiction breakdown
        md = rga._build_markdown_fallback(sq.grounding, summary, sq, [doc1, doc2], report)
        assert "## 6. Contradictions & Evidence Consistency" in md
        assert pair.endpoint in md
        assert pair.claim_1_source in md
        assert pair.claim_2_source in md
        assert "Contextual Differences" in md
        assert "Conflict Assessment" in md

    asyncio.run(_run())


def test_differing_cohorts_and_study_questions():
    """CDA identifies study population divergence (pediatric vs elderly) without asserting a false identical-cohort contradiction."""
    async def _run():
        gemini_mock = MagicMock()
        gemini_mock.nli_inference = AsyncMock(return_value={"contradiction": 0.85, "neutral": 0.10, "entailment": 0.05})
        gemini_mock.generate_text = AsyncMock(side_effect=Exception("Fallback"))

        cda = ContradictionDetectionAgent(gemini=gemini_mock)

        doc1 = RankedDocument(
            doc_id="doc_pediatric",
            pmid="41001",
            title="Montelukast in children with asthma: pediatric trial",
            authors=["Adams P"],
            publication_year=2021,
            study_type="rct",
            eqs_score=0.90,
            abstract="RESULTS: Montelukast 5 mg/day significantly reduced asthma exacerbations in pediatric patients (children aged 6-14 years).",
        )

        doc2 = RankedDocument(
            doc_id="doc_elderly",
            pmid="41002",
            title="Montelukast in elderly geriatric patients with asthma",
            authors=["Baker E"],
            publication_year=2023,
            study_type="cohort",
            eqs_score=0.75,
            abstract="RESULTS: Montelukast 10 mg/day showed no significant reduction in asthma exacerbations in elderly geriatric patients.",
        )

        report = await cda.process([doc1, doc2])
        assert report.contradiction_alert is True
        pair = report.contradiction_pairs[0]

        # Population differences identified
        assert "pediatric" in pair.difference_summary.lower()
        assert "elderly" in pair.difference_summary.lower() or "geriatric" in pair.difference_summary.lower()
        # Conflict nature recognizes cohort divergence rather than direct empirical contradiction
        assert "differing study populations" in pair.conflict_nature.lower() or "divergence" in pair.conflict_nature.lower()

    asyncio.run(_run())


def test_directional_consistency_zero_contradictions():
    """When analysis runs on consistent evidence, CDA and SA report directional consistency truthfully."""
    async def _run():
        gemini_mock = MagicMock()
        # NLI returns entailment (supportive), no contradiction
        gemini_mock.nli_inference = AsyncMock(return_value={"contradiction": 0.02, "neutral": 0.10, "entailment": 0.88})

        cda = ContradictionDetectionAgent(gemini=gemini_mock)

        doc1 = RankedDocument(
            doc_id="doc_t2d_1",
            pmid="51001",
            title="Metformin in type 2 diabetes",
            authors=["Clark T"],
            publication_year=2022,
            study_type="rct",
            eqs_score=0.89,
            abstract="RESULTS: Metformin significantly improved glycemic control and reduced HbA1c in type 2 diabetes patients.",
        )

        doc2 = RankedDocument(
            doc_id="doc_t2d_2",
            pmid="51002",
            title="Metformin for glycemic control in adult patients",
            authors=["Evans M"],
            publication_year=2023,
            study_type="rct",
            eqs_score=0.87,
            abstract="RESULTS: Metformin significantly reduced fasting blood glucose and improved insulin sensitivity in diabetes patients.",
        )

        report = await cda.process([doc1, doc2])

        assert report.analysis_performed is True
        assert report.insufficient_evidence is False
        assert report.contradiction_alert is False
        assert report.contradiction_count == 0
        assert "directional consistency" in report.status_message.lower()

        sa = SummarisationAgent(gemini=gemini_mock)
        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Metformin",
                molecule_identified=True,
                target_indication="Type 2 Diabetes",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            )
        )
        summary = sa._fallback_summary(sq, 0.0, [doc1, doc2], contradiction_report=report)

        assert "No contradictions detected" in summary.contradictions_uncertainties
        assert "directional consistency" in summary.contradictions_uncertainties

    asyncio.run(_run())


def test_insufficient_evidence_handling():
    """CDA and SA explicitly state insufficient evidence when fewer than 2 docs or abstracts are available."""
    async def _run():
        gemini_mock = MagicMock()
        cda = ContradictionDetectionAgent(gemini=gemini_mock)

        doc_single = RankedDocument(
            doc_id="doc_single",
            pmid="61001",
            title="Single study on novel compound",
            authors=["Solo S"],
            publication_year=2024,
            abstract="RESULTS: Novel compound significantly improved biomarker levels.",
        )

        # 1 doc only
        report_single = await cda.process([doc_single])
        assert report_single.analysis_performed is False
        assert report_single.insufficient_evidence is True
        assert "insufficient to establish a contradiction" in report_single.status_message.lower()

        sa = SummarisationAgent(gemini=gemini_mock)
        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Compound X",
                molecule_identified=True,
                target_indication="Condition Y",
            )
        )
        summary_single = sa._fallback_summary(sq, 0.0, [doc_single], contradiction_report=report_single)
        assert "Available evidence is insufficient to establish a contradiction" in summary_single.contradictions_uncertainties
        assert "fewer than two documents" in summary_single.contradictions_uncertainties

    asyncio.run(_run())


def test_missing_study_metadata_does_not_hallucinate():
    """When study metadata (dosage, duration, demographic) is omitted in text, CDA does not invent fake values."""
    async def _run():
        gemini_mock = MagicMock()
        gemini_mock.nli_inference = AsyncMock(return_value={"contradiction": 0.90, "neutral": 0.05, "entailment": 0.05})
        gemini_mock.generate_text = AsyncMock(side_effect=Exception("Fallback"))

        cda = ContradictionDetectionAgent(gemini=gemini_mock)

        # Documents without dosage or follow-up duration
        doc1 = RankedDocument(
            doc_id="doc_nodose_1",
            pmid="71001",
            title="Study on atorvastatin efficacy",
            authors=["Grant G"],
            publication_year=2021,
            abstract="RESULTS: Atorvastatin significantly reduced LDL cholesterol in patients.",
        )
        doc2 = RankedDocument(
            doc_id="doc_nodose_2",
            pmid="71002",
            title="Study on atorvastatin non-response",
            authors=["Harris H"],
            publication_year=2022,
            abstract="RESULTS: Atorvastatin showed no significant reduction in LDL cholesterol in patients.",
        )

        report = await cda.process([doc1, doc2])
        assert report.contradiction_alert is True
        pair = report.contradiction_pairs[0]

        # Must NOT invent fake dosages or fake follow-up durations
        assert "10 mg" not in pair.difference_summary
        assert "20 mg" not in pair.difference_summary
        assert "80 mg" not in pair.difference_summary
        assert "12 weeks" not in pair.difference_summary
        assert "comparable cohorts" in pair.difference_summary.lower() or "no differing" in pair.difference_summary.lower()

    asyncio.run(_run())


def test_all_17_repurposing_sections_completeness_and_quality():
    """All 17 drug repurposing sections are populated with substantive, query-grounded synthesis without generic boilerplate."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="Alzheimer's Disease",
            user_intent=IntentType.DRUG_REPURPOSING,
        )
    )

    doc1 = RankedDocument(
        doc_id="d_ad_1",
        pmid="81001",
        title="Neuroprotective mechanisms of metformin in Alzheimer's disease models",
        authors=["Kumar R et al."],
        publication_year=2023,
        study_type="rct",
        eqs_score=0.86,
        abstract="RESULTS: Metformin treatment significantly attenuated tau phosphorylation and improved cognitive scores in patients. Safety analysis noted mild gastrointestinal symptoms.",
    )
    doc2 = RankedDocument(
        doc_id="d_ad_2",
        pmid="81002",
        title="Observational evaluation of metformin and Alzheimer risk",
        authors=["Lee S et al."],
        publication_year=2024,
        study_type="cohort",
        eqs_score=0.78,
        abstract="RESULTS: Long-term metformin exposure was associated with reduced incidence of cognitive decline in diabetic cohorts.",
    )

    report = ContradictionReport(
        analysis_performed=True,
        insufficient_evidence=False,
        contradiction_alert=False,
        contradiction_count=0,
    )

    summary = sa._fallback_summary(sq, 0.0, [doc1, doc2], contradiction_report=report)

    # Verify all 17 sections are present, non-empty, and query-anchored
    sections = {
        "executive_summary": summary.executive_summary,
        "molecule_overview": summary.molecule_overview,
        "current_approved_uses": summary.current_approved_uses,
        "target_indication_analysis": summary.target_indication_analysis,
        "unmet_medical_need": summary.unmet_medical_need,
        "clinical_evidence_synthesis": summary.clinical_evidence_synthesis,
        "ongoing_completed_trials": summary.ongoing_completed_trials,
        "patent_ip_landscape": summary.patent_ip_landscape,
        "fto_considerations": summary.fto_considerations,
        "market_opportunity": summary.market_opportunity,
        "competitive_landscape": summary.competitive_landscape,
        "regulatory_feasibility": summary.regulatory_feasibility,
        "evidence_strength_rationale": summary.evidence_strength_rationale,
        "contradictions_uncertainties": summary.contradictions_uncertainties,
        "risks_limitations": summary.risks_limitations,
        "repurposing_opportunity_assessment": summary.repurposing_opportunity_assessment,
        "final_decision_recommendation": summary.final_decision_recommendation,
    }

    for name, content in sections.items():
        assert content, f"Section '{name}' is empty"
        assert len(content.strip()) > 20, f"Section '{name}' has insufficient content: {content}"
        # Ensure absence of robotic repeated placeholders
        assert "Direct patent claims were not retrieved. Direct patent claim search was not performed." not in content

    # Check anchors
    assert summary.primary_molecule == "Metformin"
    assert summary.target_indication == "Alzheimer's Disease"
    assert "Metformin" in summary.molecule_overview
    assert "Alzheimer's Disease" in summary.target_indication_analysis
    assert "505(b)(2)" in summary.regulatory_feasibility or "regulatory" in summary.regulatory_feasibility.lower()
    assert summary.study_populations != ""
    assert summary.methodological_limitations != ""
