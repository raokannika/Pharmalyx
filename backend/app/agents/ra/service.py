"""
Service layer for Retrieval Agent (RA).
Coordinates multiple retrieval clients, merges records, deduplicates, and constructs RetrievedEvidenceSet.
"""

import concurrent.futures
import logging
import time
from typing import List, Optional

from app.agents.ra.clinical_trials_client import ClinicalTrialsClient
from app.agents.ra.drugbank_client import DrugBankClient
from app.agents.ra.pubmed_client import PubMedClient
from app.agents.ra.utils import deduplicate_evidence
from app.models.evidence import EvidenceRecord, RetrievedEvidenceSet
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)


class RetrievalService:
    """Business logic service for concurrent evidence retrieval across multiple data sources."""

    def __init__(
        self,
        pubmed_client: Optional[PubMedClient] = None,
        clinical_trials_client: Optional[ClinicalTrialsClient] = None,
        drugbank_client: Optional[DrugBankClient] = None,
    ):
        self.pubmed_client = pubmed_client or PubMedClient()
        self.clinical_trials_client = clinical_trials_client or ClinicalTrialsClient()
        self.drugbank_client = drugbank_client or DrugBankClient()

    def _search_pubmed_safe(self, structured_query: StructuredQuery) -> List[EvidenceRecord]:
        t0 = time.perf_counter()
        try:
            records = self.pubmed_client.search(structured_query)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.info("PubMed retrieval returned %d records in %.1fms", len(records), elapsed_ms)
            return records
        except Exception as e:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.error("Error querying PubMed after %.1fms: %s", elapsed_ms, e)
            return []

    def _search_clinical_trials_safe(self, structured_query: StructuredQuery) -> List[EvidenceRecord]:
        t0 = time.perf_counter()
        try:
            records = self.clinical_trials_client.search(structured_query)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.info("ClinicalTrials retrieval returned %d records in %.1fms", len(records), elapsed_ms)
            return records
        except Exception as e:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.error("Error querying ClinicalTrials.gov after %.1fms: %s", elapsed_ms, e)
            return []

    def _search_drugbank_safe(self, structured_query: StructuredQuery) -> List[EvidenceRecord]:
        t0 = time.perf_counter()
        try:
            records = self.drugbank_client.search(structured_query)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.info("DrugBank retrieval returned %d records in %.1fms", len(records), elapsed_ms)
            return records
        except Exception as e:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            logger.error("Error querying DrugBank after %.1fms: %s", elapsed_ms, e)
            return []

    def retrieve(self, structured_query: StructuredQuery) -> RetrievedEvidenceSet:
        """Execute concurrent retrieval workflow across all sources and return deduplicated evidence set.

        Args:
            structured_query: StructuredQuery instance.

        Returns:
            RetrievedEvidenceSet Pydantic model.
        """
        start_time = time.perf_counter()
        logger.info(f"RetrievalService processing query ID: {structured_query.query_id} (concurrent)")

        # Execute all connectors concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            future_pm = executor.submit(self._search_pubmed_safe, structured_query)
            future_ct = executor.submit(self._search_clinical_trials_safe, structured_query)
            future_db = executor.submit(self._search_drugbank_safe, structured_query)

            pubmed_records = future_pm.result()
            ct_records = future_ct.result()
            db_records = future_db.result()

        all_records: List[EvidenceRecord] = []
        all_records.extend(pubmed_records)
        all_records.extend(ct_records)
        all_records.extend(db_records)

        # Deduplicate evidence records
        deduped_records = deduplicate_evidence(all_records)

        total_elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Build RetrievedEvidenceSet
        evidence_set = RetrievedEvidenceSet(
            query_id=structured_query.query_id,
            records=deduped_records,
            total_retrieved=len(deduped_records),
        )

        logger.info(
            f"Retrieval completed for query ID {structured_query.query_id}: "
            f"{len(deduped_records)} records retrieved in {total_elapsed_ms:.1f}ms (PubMed={len(pubmed_records)}, CT={len(ct_records)}, DB={len(db_records)})."
        )
        return evidence_set
