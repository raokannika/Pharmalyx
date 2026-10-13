"""
Test suite validating evidence-grounded fallback synthesis under Gemini 429 quota exhaustion or failure.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock

from models.schemas import (
    StructuredQuery, MoleculeGrounding, RankedDocument, UnifiedDocument, ContradictionReport,
    ContradictionPair, DocumentSource, IntentType, EvidenceStrength,
    EvidenceSummary, QueryRequest, UserPreferences,
)
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent
from orchestrator.pipeline import AgentPipeline


def test_gemini_fallback_with_abstract_extracts_supported_findings():
    """Document with abstract contributes only supported findings, avoiding unsupported conclusions."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        )
    )

    doc_with_abs = RankedDocument(
        doc_id="pmid_12345",
        pmid="12345",
        title="Montelukast in children with persistent asthma: a randomized clinical trial",
        source=DocumentSource.PUBMED,
        publication_year=2021,
        authors=["Smith J", "Doe A"],
        study_type="rct",
        eqs_score=0.88,
        abstract="BACKGROUND: Pediatric asthma management. METHODS: 200 pediatric patients treated. RESULTS: FEV1 significantly improved by 12% in the montelukast group compared to placebo. CONCLUSIONS: Montelukast significantly improved lung function and daytime symptom scores in pediatric asthma patients.",
    )

    summary = sa._fallback_summary(sq, 0.0, [doc_with_abs])

    assert summary.primary_molecule == "Montelukast"
    assert len(summary.key_findings) == 1
    kf = summary.key_findings[0]
    # Check that extracted finding contains the actual conclusion text
    assert "improved lung function" in kf.finding or "FEV1 significantly improved" in kf.finding
    assert kf.citation == "[1] Smith et al. (2021), 12345"
    assert kf.evidence_level == "High"
    assert "Montelukast is approved by regulatory agencies" in summary.current_approved_uses
    assert summary.evidence_strength in (EvidenceStrength.MODERATE, EvidenceStrength.STRONG, EvidenceStrength.WEAK)


def test_gemini_fallback_without_abstract_labels_registration_no_hallucinated_efficacy():
    """Title without abstract produces no invented efficacy/safety results and explicitly labels registration."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="Non-Alcoholic Fatty Liver Disease",
            user_intent=IntentType.DRUG_REPURPOSING,
        )
    )

    doc_reg_only = RankedDocument(
        doc_id="nct_99999",
        nct_id="NCT09999999",
        title="Phase 2 Study of Metformin in Patients With NAFLD",
        source=DocumentSource.CLINICALTRIALS,
        publication_year=2022,
        authors=["Trial Sponsor"],
        study_type="clinical_trial",
        eqs_score=0.70,
        abstract="",  # No abstract
    )

    summary = sa._fallback_summary(sq, 0.0, [doc_reg_only])

    assert len(summary.key_findings) == 1
    kf = summary.key_findings[0]
    assert "Clinical trial registration for" in kf.finding
    assert "Published results are unavailable in this registry record" in kf.finding
    # Must NOT fabricate statistical significance or sample sizes
    assert "statistically significant" not in kf.finding.lower()
    assert "p<" not in kf.finding.lower()


def test_gemini_fallback_empty_retrieval_insufficient_evidence():
    """Empty retrieval produces an honest, insufficient-evidence report across all sections."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="CompoundX",
            molecule_identified=True,
            target_indication="RareCondition",
            user_intent=IntentType.DRUG_REPURPOSING,
        )
    )

    summary = sa._fallback_summary(sq, 0.0, [])

    assert summary.evidence_strength == EvidenceStrength.INSUFFICIENT
    assert "No published evidence records or clinical trial registrations were retrieved" in summary.executive_summary
    assert len(summary.key_findings) == 0
    assert "Direct patent registry retrieval was not performed" in summary.patent_ip_landscape
    assert "Analysis not performed: fewer than two documents retrieved." in summary.contradictions_uncertainties
    assert "INSUFFICIENT EVIDENCE" in summary.final_decision_recommendation


def test_gemini_fallback_contradiction_reporting_distinctions():
    """Contradiction reporting distinguishes unavailable analysis, insufficient claims, 0 conflicts, and detected conflicts."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
        )
    )

    doc1 = RankedDocument(doc_id="d1", title="Study 1", abstract="Study 1 conclusion on efficacy in pediatric asthma.", eqs_score=0.8)
    doc2 = RankedDocument(doc_id="d2", title="Study 2", abstract="Study 2 conclusion on safety in pediatric asthma.", eqs_score=0.8)

    # 1. None report
    s_none = sa._fallback_summary(sq, 0.0, [doc1, doc2], contradiction_report=None)
    assert s_none.contradictions_uncertainties == "Contradiction analysis unavailable."

    # 2. Fewer than 2 docs
    s_one = sa._fallback_summary(sq, 0.0, [doc1], contradiction_report=ContradictionReport())
    assert "fewer than two documents" in s_one.contradictions_uncertainties

    # 3. Exactly 0 conflicts with analyzed abstracts
    report_zero = ContradictionReport(contradiction_alert=False, contradiction_count=0)
    s_zero = sa._fallback_summary(sq, 0.0, [doc1, doc2], contradiction_report=report_zero)
    assert "No contradictions detected across analyzed claims" in s_zero.contradictions_uncertainties

    # 4. Detected conflicts
    report_conflicts = ContradictionReport(
        contradiction_alert=True,
        contradiction_count=2,
        contradiction_pairs=[
            ContradictionPair(
                shared_entity="efficacy",
                claim_1_text="Montelukast improved asthma symptoms significantly.",
                claim_2_text="Montelukast showed no difference in asthma symptoms compared to placebo.",
                contra_score=0.88,
            )
        ],
    )
    s_conflicts = sa._fallback_summary(sq, 0.0, [doc1, doc2], contradiction_report=report_conflicts)
    assert "Potential contradictions detected" in s_conflicts.contradictions_uncertainties
    assert "2 conflict pair(s) flagged" in s_conflicts.contradictions_uncertainties


def test_gemini_fallback_established_indication_distinction():
    """Established indication (montelukast in pediatric asthma) is not framed as de novo repurposing."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)
    rga = ResponseGenerationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        )
    )

    doc = RankedDocument(
        doc_id="d1",
        pmid="10001",
        title="Montelukast efficacy in pediatric asthma patients",
        abstract="Montelukast is effective in pediatric asthma.",
        eqs_score=0.85,
    )

    summary = sa._fallback_summary(sq, 0.0, [doc])
    assert "established therapeutic indication" in summary.executive_summary
    assert "rather than a de novo repurposing candidate" in summary.executive_summary
    assert "ESTABLISHED CLINICAL USE" in summary.final_decision_recommendation

    md = rga._build_markdown_fallback(sq.grounding, summary, sq, [doc])
    assert "# Clinical Evidence & Indication Review: Montelukast for Pediatric Asthma" in md
    assert "Repurposing Assessment" not in md
    assert "## 1. Executive Summary" in md
    assert "## 9. Strategic Recommendation" in md
    assert "## References & Primary Sources" in md


def test_gemini_fallback_patent_and_market_disclaimers():
    """Patent and market sections state lack of direct live search without fabricating dates or revenues."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="NAFLD",
        )
    )
    doc = RankedDocument(doc_id="d1", title="Metformin study", eqs_score=0.7)

    summary = sa._fallback_summary(sq, 0.0, [doc])

    assert "Patent registries were not queried directly" in summary.patent_ip_landscape
    assert "Direct patent claim search was not performed" in summary.fto_considerations
    assert "Direct market database search was not performed" in summary.market_opportunity
    # Must NOT fabricate specific dollar numbers or patent expiry years
    assert "$B" not in summary.market_opportunity
    assert "$M" not in summary.market_opportunity


def test_quota_failure_full_pipeline_produces_evidence_grounded_response():
    """When Gemini raises ResourceExhausted (429), SA and RGA fallback gracefully with rich evidence."""
    import asyncio

    async def _run():
        gemini_mock = MagicMock()
        gemini_mock.generate_json = AsyncMock(side_effect=Exception("429 Resource has been exhausted (quota exceeded)"))
        gemini_mock.get_query_embedding = AsyncMock(return_value=[0.05] * 128)
        gemini_mock.get_embedding = AsyncMock(return_value=[0.05] * 128)
        gemini_mock.batch_get_embeddings = AsyncMock(return_value=[[0.05] * 128, [0.05] * 128])
        gemini_mock.classify_study_type = AsyncMock(return_value="rct")

        rga = ResponseGenerationAgent(gemini=gemini_mock)

        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Montelukast",
                molecule_identified=True,
                target_indication="Pediatric Asthma",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            )
        )

        doc1 = RankedDocument(
            doc_id="doc1",
            pmid="283746",
            title="Clinical Trial of Montelukast in Pediatric Asthma Patients",
            source=DocumentSource.PUBMED,
            publication_year=2020,
            authors=["Pediatric Study Group"],
            study_type="rct",
            eqs_score=0.86,
            abstract="CONCLUSIONS: Montelukast significantly reduced nocturnal asthma exacerbations in children.",
        )
        doc2 = RankedDocument(
            doc_id="doc2",
            nct_id="NCT01234567",
            title="Safety and Efficacy of Montelukast in Children",
            source=DocumentSource.CLINICALTRIALS,
            publication_year=2021,
            authors=["Trial Sponsor"],
            study_type="clinical_trial",
            eqs_score=0.72,
            abstract="",
        )

        sa = SummarisationAgent(gemini=gemini_mock)
        # Trigger fallback
        summary = await sa.process([doc1, doc2], ContradictionReport(), sq)

        assert summary.primary_molecule == "Montelukast"
        assert len(summary.key_findings) == 2
        assert len(summary.recommended_readings) == 2
        assert "Pediatric" in summary.key_findings[0].citation

        # Generate final response via RGA (which will hit the 429 and fallback to _build_markdown_fallback)
        response = await rga.process(
            original_query="What is the evidence for montelukast in pediatric asthma?",
            sq=sq,
            ranked_documents=[doc1, doc2],
            contradiction_report=ContradictionReport(),
            evidence_summary=summary,
            conversation_history=[],
            session_id="test_session",
        )

        assert response.molecule_identified is True
        assert response.primary_molecule == "Montelukast"
        assert len(response.evidence_cards) == 2
        assert "# Clinical Evidence & Indication Review: Montelukast for Pediatric Asthma" in response.response_text
        assert "## 1. Executive Summary" in response.response_text
        assert "## 4. Key Findings" in response.response_text
        assert "## 9. Strategic Recommendation" in response.response_text
        assert "## References & Primary Sources" in response.response_text
        assert "PMID: 283746" in response.response_text
        assert "NCT: NCT01234567" in response.response_text
        assert response.is_valid_for_pdf is True

    asyncio.run(_run())


def test_safety_query_extracts_neuropsychiatric_and_adverse_events():
    """Safety queries separate reported adverse events, neuropsychiatric warnings, and uncertainty disclaimers."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)
    rga = ResponseGenerationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.CONTRADICTION_CHECK,
        ),
        pubmed_query_string="montelukast asthma safety adverse effects",
    )

    doc_safety = RankedDocument(
        doc_id="pmid_safety_1",
        pmid="31234567",
        title="Neuropsychiatric adverse events associated with montelukast in pediatric asthma",
        source=DocumentSource.PUBMED,
        publication_year=2021,
        authors=["Gao L", "Zhang H"],
        study_type="cohort",
        eqs_score=0.82,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="METHODS: A nationwide cohort of children with asthma receiving montelukast was analyzed. RESULTS: Common adverse events included headache and abdominal pain in 4% of patients. In addition, neuropsychiatric events including nightmares, sleep disturbance, and depression were reported. Serious adverse event warnings emphasize monitoring behavioral changes. CONCLUSIONS: Montelukast is effective for asthma control but requires active clinical vigilance for neuropsychiatric symptoms.",
    )

    doc_reg = RankedDocument(
        doc_id="nct_safety_2",
        nct_id="NCT05555555",
        title="Observational Registry of Montelukast Tolerability in Children",
        source=DocumentSource.CLINICALTRIALS,
        publication_year=2022,
        study_type="trial_registration",
        eqs_score=0.65,
        abstract="",
    )

    summary = sa._fallback_summary(sq, 0.0, [doc_safety, doc_reg], ContradictionReport())

    # Executive summary must be specifically safety-focused
    assert "Safety and adverse effect assessment for Montelukast in Pediatric Asthma" in summary.executive_summary
    assert "neuropsychiatric/behavioral events" in summary.executive_summary
    assert "An adverse effect is not absent simply because it was not indexed in this retrieval pass" in summary.executive_summary

    # Safety & Risks section must break down classes
    assert "**Reported Adverse Events:**" in summary.risks_limitations
    assert "**Serious Adverse Events & Regulatory Warnings:**" in summary.risks_limitations
    assert "**Neuropsychiatric Events:**" in summary.risks_limitations
    assert "**Limitations & Unresolved Uncertainty:**" in summary.risks_limitations
    assert "Absence of an adverse event in retrieved records does NOT guarantee safety" in summary.risks_limitations

    # Strategic recommendation
    assert "SAFETY MONITORING ADVISED" in summary.final_decision_recommendation

    # RGA Markdown Report title
    md = rga._build_markdown_fallback(sq.grounding, summary, sq, [doc_safety, doc_reg])
    assert "# Safety & Adverse Effect Assessment: Montelukast in Pediatric Asthma" in md
    assert "## 7. Safety Profile & Limitations" in md
    assert "**Neuropsychiatric Events:**" in md


def test_mixed_indications_and_indirect_relevance_labeling():
    """Off-target or background treatment records are audited and labeled rather than silently treated as primary direct evidence."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="NAFLD",
            user_intent=IntentType.DRUG_REPURPOSING,
        ),
    )

    doc_direct = RankedDocument(
        doc_id="doc_direct",
        title="Metformin in patients with non-alcoholic fatty liver disease: a randomized trial",
        pmid="11111",
        source=DocumentSource.PUBMED,
        study_type="rct",
        eqs_score=0.85,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="CONCLUSIONS: Metformin reduced hepatic steatosis scores in NAFLD patients.",
    )
    doc_concomitant = RankedDocument(
        doc_id="doc_concomitant",
        title="PF-06835919 in patients with NAFLD on background metformin",
        pmid="22222",
        source=DocumentSource.PUBMED,
        study_type="rct",
        eqs_score=0.80,
        relevance_tier=3,
        relevance_label="Background / Concomitant Treatment",
        abstract="CONCLUSIONS: PF-06835919 significantly reduced liver fat in patients already receiving background metformin therapy.",
    )
    doc_offtarget = RankedDocument(
        doc_id="doc_offtarget",
        title="Metformin for diabetes management in chronic kidney disease",
        pmid="33333",
        source=DocumentSource.PUBMED,
        study_type="cohort",
        eqs_score=0.75,
        relevance_tier=4,
        relevance_label="Indirect / Off-Target Evidence",
        abstract="CONCLUSIONS: Metformin was safe in mild-to-moderate CKD with diabetes.",
    )

    summary = sa._fallback_summary(sq, 0.0, [doc_direct, doc_concomitant, doc_offtarget], ContradictionReport())

    # Findings should have explicit relevance prefixes
    findings = [kf.finding for kf in summary.key_findings]
    assert any("[Background/Concomitant]" in f for f in findings)
    assert any("[Indirect/Off-target]" in f for f in findings)

    # Clinical synthesis must explicitly note provenance audit
    assert "Relevance Audit:" in summary.clinical_evidence_synthesis
    assert "record(s) where Metformin serves only as background therapy" in summary.clinical_evidence_synthesis
    assert "record(s) identified with indirect or off-target relevance" in summary.clinical_evidence_synthesis


def test_study_classification_heuristics():
    """Verify that EvidenceRankingAgent correctly classifies study types from metadata, titles, and abstracts."""
    from agents.ranking.agent import EvidenceRankingAgent
    gemini_mock = MagicMock()
    era = EvidenceRankingAgent(gemini=gemini_mock)

    # 1. Trial registration without abstract
    d_reg = UnifiedDocument(
        title="Study of Montelukast in Asthma",
        nct_id="NCT01234567",
        source=DocumentSource.CLINICALTRIALS,
        abstract="",
    )
    assert era._heuristic_classify_study_type(d_reg) == "trial_registration"

    # 2. Meta-analysis
    d_meta = UnifiedDocument(
        title="Efficacy of leukotriene receptor antagonists: a systematic review and meta-analysis",
        source=DocumentSource.PUBMED,
        abstract="We conducted a meta-analysis of randomized trials.",
    )
    assert era._heuristic_classify_study_type(d_meta) == "meta_analysis"

    # 3. RCT
    d_rct = UnifiedDocument(
        title="Double-blind, placebo-controlled trial of montelukast in persistent asthma",
        source=DocumentSource.PUBMED,
        abstract="Patients were randomly assigned to montelukast or placebo.",
    )
    assert era._heuristic_classify_study_type(d_rct) == "rct"

    # 4. In vivo animal study
    d_invivo = UnifiedDocument(
        title="Montelukast attenuates airway inflammation in ovalbumin-sensitized mice",
        source=DocumentSource.PUBMED,
        abstract="Murine models demonstrated reduced eosinophil infiltration.",
    )
    assert era._heuristic_classify_study_type(d_invivo) == "in_vivo"


def test_adverse_event_counting_deduplication():
    """Verify that multiple symptoms in a single study do not inflate distinct study report counts."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.CONTRADICTION_CHECK,
        ),
        pubmed_query_string="montelukast asthma safety adverse effects",
    )

    # 1 study that mentions 3 neuropsychiatric symptoms: nightmares, depression, sleep disturbance
    doc_single_study = RankedDocument(
        doc_id="pmid_multi_neuro",
        pmid="99112233",
        title="Comprehensive safety analysis of montelukast in children",
        source=DocumentSource.PUBMED,
        publication_year=2023,
        authors=["Thompson R", "Lee K"],
        study_type="cohort",
        eqs_score=0.84,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="METHODS: Cohort of pediatric asthma patients. RESULTS: Common adverse events included headache. Neuropsychiatric adverse events were reported, including nightmares, depression, and sleep disturbance. Serious adverse event monitoring was maintained. CONCLUSIONS: Pediatric montelukast use requires vigilance.",
    )

    summary = sa._fallback_summary(sq, 0.0, [doc_single_study], ContradictionReport())

    # Executive summary must state 1 distinct study record, NOT 3 study reports!
    assert "1 distinct study record(s) addressing neuropsychiatric/behavioral events" in summary.executive_summary
    assert "3 study report(s)" not in summary.executive_summary
    # Check that specific symptoms are acknowledged
    assert "specific symptom term(s)" in summary.executive_summary
    assert "1 distinct general adverse event record(s)" in summary.executive_summary
    assert "1 distinct serious adverse event record(s)" in summary.executive_summary


def test_bioequivalence_in_healthy_volunteers_downgraded_to_tier3_indirect():
    """Verify healthy volunteer bioequivalence study is classified as Tier 3 indirect and does not inflate evidence strength to Strong."""
    from agents.retrieval.agent import RetrievalAgent
    ra = RetrievalAgent()
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)
    rga = ResponseGenerationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        ),
    )

    doc_pk = UnifiedDocument(
        doc_id="pmid_pk_1",
        title="Bioequivalence and Pharmacokinetics of Montelukast 10 mg Chewable Tablets in Healthy Adult Volunteers",
        pmid="88223344",
        source=DocumentSource.PUBMED,
        publication_year=2020,
        authors=["Wang Y", "Chen H"],
        abstract="METHODS: A randomized, open-label, two-period crossover study was conducted in 24 healthy male Chinese volunteers under fasting conditions. RESULTS: Maximum plasma concentration Cmax and AUC were bioequivalent between formulations. Tolerability was good with no serious adverse events in healthy subjects.",
    )

    # Retrieval agent assigns relevance tier in-place via _compute_relevance
    ra._compute_relevance(doc_pk, sq)
    assert doc_pk.relevance_tier == 3
    assert "Indirect Bioequivalence" in doc_pk.relevance_label or "PK Evidence" in doc_pk.relevance_label

    # When synthesized as RankedDocument alongside a trial registration
    ranked_pk = RankedDocument(
        **doc_pk.model_dump(),
        eqs_score=0.72,
        final_rank_score=0.72 * (0.35 + 0.65 * doc_pk.query_relevance_score),
        study_type="rct",
    )
    ranked_reg = RankedDocument(
        doc_id="nct_reg_asthma",
        nct_id="NCT01234567",
        title="Montelukast Registry in Asthma",
        source=DocumentSource.CLINICALTRIALS,
        study_type="trial_registration",
        eqs_score=0.60,
        final_rank_score=0.55,
        abstract="",
    )

    summary = sa._fallback_summary(sq, 0.0, [ranked_pk, ranked_reg], ContradictionReport())

    # Evidence strength must NOT be STRONG or MODERATE without direct patient studies
    assert summary.evidence_strength in (EvidenceStrength.WEAK, EvidenceStrength.INSUFFICIENT)
    assert "WEAK / PRELIMINARY evidence base" in summary.evidence_strength_rationale
    assert "lacking direct randomized outcome trials in the target clinical indication" in summary.evidence_strength_rationale

    # RGA Markdown includes indirect bioequivalence callout
    md = rga._build_markdown_fallback(sq.grounding, summary, sq, [ranked_pk, ranked_reg])
    assert "### Indirect Pharmacokinetic / Bioequivalence Evidence" in md
    assert "does not replace patient outcome studies" in md


def test_evidence_accounting_and_citation_integrity():
    """Verify evidence accounting counts and strict citation integrity."""
    gemini_mock = MagicMock()
    rga = ResponseGenerationAgent(gemini=gemini_mock)
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        ),
    )

    doc1 = RankedDocument(
        doc_id="pmid_real_1",
        pmid="28461234",
        title="Montelukast versus placebo in pediatric persistent asthma: randomized trial",
        source=DocumentSource.PUBMED,
        publication_year=2019,
        authors=["Bisgaard H", "Szefler S"],
        study_type="rct",
        eqs_score=0.88,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="CONCLUSIONS: Montelukast significantly reduced asthma exacerbation rates compared with placebo.",
    )
    doc2 = RankedDocument(
        doc_id="nct_real_2",
        nct_id="NCT00112233",
        title="Safety and Tolerability of Montelukast in Children",
        source=DocumentSource.CLINICALTRIALS,
        study_type="trial_registration",
        eqs_score=0.62,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="",
    )

    summary = sa._fallback_summary(sq, 0.0, [doc1, doc2], ContradictionReport())
    md = rga._build_markdown_fallback(sq.grounding, summary, sq, [doc1, doc2])

    # Check evidence accounting in Markdown
    
    assert (
        "*Evidence Accounting: 2 record(s) supplied to response generation | "
        "2 record(s) considered for primary synthesis | 2 distinct source record(s) "
        "represented in the response-stage evidence set.*"
    ) in md


    # Check citation integrity: Real identifiers present
    assert "PMID: 28461234" in md
    assert "NCT: NCT00112233" in md
    assert "Bisgaard et al. (2019)" in md
    assert "Published results are unavailable in this registry record" in summary.key_findings[1].finding


def test_statistical_fragment_repair_and_rejection():
    """Verify that decimal-split statistics like 'p = 0.05' or '19, I² = 85%, p = 0.' are repaired or marked incomplete."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        ),
    )

    # Document where an abstract has decimal p-values and statistics
    doc = RankedDocument(
        doc_id="pmid_stat_1",
        pmid="33445566",
        title="Meta-analysis of Montelukast in Asthma",
        source=DocumentSource.PUBMED,
        publication_year=2021,
        study_type="meta_analysis",
        eqs_score=0.91,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract=(
            "METHODS: We conducted a meta-analysis of montelukast trials. "
            "RESULTS: Across 19 trials, I² = 85%, p = 0.02, showing significant heterogeneity. "
            "Montelukast reduced exacerbations with odds ratio 0.78, p = 0.001. "
            "CONCLUSIONS: Montelukast is effective in pediatric asthma."
        ),
    )

    summary = sa._fallback_summary(sq, 0.0, [doc])
    
    # 1. Decimal sentence splitting should not break at p = 0.02 or 0.78
    for f in summary.key_findings:
        # Findings should NOT start with orphaned decimal statistical fragments
        assert not f.finding.startswith("02")
        assert not f.finding.startswith("001")
        assert not f.finding.startswith("78")
    
    # Check that sentences with decimals were preserved cleanly
    sents = sa._split_into_sentences(doc.abstract)
    assert any("p = 0.02" in s for s in sents)
    assert any("p = 0.001" in s for s in sents)


def test_allergic_rhinitis_combination_indirect_labeling():
    """Verify that allergic rhinitis / combination studies are categorized as indirect when target is asthma."""
    from backend.agents.retrieval.agent import RetrievalAgent

    ra = RetrievalAgent()

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        ),
    )

    # Study where title/mesh indicates allergic rhinitis & combination rather than primary asthma monotherapy
    doc_rhinitis = RankedDocument(
        doc_id="pmid_rhinitis_1",
        pmid="34567890",
        title="Montelukast plus Levocetirizine for Allergic Rhinitis",
        abstract="Combination therapy of montelukast and levocetirizine improved nasal scores in patients with allergic rhinitis and comorbid asthma.",
        eqs_score=0.80,
    )

    ra._compute_relevance(doc_rhinitis, sq)

    assert doc_rhinitis.relevance_tier == 3
    assert "Indirect Allergic Rhinitis / Combination" in doc_rhinitis.relevance_label
    assert doc_rhinitis.query_relevance_score == 0.65


def test_executive_summary_structure_and_rationale():
    """Executive summary must include main conclusions, supporting evidence types, disagreements/consistency, and limitations."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)
    rga = ResponseGenerationAgent(gemini=gemini_mock)

    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
        ),
    )

    doc_direct = RankedDocument(
        doc_id="d1",
        pmid="11111111",
        title="Montelukast in pediatric asthma control",
        source=DocumentSource.PUBMED,
        publication_year=2020,
        study_type="rct",
        eqs_score=0.88,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="RESULTS: Montelukast significantly reduced nocturnal awakenings and daytime symptoms. CONCLUSIONS: Montelukast provides consistent daytime and nocturnal symptom control in pediatric persistent asthma.",
    )

    doc_reg = RankedDocument(
        doc_id="d2",
        nct_id="NCT09999999",
        title="Montelukast Long-term Trial",
        source=DocumentSource.CLINICALTRIALS,
        study_type="trial_registration",
        eqs_score=0.60,
        relevance_tier=1,
        relevance_label="Direct Primary Evidence",
        abstract="",
    )

    summary = sa._fallback_summary(sq, 0.0, [doc_direct, doc_reg], ContradictionReport())

    # Executive summary checks
    assert "Main Conclusions:" in summary.executive_summary
    assert "Supporting Evidence:" in summary.executive_summary
    assert "Disagreements/Consistency:" in summary.executive_summary
    assert "Limitations & Unresolved Questions:" in summary.executive_summary

    # Multi-factor evidence rating rationale
    assert summary.evidence_strength_rationale != ""
    assert "MODERATE" in summary.evidence_strength_rationale or "STRONG" in summary.evidence_strength_rationale
    assert "trial" in summary.evidence_strength_rationale.lower()

    # RGA Markdown generation
    md = rga._build_markdown_fallback(sq.grounding, summary, sq, [doc_direct, doc_reg])
    assert "### Direct Primary Evidence Findings" in md
    assert "## 9. Strategic Recommendation" in md
    assert "Evaluation Factors & Rationale:" in md



