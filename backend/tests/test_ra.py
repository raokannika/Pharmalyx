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

    def test_montelukast_asthma_clinicaltrials_and_pubmed_construction(self):
        """Test ClinicalTrials and PubMed clients construct focused search terms for Montelukast + Asthma."""
        from unittest.mock import patch, MagicMock
        montelukast_query = StructuredQuery(
            original_query="What is the efficacy and safety of montelukast in treating asthma?",
            intent="Efficacy & Clinical Outcome",
            molecules=[MoleculeEntity(name="Montelukast")],
            target_indication="Asthma",
            extracted_keywords=["Montelukast", "Asthma", "Efficacy", "Safety"],
        )

        # 1. Verify ClinicalTrials client params
        ct_client = ClinicalTrialsClient()
        with patch("httpx.Client.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"studies": []}
            mock_get.return_value = mock_response

            ct_client.search(montelukast_query)
            mock_get.assert_called_once()
            called_params = mock_get.call_args[1].get("params", {})
            self.assertEqual(called_params.get("query.cond"), "Asthma")
            self.assertEqual(called_params.get("query.intr"), "Montelukast")

        # 2. Verify PubMed client params
        pm_client = PubMedClient()
        with patch("httpx.Client.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"esearchresult": {"idlist": []}}
            mock_get.return_value = mock_response

            pm_client.search(montelukast_query)
            mock_get.assert_called_once()
            called_term = mock_get.call_args[1].get("params", {}).get("term", "")
            self.assertEqual(called_term, "Montelukast AND Asthma")

    def test_retrieval_without_indication_safe_construction(self):
        """Test ClinicalTrials and PubMed query construction when no indication is specified."""
        from unittest.mock import patch, MagicMock
        no_ind_query = StructuredQuery(
            original_query="What is the pharmacology of Montelukast?",
            intent="General Pharmaceutical Research",
            molecules=[MoleculeEntity(name="Montelukast")],
            target_indication=None,
            extracted_keywords=["Montelukast", "Pharmacology"],
        )

        # 1. Verify ClinicalTrials does not send full sentence as condition
        ct_client = ClinicalTrialsClient()
        with patch("httpx.Client.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"studies": []}
            mock_get.return_value = mock_response

            ct_client.search(no_ind_query)
            mock_get.assert_called_once()
            called_params = mock_get.call_args[1].get("params", {})
            self.assertNotIn("query.cond", called_params)
            self.assertEqual(called_params.get("query.intr"), "Montelukast")

        # 2. Verify PubMed searches by drug only, without conversational noise
        pm_client = PubMedClient()
        with patch("httpx.Client.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"esearchresult": {"idlist": []}}
            mock_get.return_value = mock_response

            pm_client.search(no_ind_query)
            mock_get.assert_called_once()
            called_term = mock_get.call_args[1].get("params", {}).get("term", "")
            self.assertEqual(called_term, "Montelukast")

    def test_orchestrator_retrieval_agent_queries(self):
        """Test agents.retrieval.agent RetrievalAgent focused query dispatch."""
        import asyncio
        from unittest.mock import AsyncMock, patch
        from agents.retrieval.agent import RetrievalAgent
        from models.schemas import StructuredQuery as SchemasSQ, MoleculeGrounding

        ra_agent = RetrievalAgent()
        sq = SchemasSQ(
            grounding=MoleculeGrounding(
                primary_molecule="Montelukast",
                molecule_identified=True,
                target_indication="Asthma",
            ),
            pubmed_query_string='"Montelukast"[TIAB] AND "Asthma"[TIAB]',
            clinicaltrials_params={"condition": "Asthma", "intervention": "Montelukast"},
        )

        with patch.object(ra_agent.pubmed, "search", new_callable=AsyncMock) as mock_pm_search, \
             patch.object(ra_agent.clinical_trials, "search", new_callable=AsyncMock) as mock_ct_search, \
             patch.object(ra_agent.drugbank, "get_drug", new_callable=AsyncMock) as mock_db:

            mock_pm_search.return_value = []
            mock_ct_search.return_value = []
            mock_db.return_value = None

            asyncio.run(ra_agent.process(sq))

            self.assertGreaterEqual(mock_pm_search.call_count, 1)
            pm_query = mock_pm_search.call_args_list[0][0][0]
            self.assertIn("Montelukast", pm_query)
            self.assertIn("Asthma", pm_query)

            mock_ct_search.assert_called_once()
            ct_kw = mock_ct_search.call_args[1]
            self.assertEqual(ct_kw.get("condition"), "Asthma")
            self.assertEqual(ct_kw.get("intervention"), "Montelukast")

    def test_concurrent_retrieval_success(self):
        """Test concurrent retrieval succeeds when all connectors respond."""
        from unittest.mock import MagicMock
        mock_pm = MagicMock()
        mock_pm.search.return_value = [EvidenceRecord(title="PM 1", source=SourceType.PUBMED, identifier="PMID:1")]
        mock_ct = MagicMock()
        mock_ct.search.return_value = [EvidenceRecord(title="CT 1", source=SourceType.CLINICAL_TRIALS, identifier="NCT001")]
        mock_db = MagicMock()
        mock_db.search.return_value = [EvidenceRecord(title="DB 1", source=SourceType.DRUGBANK, identifier="DB001")]

        service = RetrievalService(pubmed_client=mock_pm, clinical_trials_client=mock_ct, drugbank_client=mock_db)
        result = service.retrieve(self.sample_query)

        self.assertIsInstance(result, RetrievedEvidenceSet)
        self.assertEqual(result.total_retrieved, 3)
        identifiers = [r.identifier for r in result.records]
        self.assertIn("PMID:1", identifiers)
        self.assertIn("NCT001", identifiers)
        self.assertIn("DB001", identifiers)

    def test_connector_failure_resilience_pubmed_down(self):
        """Test that failure in PubMed does not crash retrieval and returns ClinicalTrials & DrugBank records."""
        from unittest.mock import MagicMock
        mock_pm = MagicMock()
        mock_pm.search.side_effect = RuntimeError("NCBI E-Utilities 503 Server Error")
        mock_ct = MagicMock()
        mock_ct.search.return_value = [EvidenceRecord(title="CT 1", source=SourceType.CLINICAL_TRIALS, identifier="NCT001")]
        mock_db = MagicMock()
        mock_db.search.return_value = [EvidenceRecord(title="DB 1", source=SourceType.DRUGBANK, identifier="DB001")]

        service = RetrievalService(pubmed_client=mock_pm, clinical_trials_client=mock_ct, drugbank_client=mock_db)
        result = service.retrieve(self.sample_query)

        self.assertIsInstance(result, RetrievedEvidenceSet)
        self.assertEqual(result.total_retrieved, 2)
        identifiers = [r.identifier for r in result.records]
        self.assertIn("NCT001", identifiers)
        self.assertIn("DB001", identifiers)

    def test_connector_failure_resilience_clinicaltrials_down(self):
        """Test that failure in ClinicalTrials does not crash retrieval and returns PubMed & DrugBank records."""
        from unittest.mock import MagicMock
        mock_pm = MagicMock()
        mock_pm.search.return_value = [EvidenceRecord(title="PM 1", source=SourceType.PUBMED, identifier="PMID:1")]
        mock_ct = MagicMock()
        mock_ct.search.side_effect = TimeoutError("ClinicalTrials.gov connection timeout")
        mock_db = MagicMock()
        mock_db.search.return_value = [EvidenceRecord(title="DB 1", source=SourceType.DRUGBANK, identifier="DB001")]

        service = RetrievalService(pubmed_client=mock_pm, clinical_trials_client=mock_ct, drugbank_client=mock_db)
        result = service.retrieve(self.sample_query)

        self.assertIsInstance(result, RetrievedEvidenceSet)
        self.assertEqual(result.total_retrieved, 2)
        identifiers = [r.identifier for r in result.records]
        self.assertIn("PMID:1", identifiers)
        self.assertIn("DB001", identifiers)

    def test_empty_connector_results_resilience(self):
        """Test that empty results from all connectors return an empty evidence set gracefully."""
        from unittest.mock import MagicMock
        mock_pm = MagicMock()
        mock_pm.search.return_value = []
        mock_ct = MagicMock()
        mock_ct.search.return_value = []
        mock_db = MagicMock()
        mock_db.search.return_value = []

        service = RetrievalService(pubmed_client=mock_pm, clinical_trials_client=mock_ct, drugbank_client=mock_db)
        result = service.retrieve(self.sample_query)

        self.assertIsInstance(result, RetrievedEvidenceSet)
        self.assertEqual(result.total_retrieved, 0)
        self.assertEqual(len(result.records), 0)


if __name__ == "__main__":
    unittest.main()
