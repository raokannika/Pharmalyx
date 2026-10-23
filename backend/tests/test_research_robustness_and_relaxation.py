"""
Test suite validating research query robustness, arbitrary molecule extraction,
staged query relaxation, citation verification, and error vs zero-evidence distinction.
"""

import unittest
from unittest.mock import MagicMock, AsyncMock, patch

from models.schemas import (
    StructuredQuery, MoleculeGrounding, RankedDocument, DocumentSource,
    IntentType, EvidenceSummary, QueryResponse, QueryRequest, UserPreferences,
    RetrievalStats, SourceStatus, ContradictionReport, TemporalFilter
)
from agents.qua.agent import QueryUnderstandingAgent, _extract_candidate_drugs, _extract_candidate_indication
from agents.retrieval.agent import RetrievalAgent
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent
from services.gemini_service import GeminiService, validate_citations


class TestMoleculeAndIndicationExtraction(unittest.IsolatedAsyncioTestCase):
    """Tests that molecules outside the legacy 11-drug list are properly grounded."""

    def test_extract_candidate_drugs_expanded_lexicon(self):
        test_cases = [
            ("What is the clinical efficacy of ibrutinib in chronic lymphocytic leukemia?", "Ibrutinib"),
            ("Evaluate sotorasib in KRAS G12C mutated non-small cell lung cancer", "Sotorasib"),
            ("Adalimumab adverse events in rheumatoid arthritis patients", "Adalimumab"),
            ("Can dapagliflozin improve outcomes in heart failure?", "Dapagliflozin"),
            ("Efficacy of osimertinib in EGFR-mutant lung carcinoma", "Osimertinib"),
            ("Safety and efficacy of olaparib in BRCA-mutated ovarian cancer", "Olaparib"),
            ("Investigating upadacitinib for moderate to severe atopic dermatitis", "Upadacitinib"),
            ("Is empagliflozin effective for chronic kidney disease?", "Empagliflozin"),
            ("Use of nivolumab in advanced melanoma", "Nivolumab"),
        ]
        for query, expected_molecule in test_cases:
            candidates = _extract_candidate_drugs(query)
            self.assertIn(expected_molecule, candidates, f"Expected {expected_molecule} in {candidates} for query '{query}'")

    def test_stopwords_not_extracted_as_molecules(self):
        """Clinical trial terms must not be misidentified as drug entities."""
        query = "What is the efficacy and safety in a phase 3 clinical trial for adult patients?"
        candidates = _extract_candidate_drugs(query)
        for term in ["Efficacy", "Safety", "Phase", "Trial", "Clinical", "Patient", "Adult"]:
            self.assertNotIn(term, candidates)

    def test_extract_candidate_indication(self):
        """Prepositional and disease phrases are extracted accurately."""
        query1 = "What is the efficacy of ibrutinib in chronic lymphocytic leukemia?"
        ind1 = _extract_candidate_indication(query1, ["Ibrutinib"])
        self.assertTrue("leukemia" in ind1.lower() or "chronic lymphocytic" in ind1.lower())

        query2 = "Can empagliflozin treat chronic kidney disease?"
        ind2 = _extract_candidate_indication(query2, ["Empagliflozin"])
        self.assertTrue("chronic kidney disease" in ind2.lower() or "kidney" in ind2.lower())

    async def test_qua_agent_identifies_novel_drug_in_grounding(self):
        """QUA agent produces StructuredQuery with molecule_identified=True for novel drug."""
        gemini_mock = MagicMock(spec=GeminiService)
        # Mock Gemini failing to test robust fallback
        gemini_mock.generate_json = AsyncMock(side_effect=RuntimeError("LLM quota exceeded"))

        qua = QueryUnderstandingAgent(gemini=gemini_mock)
        sq = await qua.process("What are the clinical trial outcomes of sotorasib in lung cancer?")

        self.assertTrue(sq.grounding.molecule_identified)
        self.assertEqual(sq.grounding.primary_molecule, "Sotorasib")
        self.assertTrue("lung cancer" in sq.grounding.target_indication.lower() or "cancer" in sq.grounding.target_indication.lower())


class TestStagedQueryRelaxation(unittest.IsolatedAsyncioTestCase):
    """Tests staged PubMed query relaxation when initial strict queries return 0 hits."""

    async def test_staged_relaxation_stage_1_date_removal(self):
        """When initial query with date filter returns 0 hits, stage 1 relaxes the date constraint."""
        ra = RetrievalAgent()
        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Sotorasib",
                molecule_identified=True,
                target_indication="Non-Small Cell Lung Cancer",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            ),
            pubmed_query_string="(\"Sotorasib\"[TIAB]) AND (\"Non-Small Cell Lung Cancer\"[TIAB])",
            temporal_filter=TemporalFilter(from_year=2021, to_year=2026),
        )

        call_count = 0
        async def fake_search(query_str, max_results=20, date_range=None):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First attempt: date_range is provided, return 0 hits
                self.assertIsNotNone(date_range)
                return []
            # Second attempt (Stage 1 relaxation): date_range is None, return hits
            self.assertIsNone(date_range)
            return ["32955176"]

        async def fake_fetch_abstracts(pmids):
            return [{
                "pmid": "32955176",
                "title": "Sotorasib clinical trial in KRAS G12C mutant advanced NSCLC",
                "authors": ["Canon J"],
                "year": 2020,
                "abstract": "Sotorasib showed antitumor activity in KRAS G12C mutant advanced NSCLC.",
                "pub_type": "clinical_trial",
                "doi": "10.1056/NEJMoa1917239",
                "journal": "N Engl J Med",
            }]

        ra.pubmed.search = AsyncMock(side_effect=fake_search)
        ra.pubmed.fetch_abstracts = AsyncMock(side_effect=fake_fetch_abstracts)

        stats = RetrievalStats()
        docs = await ra._fetch_pubmed_safe(sq, stats)

        self.assertEqual(len(docs), 1)
        self.assertTrue(stats.relaxation_applied)
        self.assertEqual(stats.relaxation_stage, 1)
        self.assertIn("Stage 1 relaxation applied", stats.relaxation_notes)

    async def test_staged_relaxation_stage_2_tag_removal(self):
        """When stage 1 returns 0 hits, stage 2 removes strict [TIAB] tags."""
        ra = RetrievalAgent()
        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Ibrutinib",
                molecule_identified=True,
                target_indication="Waldenstrom Macroglobulinemia",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            ),
            pubmed_query_string="(\"Ibrutinib\"[TIAB]) AND (\"Waldenstrom Macroglobulinemia\"[TIAB])",
            temporal_filter=TemporalFilter(from_year=2022, to_year=2026),
        )

        attempts = []
        async def fake_search(query_str, max_results=20, date_range=None):
            attempts.append((query_str, date_range))
            if len(attempts) <= 2:
                # Initial and Stage 1 return 0
                return []
            # Stage 2 (without [TIAB]) returns hits
            self.assertNotIn("[TIAB]", query_str)
            return ["25853745"]

        async def fake_fetch_abstracts(pmids):
            return [{
                "pmid": "25853745",
                "title": "Ibrutinib in Waldenstrom macroglobulinemia",
                "authors": ["Treon SP"],
                "year": 2015,
                "abstract": "Ibrutinib showed high response rates in patients.",
                "pub_type": "clinical_trial",
                "doi": "",
                "journal": "N Engl J Med",
            }]

        ra.pubmed.search = AsyncMock(side_effect=fake_search)
        ra.pubmed.fetch_abstracts = AsyncMock(side_effect=fake_fetch_abstracts)

        stats = RetrievalStats()
        docs = await ra._fetch_pubmed_safe(sq, stats)

        self.assertEqual(len(docs), 1)
        self.assertTrue(stats.relaxation_applied)
        self.assertEqual(stats.relaxation_stage, 2)
        self.assertIn("Stage 2 relaxation applied", stats.relaxation_notes)


class TestNoEvidenceVsProviderError(unittest.IsolatedAsyncioTestCase):
    """Tests clear distinction between zero evidence and upstream provider/network errors."""

    async def test_zero_evidence_returns_truthful_notice_without_hallucinations(self):
        """When 0 documents are retrieved and sources succeeded, no clinical claims or citations are invented."""
        gemini_mock = MagicMock(spec=GeminiService)
        sa = SummarisationAgent(gemini=gemini_mock)
        rga = ResponseGenerationAgent(gemini=gemini_mock)

        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="NonexistentMoleculesX12",
                molecule_identified=True,
                target_indication="Hypothetical Rare Condition",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            )
        )
        empty_cda = ContradictionReport(contradiction_alert=False, contradiction_count=0)
        source_statuses = {"pubmed": "success", "clinicaltrials": "success"}

        summary = await sa.process(
            ranked_documents=[],
            contradiction_report=empty_cda,
            sq=sq,
            source_statuses=source_statuses,
        )

        self.assertTrue(
            "No published evidence records" in summary.executive_summary
            or "zero matching records" in summary.executive_summary
        )
        self.assertEqual(len(summary.key_findings), 0)

        # RGA response
        resp = await rga.process(
            original_query="What is the efficacy of NonexistentMoleculesX12?",
            sq=sq,
            ranked_documents=[],
            contradiction_report=empty_cda,
            evidence_summary=summary,
            source_statuses=source_statuses,
        )

        self.assertEqual(resp.total_sources_retrieved, 0)
        self.assertTrue(
            "Literature Search Notice" in resp.response_text
            or "No indexed biomedical literature" in resp.response_text
        )
        # Ensure LLM was not asked to generate hallucinated citations
        self.assertEqual(gemini_mock.generate_json.call_count, 0)

    async def test_provider_timeout_produces_provider_failure_notice(self):
        """When upstream providers timeout or fail, explicit Provider Failure Notice is rendered."""
        gemini_mock = MagicMock(spec=GeminiService)
        sa = SummarisationAgent(gemini=gemini_mock)
        rga = ResponseGenerationAgent(gemini=gemini_mock)

        sq = StructuredQuery(
            grounding=MoleculeGrounding(
                primary_molecule="Ibrutinib",
                molecule_identified=True,
                target_indication="CLL",
                user_intent=IntentType.EVIDENCE_RETRIEVAL,
            )
        )
        empty_cda = ContradictionReport(contradiction_alert=False, contradiction_count=0)
        source_statuses = {"pubmed": "timeout", "clinicaltrials": "error"}

        summary = await sa.process(
            ranked_documents=[],
            contradiction_report=empty_cda,
            sq=sq,
            source_statuses=source_statuses,
        )

        self.assertTrue(
            "PROVIDER RETRIEVAL FAILURE" in summary.final_decision_recommendation
            or "provider service error or network timeout" in summary.executive_summary
        )

        resp = await rga.process(
            original_query="Efficacy of ibrutinib in CLL",
            sq=sq,
            ranked_documents=[],
            contradiction_report=empty_cda,
            evidence_summary=summary,
            source_statuses=source_statuses,
        )

        self.assertIn("Provider Retrieval Notice", resp.response_text)
        self.assertTrue("PUBMED" in resp.response_text or "CLINICALTRIALS" in resp.response_text)


class TestCitationValidation(unittest.TestCase):
    """Tests GeminiService citation validation to prevent hallucinated citations."""

    def test_validate_citations_accepts_valid_citations(self):
        allowed = {"12345678", "NCT01234567", "DB00123"}
        valid_dict = {"text": "Metformin is effective [PMID: 12345678] and ongoing study [NCT01234567]."}

        is_valid, invalid_found = validate_citations(valid_dict, allowed)
        self.assertTrue(is_valid)
        self.assertEqual(len(invalid_found), 0)

    def test_validate_citations_rejects_hallucinated_citations(self):
        allowed = {"12345678"}
        hallucinated_dict = {"text": "Montelukast improves FEV1 [PMID: 99999999]."}

        is_valid, invalid_found = validate_citations(hallucinated_dict, allowed)
        self.assertFalse(is_valid)
        self.assertIn("PMID:99999999", invalid_found)
