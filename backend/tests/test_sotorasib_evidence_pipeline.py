"""
Regression tests for Pharmalyx Sotorasib evidence-pipeline fixes:
- PubMed XML title & abstract extraction preserving nested XML elements (e.g., <i>KRAS</i>)
- Indication hyphenation, punctuation, and acronym (NSCLC) normalization
- Off-target primary disease filtering (e.g. colorectal cancer paper mentioning NSCLC in passing)
- Evidence ranking: distinguishing trial registrations from published RCTs
- Evidence ranking: EQS weight renormalization when bibliometric metrics are unavailable
- Synthesis: safety signal extraction across the full retrieved document set beyond docs[:8]
- Synthesis: removal of disease-specific / pediatric surveillance boilerplate
- Synthesis: established indication recognition for Sotorasib in KRAS G12C NSCLC
- Response: evidence accounting distinguishing retrieved, unique sources, unique studies, primary synthesis, and safety records
"""

import asyncio
import pytest
from unittest.mock import MagicMock, AsyncMock

from models.schemas import (
    StructuredQuery, UnifiedDocument, RankedDocument, MoleculeGrounding,
    DocumentSource, EvidenceStrength, ContradictionReport, IntentType,
)
from agents.retrieval.connectors.pubmed import PubMedConnector
from agents.retrieval.agent import RetrievalAgent, term_matches, normalize_text_for_matching
from agents.ranking.agent import EvidenceRankingAgent, STUDY_TYPE_WEIGHTS
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent


# =============================================================================
# PHASE 1 TESTS: PUBMED PARSING AND RELEVANCE
# =============================================================================

def test_pubmed_xml_itertext_preserves_nested_tags():
    """Verify that PubMed articles with tags like <i>KRAS</i> in ArticleTitle and AbstractText are preserved."""
    xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
    <PubmedArticleSet>
      <PubmedArticle>
        <MedlineCitation>
          <PMID>34096690</PMID>
          <Article>
            <ArticleTitle>Sotorasib for Lung Cancers with <i>KRAS</i> p.G12C Mutation</ArticleTitle>
            <Abstract>
              <AbstractText Label="BACKGROUND">Sotorasib is a small molecule that specifically and irreversibly inhibits <i>KRAS</i>(G12C).</AbstractText>
              <AbstractText Label="RESULTS">A total of 126 patients were enrolled. Confirmed response occurred in <b>46 patients</b> (37.1%; 95% CI, 28.6 to 46.2).</AbstractText>
              <AbstractText Label="CONCLUSIONS">Sotorasib showed clinical benefit with a tolerable safety profile in pretreated NSCLC.</AbstractText>
            </Abstract>
            <Journal>
              <Title>The <i>New England</i> Journal of Medicine</Title>
            </Journal>
          </Article>
        </MedlineCitation>
      </PubmedArticle>
    </PubmedArticleSet>"""

    connector = PubMedConnector()
    articles = connector._parse_xml(xml_sample)
    assert len(articles) == 1
    art = articles[0]
    # Check that ArticleTitle preserved "KRAS" and didn't cut off at "with "
    assert art["title"] == "Sotorasib for Lung Cancers with KRAS p.G12C Mutation"
    # Check that AbstractText preserved markup inside labels
    assert "specifically and irreversibly inhibits KRAS(G12C)" in art["abstract"]
    assert "Confirmed response occurred in 46 patients" in art["abstract"]
    assert "The New England Journal of Medicine" in art["journal"]


def test_indication_hyphenation_and_acronym_matching():
    """Verify that CodeBreaK 200 with hyphenated 'non-small-cell' and 'NSCLC' is recognized as direct evidence (Tier 1/2) and not demoted to Tier 4."""
    ra = RetrievalAgent()
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="sotorasib",
            target_indication="non-small cell lung cancer",
            molecule_identified=True,
        )
    )

    # CodeBreaK 200 (vs docetaxel) is an active comparator trial in NSCLC
    doc_cb200 = UnifiedDocument(
        pmid="36764316",
        title="Sotorasib versus docetaxel for previously treated non-small-cell lung cancer with KRAS(G12C) mutation: a randomised, open-label, phase 3 trial (CodeBreaK 200)",
        abstract="Patients with KRAS(G12C)-mutated advanced NSCLC were randomly assigned to oral sotorasib or intravenous docetaxel. Progression-free survival was significantly longer with sotorasib.",
        source=DocumentSource.PUBMED,
    )

    ra._compute_relevance(doc_cb200, sq)
    # Must NOT be demoted to Tier 4 (0.35)
    assert doc_cb200.relevance_tier in (1, 2)
    assert doc_cb200.query_relevance_score >= 0.80

    # CodeBreaK 100 (single-agent Sotorasib in NSCLC)
    doc_cb100 = UnifiedDocument(
        pmid="34096690",
        title="Sotorasib for Lung Cancers with KRAS p.G12C Mutation",
        abstract="In patients with advanced non-small-cell lung cancer harboring KRAS p.G12C, sotorasib provided durable clinical benefit.",
        source=DocumentSource.PUBMED,
    )
    ra._compute_relevance(doc_cb100, sq)
    assert doc_cb100.relevance_tier == 1
    assert doc_cb100.query_relevance_score == 1.0


def test_acronym_word_boundary_avoids_substring_false_positives():
    """Verify that acronyms like 'nsclc' match with word boundaries and do not match inside random words."""
    # Strict word boundary check
    assert term_matches("nsclc", "Advanced NSCLC patient cohorts") is True
    assert term_matches("nsclc", "Unscrupulous claims made") is False
    assert term_matches("crc", "Metastatic CRC evaluation") is True
    assert term_matches("crc", "Microscopic evaluation") is False


def test_off_target_primary_disease_filtering():
    """Verify that a paper about Colorectal Cancer that mentions NSCLC incidentally is labeled Tier 4, not Tier 1."""
    ra = RetrievalAgent()
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="sotorasib",
            target_indication="non-small cell lung cancer",
            molecule_identified=True,
        )
    )

    doc = UnifiedDocument(
        pmid="37190303",
        title="The Therapeutic Landscape for KRAS-Mutated Colorectal Cancer",
        abstract="Colorectal cancer is a lethal cancer. While sotorasib is approved for non-small cell lung cancer, response rates in colorectal cancer remain lower.",
        source=DocumentSource.PUBMED,
    )

    ra._compute_relevance(doc, sq)
    # Must be filtered as Tier 4: Indirect / Off-Target Evidence
    assert doc.relevance_tier == 4
    assert "Off-Target" in doc.relevance_label
    assert doc.query_relevance_score == 0.35


# =============================================================================
# PHASE 2 TESTS: STUDY-TYPE CLASSIFICATION AND EVIDENCE RANKING
# =============================================================================

def test_clinicaltrials_protocol_classified_as_registration_not_rct():
    """Verify that an ongoing ClinicalTrials.gov registration is classified as trial_registration, not rct."""
    doc = UnifiedDocument(
        nct_id="NCT06582771",
        title="A Phase 2 Study of First-line Sotorasib for Patients With Advanced KRAS G12C-mutant Non-small Cell Lung Cancer",
        abstract="The researchers are doing this study to see if first-line sotorasib works well in advanced non-small cell lung cancer.",
        source=DocumentSource.CLINICALTRIALS,
    )

    stype = EvidenceRankingAgent._heuristic_classify_study_type(doc)
    assert stype == "trial_registration"
    assert STUDY_TYPE_WEIGHTS[stype] == 0.35  # Protocol registration quality weight


def test_published_rct_classified_as_rct():
    """Verify that a peer-reviewed published randomized trial reporting outcomes is classified as rct."""
    doc = UnifiedDocument(
        pmid="36764316",
        title="Sotorasib versus docetaxel for previously treated non-small-cell lung cancer: a randomised, open-label, phase 3 trial (CodeBreaK 200)",
        abstract="In this randomized controlled trial, patients were randomly assigned to sotorasib or docetaxel. Progression-free survival was significantly prolonged with sotorasib (hazard ratio 0.66; p=0.0017).",
        source=DocumentSource.PUBMED,
    )

    stype = EvidenceRankingAgent._heuristic_classify_study_type(doc)
    assert stype == "rct"
    assert STUDY_TYPE_WEIGHTS[stype] == 0.80  # Full RCT quality weight


def test_eqs_renormalization_when_bibliometric_metrics_missing():
    """Verify that when impact factor and citations are missing (0.0), EQS is renormalized across available components."""
    mock_gemini = MagicMock()
    mock_gemini.get_query_embedding = AsyncMock(return_value=[0.1] * 10)
    mock_gemini.get_embedding = AsyncMock(return_value=[0.1] * 10)
    mock_gemini.classify_study_type = AsyncMock(return_value="rct")

    era = EvidenceRankingAgent(gemini=mock_gemini)
    sq = StructuredQuery(
        grounding=MoleculeGrounding(primary_molecule="sotorasib", target_indication="NSCLC", molecule_identified=True),
        pubmed_query_string="sotorasib nsclc",
    )

    doc = UnifiedDocument(
        pmid="36764316",
        title="Sotorasib versus docetaxel for previously treated non-small-cell lung cancer: a randomised, phase 3 trial",
        abstract="Randomized trial demonstrating hazard ratio 0.66, p=0.0017.",
        source=DocumentSource.PUBMED,
        impact_factor=0.0,  # Missing from API
        citation_count=0,   # Missing from API
        publication_year=2024,
    )
    doc.query_relevance_score = 1.0
    doc.relevance_tier = 1

    ranked = asyncio.run(era.process([doc], sq))
    assert len(ranked) == 1
    rd = ranked[0]
    # Check that EQS components reflect re-normalization
    assert rd.eqs_components.renormalized is True
    assert rd.eqs_components.journal_impact_available is False
    assert rd.eqs_components.citation_impact_available is False
    # Published RCT with high relevance and recency must achieve EQS >= 0.70 (not capped at 0.54)
    assert rd.eqs_score >= 0.70


# =============================================================================
# PHASE 3 TESTS: SYNTHESIS AND SAFETY
# =============================================================================

def test_safety_extraction_pools_across_all_retrieved_records():
    """Verify that adverse event data from a paper beyond the first 8 documents is extracted and included in safety."""
    sa = SummarisationAgent(gemini=MagicMock())
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="sotorasib",
            target_indication="non-small cell lung cancer",
            user_intent=IntentType.EVIDENCE_RETRIEVAL,
            molecule_identified=True,
        )
    )

    # Create 15 dummy docs, where doc #13 is a dedicated pooled safety paper
    docs = []
    for i in range(1, 16):
        if i == 13:
            doc = RankedDocument(
                pmid="39846981",
                title="Pooled safety analysis and management of sotorasib-related adverse events in KRAS G12C-mutated NSCLC",
                abstract="Pooled analysis showed treatment-related adverse events: diarrhea (34%), elevated ALT (10%), and elevated AST (10%). Hepatotoxicity required dose modification.",
                source=DocumentSource.PUBMED,
                study_type="cohort",
                eqs_score=0.65,
                relevance_tier=1,
                query_relevance_score=1.0,
            )
        else:
            doc = RankedDocument(
                doc_id=f"doc_{i}",
                pmid=f"100000{i}",
                title=f"Study title {i} evaluating efficacy",
                abstract=f"Objective study findings on efficacy endpoint number {i}.",
                source=DocumentSource.PUBMED,
                study_type="cohort",
                eqs_score=0.60,
                relevance_tier=1,
                query_relevance_score=1.0,
            )
        docs.append(doc)

    summary = sa._fallback_summary(sq, start=0.0, ranked_docs=docs)

    # Verify that safety findings from doc #13 were extracted into risks_limitations
    assert "diarrhea" in summary.risks_limitations.lower()
    assert summary.safety_relevant_count >= 1


def test_no_pediatric_boilerplate_in_adult_oncology():
    """Verify that the executive summary for Sotorasib in adult NSCLC does not contain pediatric boilerplate."""
    sa = SummarisationAgent(gemini=MagicMock())
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="sotorasib",
            target_indication="non-small cell lung cancer",
            molecule_identified=True,
        )
    )

    doc = RankedDocument(
        pmid="36764316",
        title="Phase 3 trial in adult patients with NSCLC",
        abstract="Adult patients with advanced NSCLC were enrolled. Sotorasib improved outcomes.",
        source=DocumentSource.PUBMED,
        study_type="rct",
        eqs_score=0.80,
        relevance_tier=1,
    )

    summary = sa._fallback_summary(sq, start=0.0, ranked_docs=[doc])
    assert "pediatric surveillance" not in summary.executive_summary.lower()
    assert "pediatric surveillance" not in summary.main_summary.lower()


def test_sotorasib_recognized_as_established_indication_for_nsclc():
    """Verify that Sotorasib in KRAS G12C NSCLC is recognized as an established FDA-approved indication."""
    assert SummarisationAgent._is_established_indication("sotorasib", "non-small cell lung cancer") is True
    assert SummarisationAgent._is_established_indication("lumakras", "nsclc") is True
    assert SummarisationAgent._is_established_indication("amg 510", "kras g12c") is True
    # Off-target indication must return False
    assert SummarisationAgent._is_established_indication("sotorasib", "colorectal cancer") is False


def test_contradiction_absence_truthful_statement():
    """Verify that contradiction absence is clearly described as absence of flagged conflicts, not proof of complete agreement."""
    sa = SummarisationAgent(gemini=MagicMock())
    sq = StructuredQuery(
        grounding=MoleculeGrounding(primary_molecule="sotorasib", target_indication="NSCLC", molecule_identified=True)
    )

    doc1 = RankedDocument(
        pmid="1",
        title="Study 1 on Sotorasib Efficacy",
        abstract="In this clinical investigation, results demonstrate consistent efficacy in patients without significant variation.",
        study_type="cohort",
        eqs_score=0.6,
        relevance_tier=1,
    )
    doc2 = RankedDocument(
        pmid="2",
        title="Study 2 on Sotorasib Tolerability",
        abstract="In this multicenter investigation, findings show consistent tolerability and favorable safety outcomes.",
        study_type="cohort",
        eqs_score=0.6,
        relevance_tier=1,
    )

    contra_report = ContradictionReport(contradiction_count=0, contradiction_alert=False, analysis_performed=True)
    summary = sa._fallback_summary(sq, start=0.0, ranked_docs=[doc1, doc2], contradiction_report=contra_report)

    assert "does not establish uniform agreement" in summary.contradictions_uncertainties
    assert "absence of flagged conflict does not confirm complete agreement" in summary.executive_summary


# =============================================================================
# PHASE 4 TESTS: EVIDENCE ACCOUNTING IN RESPONSE AGENT
# =============================================================================

def test_evidence_accounting_distinguishes_counts():
    """Verify that response generation explicitly distinguishes retrieved, unique sources, unique studies, and safety records."""
    rga = ResponseGenerationAgent(gemini=MagicMock())
    grounding = MoleculeGrounding(primary_molecule="sotorasib", target_indication="NSCLC", molecule_identified=True)

    sa = SummarisationAgent(gemini=MagicMock())
    sq = StructuredQuery(grounding=grounding)

    docs = [
        RankedDocument(doc_id="1", pmid="36764316", source=DocumentSource.PUBMED, title="Doc 1", abstract="Adverse events: nausea", study_type="rct", eqs_score=0.85, relevance_tier=1),
        RankedDocument(doc_id="2", nct_id="NCT04303780", source=DocumentSource.CLINICALTRIALS, title="Doc 2", abstract="Clinical trial registry", study_type="trial_registration", eqs_score=0.60, relevance_tier=1),
        RankedDocument(doc_id="3", pmid="39846981", source=DocumentSource.PUBMED, title="Doc 3", abstract="Safety: elevated ALT and diarrhea", study_type="cohort", eqs_score=0.65, relevance_tier=1),
    ]

    summary = sa._fallback_summary(sq, start=0.0, ranked_docs=docs)
    md = rga._build_markdown_fallback(grounding, summary, sq=sq, ranked_docs=docs)

    # Check evidence accounting block in markdown
    assert "Evidence Accounting: 3 record(s) supplied to response generation" in md
    assert "2 distinct source(s)" in md
    assert "3 unique study identifier(s)" in md
    assert "safety-relevant record(s) evaluated" in md


# =============================================================================
# PHASE 5 TESTS: CACHE INTEGRITY, SEPARATE STUDY COUNTS & CANCER SURVEILLANCE
# =============================================================================

def test_study_types_reported_separately_not_combined():
    """Verify that RCTs, systematic reviews/meta-analyses, and registrations are reported in separate categories."""
    sa = SummarisationAgent(gemini=MagicMock())
    sq = StructuredQuery(
        grounding=MoleculeGrounding(primary_molecule="sotorasib", target_indication="NSCLC", molecule_identified=True)
    )

    docs = [
        RankedDocument(doc_id="1", pmid="36764316", source=DocumentSource.PUBMED, title="CodeBreaK 200", abstract="Phase 3 trial in NSCLC.", study_type="rct", eqs_score=0.82, relevance_tier=1),
        RankedDocument(doc_id="2", pmid="37950424", source=DocumentSource.PUBMED, title="Meta-analysis", abstract="Meta-analysis of trials.", study_type="meta_analysis", eqs_score=0.80, relevance_tier=1),
        RankedDocument(doc_id="3", nct_id="NCT04667234", source=DocumentSource.CLINICALTRIALS, title="Protocol", abstract="Trial protocol.", study_type="trial_registration", eqs_score=0.74, relevance_tier=1),
    ]

    summary = sa._fallback_summary(sq, start=0.0, ranked_docs=docs)
    exec_summary = summary.executive_summary

    # Must NOT contain the combined phrase
    assert "randomized trial(s)/systematic review(s)" not in exec_summary
    # Must report them separately
    assert "1 randomized controlled trial(s)" in exec_summary
    assert "1 systematic review(s)/meta-analysis/analyses" in exec_summary
    assert "1 clinical trial registration(s)" in exec_summary


def test_adult_oncology_indicates_adult_cohort_surveillance():
    """Verify that adult cancer/NSCLC indications do not mention pediatric surveillance and instead state adult surveillance."""
    sa = SummarisationAgent(gemini=MagicMock())
    sq = StructuredQuery(
        grounding=MoleculeGrounding(primary_molecule="sotorasib", target_indication="non-small cell lung cancer", molecule_identified=True)
    )

    docs = [
        RankedDocument(doc_id="1", pmid="36764316", source=DocumentSource.PUBMED, title="CodeBreaK 200", abstract="Adults with KRAS G12C NSCLC.", study_type="rct", eqs_score=0.82, relevance_tier=1),
    ]

    summary = sa._fallback_summary(sq, start=0.0, ranked_docs=docs)
    assert "pediatric surveillance" not in summary.executive_summary.lower()
    assert "adult cohorts remain ongoing" in summary.executive_summary.lower()


def test_cache_self_healing_invalidates_stale_legacy_boilerplate(tmp_path):
    """Verify that a cached entry containing legacy boilerplate is detected as stale and invalidated."""
    async def _test():
        from services.cache_service import CacheService
        from routes.query import execute_query
        from models.schemas import QueryRequest, UserPreferences

        db_path = str(tmp_path / "test_cache.db")
        cache = CacheService(db_path)
        await cache.init_db()

        pref_dict = UserPreferences().model_dump()
        raw_q = "Analyze the efficacy and safety of sotorasib in KRAS G12C NSCLC"
        cache_key = cache.generate_query_cache_key(raw_q, pref_dict)

        stale_payload = {
            "primary_molecule": "Sotorasib",
            "target_indication": "Non-Small Cell Lung Cancer",
            "molecule_identified": True,
            "response_text": (
                "Old stale report. Longitudinal real-world pediatric surveillance and "
                "head-to-head active-comparator trials remain ongoing."
            ),
            "session_id": "test-sid",
        }
        await cache.set(cache_key, "query", stale_payload, ttl_hours=24)

        # Pre-condition: cache has the entry
        cached = await cache.get(cache_key)
        assert cached is not None
        assert "pediatric surveillance and head-to-head" in cached["response_text"]

        # When query route checks cache, it should detect staleness and delete the entry
        mock_pipeline = AsyncMock()
        mock_pipeline.run.return_value = MagicMock(
            session_id="test-sid",
            response_text="Fresh report without boilerplate",
            model_dump=lambda: {"response_text": "Fresh report without boilerplate"}
        )
        mock_session = AsyncMock()
        mock_session.get_session.return_value = MagicMock(conversation_history=[])

        req = QueryRequest(raw_query=raw_q, session_id="test-sid")
        await execute_query(req, services=(mock_pipeline, mock_session, cache))

        # Post-condition: stale cache entry was invalidated and fresh pipeline executed
        mock_pipeline.run.assert_called_once()
        new_cached = await cache.get(cache_key)
        assert new_cached is not None
        assert "pediatric surveillance and head-to-head" not in new_cached["response_text"]
        assert new_cached["response_text"] == "Fresh report without boilerplate"

    asyncio.run(_test())


def test_bypass_cache_flag_forces_fresh_execution(tmp_path):
    """Verify that bypass_cache=True in QueryRequest skips cache lookup and runs pipeline fresh."""
    async def _test():
        from services.cache_service import CacheService
        from routes.query import execute_query
        from models.schemas import QueryRequest, UserPreferences

        db_path = str(tmp_path / "test_cache.db")
        cache = CacheService(db_path)
        await cache.init_db()

        pref_dict = UserPreferences().model_dump()
        raw_q = "Test bypass query"
        cache_key = cache.generate_query_cache_key(raw_q, pref_dict)

        await cache.set(cache_key, "query", {"response_text": "Old cached answer"}, ttl_hours=24)

        mock_pipeline = AsyncMock()
        mock_pipeline.run.return_value = MagicMock(
            session_id="test-sid",
            response_text="Fresh pipeline execution",
            model_dump=lambda: {"response_text": "Fresh pipeline execution"}
        )
        mock_session = AsyncMock()
        mock_session.get_session.return_value = MagicMock(conversation_history=[])

        req = QueryRequest(raw_query=raw_q, session_id="test-sid", bypass_cache=True)
        await execute_query(req, services=(mock_pipeline, mock_session, cache))

        mock_pipeline.run.assert_called_once()

    asyncio.run(_test())

