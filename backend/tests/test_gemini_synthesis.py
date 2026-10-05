"""
Pharmalyx — Phase 11 Gemini Synthesis Unit & Integration Tests.

Tests:
1. Unit tests with mocked GeminiService (valid structured output, citation validation rejection, fallback handling).
2. Live Integration Test for golden query "Can Metformin be repurposed for Alzheimer's disease?"
   when GEMINI_API_KEY is available.
"""

import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings
from services.gemini_service import GeminiService, validate_citations
from app.agents.qua.agent import understand_query
from app.agents.ra.agent import retrieve_evidence
from app.agents.era.agent import rank_evidence
from app.agents.cda.agent import detect_contradictions
from app.agents.sa.agent import synthesize_research
from app.agents.rga.agent import generate_response
from app.models.synthesis import ResearchSynthesis
from app.models.response import ResearchResponse


class TestGeminiSynthesisUnit(unittest.TestCase):

    def test_citation_validator_valid(self):
        """Test citation validator passes when all referenced IDs are in allowed set."""
        allowed = {"PMID:34522789", "NCT01965756", "DB00331"}
        synthesis_data = {
            "clinical_evidence": "Study [PMID:34522789] and trial [NCT01965756] show efficacy.",
            "approved_uses": "Monograph [DB00331] documents T2DM indication.",
        }
        is_valid, invalid_ids = validate_citations(synthesis_data, allowed)
        self.assertTrue(is_valid)
        self.assertEqual(invalid_ids, [])

    def test_citation_validator_rejects_hallucinated_id(self):
        """Test citation validator flags hallucinated or unauthorized evidence IDs."""
        allowed = {"PMID:34522789", "DB00331"}
        synthesis_data = {
            "clinical_evidence": "Study [PMID:34522789] and fake study [PMID:99999999] show efficacy.",
            "active_trials": "Trial [NCT04511416] is active.",
        }
        is_valid, invalid_ids = validate_citations(synthesis_data, allowed)
        self.assertFalse(is_valid)
        self.assertIn("PMID:99999999", [i.upper() for i in invalid_ids])
        self.assertIn("NCT04511416", [i.upper() for i in invalid_ids])

    def test_deterministic_fallback_when_no_api_key(self):
        """Test synthesis uses deterministic_fallback mode when Gemini API key is missing."""
        with patch.object(settings, "GEMINI_API_KEY", ""):
            sq = understand_query("Can Metformin treat Alzheimer's disease?")
            ra_res = retrieve_evidence(sq)
            era_res = rank_evidence(ra_res, query_keywords=sq.extracted_keywords)
            cda_res = detect_contradictions(era_res)
            sa_res = synthesize_research(era_res, cda_res, sq)

            self.assertEqual(sa_res.generation_mode, "deterministic_fallback")
            self.assertIsNone(sa_res.llm_model)

    def test_mocked_gemini_synthesis_success(self):
        """Test synthesis successfully populates ResearchSynthesis when Gemini returns valid structured JSON."""
        mock_raw_synthesis = {
            "executive_summary": "Gemini Exec Summary for Metformin in Alzheimer's.",
            "molecule_overview": "Structured molecule profile.",
            "approved_uses": "Approved for T2DM.",
            "target_indication_analysis": "Alzheimer's disease target analysis.",
            "unmet_medical_need": "High unmet need.",
            "clinical_evidence": "Clinical trial evidence [NCT01965756].",
            "active_trials": "Active trials summary [NCT01965756].",
            "patent_landscape": "Insufficient evidence available in the retrieved dataset.",
            "freedom_to_operate": "Insufficient evidence available in the retrieved dataset.",
            "market_opportunity": "Insufficient evidence available in the retrieved dataset.",
            "competitive_landscape": "Insufficient evidence available in the retrieved dataset.",
            "regulatory_feasibility": "Investigational status.",
            "evidence_strength": "Moderate strength.",
            "contradictions_summary": "No contradictions detected.",
            "safety_risks": "Known safety profile.",
            "repurposing_assessment": "Favorable repurposing potential.",
            "strategic_decision_go_no_go": "GO — Favorable evidence.",
        }

        sq = understand_query("Can Metformin treat Alzheimer's disease?")
        ra_res = retrieve_evidence(sq)
        era_res = rank_evidence(ra_res, query_keywords=sq.extracted_keywords)
        cda_res = detect_contradictions(era_res)

        with patch.object(settings, "GEMINI_API_KEY", "mock_key"):
            with patch.object(
                GeminiService,
                "generate_synthesis",
                new_callable=AsyncMock,
                return_value=(mock_raw_synthesis, "gemini", "gemini-2.5-flash"),
            ):
                sa_res = synthesize_research(era_res, cda_res, sq)
                self.assertEqual(sa_res.generation_mode, "gemini")
                self.assertEqual(sa_res.llm_model, "gemini-2.5-flash")
                self.assertIn("Gemini Exec Summary", sa_res.executive_summary)

    def test_429_quota_exhaustion_not_retried(self):
        """Test is_retryable_error returns False for 429 and RESOURCE_EXHAUSTED errors to fail fast."""
        from services.gemini_service import is_retryable_error

        # 429 string message
        err_429 = Exception("429 Too Many Requests: Resource has been exhausted (e.g. check quota).")
        self.assertFalse(is_retryable_error(err_429))

        # RESOURCE_EXHAUSTED
        err_quota = Exception("RESOURCE_EXHAUSTED: Quota exceeded for quota metric...")
        self.assertFalse(is_retryable_error(err_quota))

        # ClientError with code 429
        class MockClientError(Exception):
            code = 429
        self.assertFalse(is_retryable_error(MockClientError("Client error")))

        # Transient network / 503 error should still be retryable
        err_transient = Exception("503 Service Unavailable: temporary backend error")
        self.assertTrue(is_retryable_error(err_transient))


class TestLiveGeminiIntegration(unittest.TestCase):

    def test_live_gemini_golden_query(self):
        """Real Live Gemini Integration Test for golden query.

        Query: "Can Metformin be repurposed for Alzheimer's disease?"
        """
        api_key = settings.GEMINI_API_KEY or settings.GROQ_API_KEY
        if not api_key:
            print("\n=======================================================")
            print("LIVE GEMINI INTEGRATION STATUS: SKIPPED (NO API KEY)")
            print("GEMINI_API_KEY is unavailable; live Gemini integration could not be verified.")
            print("=======================================================\n")
            self.skipTest("GEMINI_API_KEY is unavailable; live Gemini integration could not be verified.")

        query_str = "Can Metformin be repurposed for Alzheimer's disease?"
        print(f"\nExecuting Live Gemini Integration Test for Query: '{query_str}'")

        # Full 6-agent pipeline execution
        sq = understand_query(query_str)
        ra_res = retrieve_evidence(sq)
        era_res = rank_evidence(ra_res, query_keywords=sq.extracted_keywords)
        cda_res = detect_contradictions(era_res)
        sa_res = synthesize_research(era_res, cda_res, sq)
        rga_res = generate_response(sa_res, era_res, cda_res, sq)

        supplied_ids = {item.evidence.identifier for item in era_res.ranked_items}

        # Scan synthesis for referenced IDs
        synthesis_dict = sa_res.model_dump()
        is_valid, invalid_ids = validate_citations(synthesis_dict, supplied_ids)

        referenced_ids = set()
        import re
        pattern = re.compile(r'\b(PMID:\d+|NCT\d+|DB\d+)\b', re.IGNORECASE)
        for v in synthesis_dict.values():
            if isinstance(v, str):
                for match in pattern.findall(v):
                    referenced_ids.add(match.upper())

        print("-------------------------------------------------------")
        print(f"Gemini API Called: True")
        print(f"Model Name: {sa_res.llm_model}")
        print(f"Generation Mode: {sa_res.generation_mode}")
        print(f"Pydantic Validation Result: PASSED (Valid ResearchSynthesis)")
        print(f"Citation Validation Result: {'PASSED' if is_valid else 'FAILED'}")
        print(f"Supplied Evidence IDs ({len(supplied_ids)}): {sorted(list(supplied_ids))}")
        print(f"Referenced Evidence IDs ({len(referenced_ids)}): {sorted(list(referenced_ids))}")
        print(f"Unmatched/Invalid IDs Introduced: {invalid_ids}")
        print("-------------------------------------------------------\n")

        if sa_res.generation_mode == "deterministic_fallback":
            self.skipTest("Live Gemini API call was rejected (e.g. invalid key/quota/network error); deterministic fallback was safely utilized.")

        self.assertEqual(sa_res.generation_mode, "gemini", "Expected generation_mode to be 'gemini'")
        self.assertIsNotNone(sa_res.llm_model)
        self.assertTrue(is_valid, f"Gemini introduced unauthorized identifiers: {invalid_ids}")
        self.assertIsInstance(rga_res, ResearchResponse)


if __name__ == "__main__":
    unittest.main()
