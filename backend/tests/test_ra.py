import unittest
from app.agents.ra import (
    ClinicalTrialsClient,
    DrugBankClient,
    PubMedClient,
    RetrievalAgent,
    RetrievalService,
    retrieve_evidence,
)
from app.agents.ra.utils import deduplicate_evidence, normalize_title
from app.models.common import MoleculeEntity, SourceType
from app.models.evidence import EvidenceRecord, RetrievedEvidenceSet
from app.models.query import StructuredQuery


class TestRetrievalAgent(unittest.TestCase):

    def setUp(self):
        self.sample_query = StructuredQuery(
            original_query="Can Metformin be repurposed for Alzheimer's disease?",
            intent="Drug Repurposing",
            molecules=[MoleculeEntity(name="Metformin")],
            target_indication="Alzheimer's Disease",
            extracted_keywords=["Metformin", "Alzheimer", "Repurposing"],
        )

    def test_pubmed_client(self):
        """Test PubMedClient returns valid EvidenceRecord items."""
        client = PubMedClient()
        records = client.search(self.sample_query)
        self.assertGreaterEqual(len(records), 1)
        self.assertEqual(records[0].source, SourceType.PUBMED)
        self.assertTrue(records[0].identifier.startswith("PMID:"))

    def test_clinical_trials_client(self):
        """Test ClinicalTrialsClient returns valid EvidenceRecord items."""
        client = ClinicalTrialsClient()
        records = client.search(self.sample_query)
        self.assertGreaterEqual(len(records), 1)
        self.assertEqual(records[0].source, SourceType.CLINICAL_TRIALS)
        self.assertTrue(records[0].identifier.startswith("NCT"))

    def test_drugbank_client(self):
        """Test DrugBankClient returns valid EvidenceRecord items."""
        client = DrugBankClient()
        records = client.search(self.sample_query)
        self.assertGreaterEqual(len(records), 1)
        self.assertEqual(records[0].source, SourceType.DRUGBANK)
        self.assertTrue(records[0].identifier.startswith("DB"))

    def test_retrieval_service_multiple_sources(self):
        """Test RetrievalService aggregates evidence from all clients."""
        service = RetrievalService()
        result = service.retrieve(self.sample_query)

        self.assertIsInstance(result, RetrievedEvidenceSet)
        self.assertEqual(result.query_id, self.sample_query.query_id)
        self.assertGreater(result.total_retrieved, 0)
        self.assertEqual(len(result.records), result.total_retrieved)

        sources = {r.source for r in result.records}
        self.assertIn(SourceType.PUBMED, sources)
        self.assertIn(SourceType.CLINICAL_TRIALS, sources)
        self.assertIn(SourceType.DRUGBANK, sources)

    def test_retrieval_agent_facade(self):
        """Test RetrievalAgent and retrieve_evidence entry points."""
        agent = RetrievalAgent()
        result1 = agent.retrieve(self.sample_query)
        self.assertIsInstance(result1, RetrievedEvidenceSet)

        result2 = retrieve_evidence(self.sample_query)
        self.assertIsInstance(result2, RetrievedEvidenceSet)

    def test_duplicate_removal_by_identifier(self):
        """Test deduplication removes items with identical identifiers."""
        r1 = EvidenceRecord(title="Study A", source=SourceType.PUBMED, identifier="PMID:1001")
        r2 = EvidenceRecord(title="Study B", source=SourceType.PUBMED, identifier="PMID:1001")
        r3 = EvidenceRecord(title="Study C", source=SourceType.PUBMED, identifier="PMID:1002")

        deduped = deduplicate_evidence([r1, r2, r3])
        self.assertEqual(len(deduped), 2)
        self.assertEqual(deduped[0].identifier, "PMID:1001")
        self.assertEqual(deduped[1].identifier, "PMID:1002")

    def test_duplicate_removal_by_title(self):
        """Test deduplication removes items with identical normalized titles."""
        r1 = EvidenceRecord(title="Metformin in Alzheimer's", source=SourceType.PUBMED, identifier="PMID:1001")
        r2 = EvidenceRecord(title="metformin in alzheimer's!", source=SourceType.PUBMED, identifier="PMID:1002")

        deduped = deduplicate_evidence([r1, r2])
        self.assertEqual(len(deduped), 1)

    def test_normalize_title_utility(self):
        """Test normalize_title cleans special chars and casing."""
        title = "Metformin & Alzheimer's: A Review!!!"
        self.assertEqual(normalize_title(title), "metformin alzheimers a review")

    def test_empty_search_query(self):
        """Test retrieval handling when StructuredQuery has no extracted entities."""
        empty_query = StructuredQuery(original_query="General search query")
        service = RetrievalService()
        result = service.retrieve(empty_query)

        self.assertIsInstance(result, RetrievedEvidenceSet)
        self.assertGreaterEqual(result.total_retrieved, 1)

    def test_evidence_record_validation(self):
        """Test that returned EvidenceRecord objects satisfy Pydantic schema rules."""
        service = RetrievalService()
        result = service.retrieve(self.sample_query)
        for record in result.records:
            self.assertTrue(len(record.title) > 0)
            self.assertIsNotNone(record.identifier)
            if record.citation_count is not None:
                self.assertGreaterEqual(record.citation_count, 0)


if __name__ == "__main__":
    unittest.main()
