import unittest

from app.agents.qua import (
    QueryParser,
    QUAService,
    QueryValidator,
    QueryValidationError,
    understand_query,
)
from app.models.query import StructuredQuery


class TestQueryUnderstandingAgent(unittest.TestCase):

    def setUp(self):
        self.parser = QueryParser()
        self.validator = QueryValidator()
        self.service = QUAService(parser=self.parser, validator=self.validator)

    def test_empty_query_raises_validation_error(self):
        """Test that empty queries raise QueryValidationError or ValueError."""
        with self.assertRaises((QueryValidationError, ValueError)):
            understand_query("")

        with self.assertRaises((QueryValidationError, ValueError)):
            understand_query("   ")

    def test_drug_extraction(self):
        """Test extraction of drug/molecule names."""
        query = "Can Metformin and Pembrolizumab be combined for cancer?"
        result = self.service.process_query(query)
        drug_names = [m.name for m in result.molecules]

        self.assertIn("Metformin", drug_names)
        self.assertIn("Pembrolizumab", drug_names)

    def test_disease_extraction(self):
        """Test extraction of target indication/disease."""
        query = "Can Metformin treat Alzheimer's disease?"
        result = self.service.process_query(query)

        self.assertIsNotNone(result.target_indication)
        self.assertIn("Alzheimer", result.target_indication)

    def test_intent_detection(self):
        """Test detection of research intent."""
        repurposing_query = "Can Metformin be repurposed for Alzheimer's disease?"
        result1 = self.service.process_query(repurposing_query)
        self.assertEqual(result1.intent, "Drug Repurposing")

        safety_query = "What are the side effects and toxicities of Aspirin?"
        result2 = self.service.process_query(safety_query)
        self.assertEqual(result2.intent, "Safety & Toxicity")

        moa_query = "What is the mechanism of action of Atorvastatin?"
        result3 = self.service.process_query(moa_query)
        self.assertEqual(result3.intent, "Mechanism of Action")

    def test_keyword_extraction(self):
        """Test extraction of clean keywords."""
        query = "What is the efficacy of Metformin in Phase 3 trials for Type 2 Diabetes?"
        result = self.service.process_query(query)

        self.assertIn("Metformin", result.extracted_keywords)
        self.assertIn("Diabetes", result.extracted_keywords)
        # Ensure common stop words like "what", "is", "the", "of", "in" are excluded
        self.assertNotIn("what", [k.lower() for k in result.extracted_keywords])

    def test_montelukast_asthma_extraction(self):
        """Test extraction for 'What is the efficacy and safety of montelukast in treating asthma?'"""
        query = "What is the efficacy and safety of montelukast in treating asthma?"
        result = self.service.process_query(query)

        self.assertEqual(len(result.molecules), 1)
        self.assertEqual(result.molecules[0].name, "Montelukast")
        self.assertIsNotNone(result.target_indication)
        self.assertEqual(result.target_indication.lower(), "asthma")

    def test_query_without_explicit_indication(self):
        """Test extraction for query without explicit indication."""
        query = "What are the adverse effects of Montelukast?"
        result = self.service.process_query(query)

        self.assertEqual(len(result.molecules), 1)
        self.assertEqual(result.molecules[0].name, "Montelukast")
        self.assertIsNone(result.target_indication)

    def test_agents_qua_montelukast_asthma_grounding_and_params(self):
        """Test agents.qua.agent fallback and parsing produces focused indication and search params."""
        from agents.qua.agent import QueryUnderstandingAgent
        from services.gemini_service import GeminiService

        agent = QueryUnderstandingAgent(GeminiService())
        # Use fallback method directly to test deterministic logic without requiring live API key
        sq = agent._fallback_query("What is the efficacy and safety of montelukast in treating asthma?", 0.0)

        self.assertEqual(sq.grounding.primary_molecule, "Montelukast")
        self.assertTrue(sq.grounding.molecule_identified)
        self.assertEqual(sq.grounding.target_indication.lower(), "asthma")
        self.assertEqual(sq.clinicaltrials_params.get("condition", "").lower(), "asthma")
        self.assertEqual(sq.clinicaltrials_params.get("intervention"), "Montelukast")
        self.assertIn("Montelukast", sq.pubmed_query_string)
        self.assertIn("Asthma", sq.pubmed_query_string)
        self.assertNotIn("What is the efficacy", sq.pubmed_query_string)

    def test_agents_qua_no_indication_fallback(self):
        """Test agents.qua.agent fallback when no indication is present."""
        from agents.qua.agent import QueryUnderstandingAgent
        from services.gemini_service import GeminiService

        agent = QueryUnderstandingAgent(GeminiService())
        sq = agent._fallback_query("What is the mechanism of action of Montelukast?", 0.0)

        self.assertEqual(sq.grounding.primary_molecule, "Montelukast")
        self.assertEqual(sq.grounding.target_indication, "Unspecified Indication")
        self.assertEqual(sq.clinicaltrials_params.get("condition"), "")
        self.assertEqual(sq.clinicaltrials_params.get("intervention"), "Montelukast")
        self.assertIn("Montelukast", sq.pubmed_query_string)
        self.assertNotIn("What is the mechanism", sq.pubmed_query_string)


if __name__ == "__main__":
    unittest.main()
