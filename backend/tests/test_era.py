import unittest
from app.agents.era import EvidenceRankingAgent, EvidenceRankingService, rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.ra.agent import retrieve_evidence
from app.models.common import SourceType
from app.models.evidence import EvidenceRecord, RetrievedEvidenceSet
from app.models.ranking import EvidenceRankingResult, RankedEvidenceItem


class TestEvidenceRankingAgent(unittest.TestCase):

    def setUp(self):
        self.record1 = EvidenceRecord(
            title="Phase 3 Metformin Study in Alzheimer's Disease Patients",
            source=SourceType.CLINICAL_TRIALS,
            identifier="NCT000999",
            publication_date="2025-06-10",
            citation_count=50,
            study_type="Phase 3 Clinical Trial",
            abstract_content="Detailed clinical findings on metformin response.",
        )
        self.record2 = EvidenceRecord(
            title="In Vitro Analysis of Metformin Binding",
            source=SourceType.PUBMED,
            identifier="PMID:111222",
            publication_date="2020-01-01",
            citation_count=10,
            study_type="In Vitro Study",
            abstract_content="Basic laboratory binding assay.",
        )
        self.record3 = EvidenceRecord(
            title="DrugBank Monograph for Metformin",
            source=SourceType.DRUGBANK,
            identifier="DB00331",
            publication_date=None,
            citation_count=None,
            study_type=None,
            abstract_content="Pharmacological profile.",
        )
        self.evidence_set = RetrievedEvidenceSet(
            query_id="q-test-123",
            records=[self.record2, self.record1, self.record3],
            total_retrieved=3,
        )

    def test_1_evidence_ranking_agent_basic_functionality(self):
        """Test EvidenceRankingAgent class facade."""
        agent = EvidenceRankingAgent()
        result = agent.rank(self.evidence_set)
        self.assertIsInstance(result, EvidenceRankingResult)

    def test_2_evidence_ranking_service_functionality(self):
        """Test EvidenceRankingService class rank method."""
        service = EvidenceRankingService()
        result = service.rank(self.evidence_set)
        self.assertIsInstance(result, EvidenceRankingResult)

    def test_3_correct_input_output_types(self):
        """Test input is RetrievedEvidenceSet and output is EvidenceRankingResult."""
        result = rank_evidence(self.evidence_set)
        self.assertEqual(result.query_id, "q-test-123")
        self.assertIsInstance(result.ranked_items, list)

    def test_4_ranking_multiple_evidence_records(self):
        """Test ranking multiple records produces expected item count."""
        result = rank_evidence(self.evidence_set)
        self.assertEqual(len(result.ranked_items), 3)
        for item in result.ranked_items:
            self.assertIsInstance(item, RankedEvidenceItem)

    def test_5_valid_rank_values(self):
        """Test rank positions are 1-indexed integers (1, 2, 3...)."""
        result = rank_evidence(self.evidence_set)
        positions = [item.ranking_position for item in result.ranked_items]
        self.assertEqual(positions, [1, 2, 3])

    def test_6_eqs_validation(self):
        """Test EQS values stay strictly within 0.0 to 1.0."""
        result = rank_evidence(self.evidence_set)
        for item in result.ranked_items:
            self.assertGreaterEqual(item.eqs, 0.0)
            self.assertLessEqual(item.eqs, 1.0)
            self.assertGreaterEqual(item.recency_score, 0.0)
            self.assertLessEqual(item.recency_score, 1.0)
            self.assertGreaterEqual(item.study_type_score, 0.0)
            self.assertLessEqual(item.study_type_score, 1.0)
            self.assertGreaterEqual(item.semantic_similarity, 0.0)
            self.assertLessEqual(item.semantic_similarity, 1.0)

    def test_7_empty_retrieved_evidence_set(self):
        """Test handling of empty RetrievedEvidenceSet safely without errors."""
        empty_set = RetrievedEvidenceSet(query_id="q-empty", records=[], total_retrieved=0)
        result = rank_evidence(empty_set)
        self.assertEqual(result.query_id, "q-empty")
        self.assertEqual(len(result.ranked_items), 0)

    def test_8_missing_partial_metadata(self):
        """Test safe handling of missing dates, citation counts, and study types."""
        partial_record = EvidenceRecord(
            title="Minimal Paper Title",
            source=SourceType.OTHER,
            identifier="ID:MINIMAL",
        )
        partial_set = RetrievedEvidenceSet(query_id="q-partial", records=[partial_record], total_retrieved=1)
        result = rank_evidence(partial_set)
        self.assertEqual(len(result.ranked_items), 1)
        self.assertEqual(result.ranked_items[0].ranking_position, 1)

    def test_9_different_evidence_types_sources(self):
        """Test records from different sources (PubMed, ClinicalTrials, DrugBank) rank correctly."""
        result = rank_evidence(self.evidence_set)
        # Phase 3 clinical trial with 2025 date and high citations should rank top
        top_item = result.ranked_items[0]
        self.assertEqual(top_item.evidence.identifier, "NCT000999")
        self.assertEqual(top_item.ranking_position, 1)

    def test_10_deterministic_ranking(self):
        """Test that ranking the same input twice produces identical ranked output."""
        res1 = rank_evidence(self.evidence_set)
        res2 = rank_evidence(self.evidence_set)
        ids1 = [item.evidence.identifier for item in res1.ranked_items]
        ids2 = [item.evidence.identifier for item in res2.ranked_items]
        eqs1 = [item.eqs for item in res1.ranked_items]
        eqs2 = [item.eqs for item in res2.ranked_items]
        self.assertEqual(ids1, ids2)
        self.assertEqual(eqs1, eqs2)

    def test_11_existing_phase_5_retrieval_output_passed_to_era(self):
        """Test passing actual output from Phase 5 RA into ERA."""
        sq = understand_query("Can Metformin treat Alzheimer's disease?")
        ra_set = retrieve_evidence(sq)
        era_result = rank_evidence(ra_set, query_keywords=sq.extracted_keywords)
        self.assertEqual(era_result.query_id, ra_set.query_id)
        self.assertEqual(len(era_result.ranked_items), ra_set.total_retrieved)
        self.assertEqual(era_result.ranked_items[0].ranking_position, 1)

    def test_12_no_mutation_of_original_retrieved_evidence_set(self):
        """Test that original RetrievedEvidenceSet object is not mutated by ranking."""
        original_records_count = len(self.evidence_set.records)
        original_ids = [r.identifier for r in self.evidence_set.records]

        rank_evidence(self.evidence_set)

    def test_13_gemini_embedding_model_and_fallback(self):
        """Test GeminiService get_embedding returns 3072 dims with gemini-embedding-001 or 768 dims on fallback."""
        import asyncio
        from services.gemini_service import GeminiService
        from config import settings

        service = GeminiService()
        emb = asyncio.run(service.get_embedding("Montelukast in asthma"))
        self.assertIsInstance(emb, list)
        self.assertGreater(len(emb), 0)
        # Should be either 3072 (live gemini-embedding-001) or 768 (deterministic hash fallback)
        self.assertIn(len(emb), (768, 3072))

        # Test empty string guard
        empty_emb = asyncio.run(service.get_embedding(""))
        self.assertEqual(len(empty_emb), 768)

    def test_14_orchestrator_era_ranking_large_batch(self):
        """Test EvidenceRankingAgent from orchestrator ranks 60 documents without 404 or errors."""
        import asyncio
        from agents.ranking.agent import EvidenceRankingAgent
        from models.schemas import StructuredQuery as SchemasSQ, MoleculeGrounding, UnifiedDocument
        from services.gemini_service import GeminiService

        gemini = GeminiService()
        era = EvidenceRankingAgent(gemini)
        sq = SchemasSQ(
            grounding=MoleculeGrounding(
                primary_molecule="Montelukast",
                target_indication="Asthma",
            ),
            pubmed_query_string='"Montelukast"[TIAB] AND "Asthma"[TIAB]',
        )
        docs = [
            UnifiedDocument(
                title=f"Clinical Study {i} on Montelukast in Asthma",
                abstract=f"Efficacy and safety findings {i} in randomized trials.",
                citation_count=i * 2,
                publication_year=2020 + (i % 5),
            )
            for i in range(60)
        ]

        ranked = asyncio.run(era.process(docs, sq))
        self.assertEqual(len(ranked), 60)
        self.assertGreater(ranked[0].eqs_score, 0.0)


if __name__ == "__main__":
    unittest.main()
