"""
Service layer for Retrieval Agent (RA).
Coordinates multiple retrieval clients, merges records, deduplicates, and constructs RetrievedEvidenceSet.
"""

import logging
from typing import List, Optional

from app.agents.ra.clinical_trials_client import ClinicalTrialsClient
from app.agents.ra.drugbank_client import DrugBankClient
from app.agents.ra.pubmed_client import PubMedClient
from app.agents.ra.utils import deduplicate_evidence
from app.models.evidence import EvidenceRecord, RetrievedEvidenceSet
from app.models.query import StructuredQuery

logger = logging.getLogger(__name__)


class RetrievalService:
    """Business logic service for evidence retrieval across multiple data sources."""

    def __init__(
        self,
        pubmed_client: Optional[PubMedClient] = None,
        clinical_trials_client: Optional[ClinicalTrialsClient] = None,
        drugbank_client: Optional[DrugBankClient] = None,
    ):
        self.pubmed_client = pubmed_client or PubMedClient()
        self.clinical_trials_client = clinical_trials_client or ClinicalTrialsClient()
        self.drugbank_client = drugbank_client or DrugBankClient()

    def retrieve(self, structured_query: StructuredQuery) -> RetrievedEvidenceSet:
        """Execute retrieval workflow across all sources and return deduplicated evidence set.

        Args:
            structured_query: StructuredQuery instance.

        Returns:
            RetrievedEvidenceSet Pydantic model.
        """
        logger.info(f"RetrievalService processing query ID: {structured_query.query_id}")

        all_records: List[EvidenceRecord] = []

        # 1. Query PubMed
        try:
            pubmed_records = self.pubmed_client.search(structured_query)
            all_records.extend(pubmed_records)
        except Exception as e:
            logger.error(f"Error querying PubMed: {e}")

        # 2. Query ClinicalTrials.gov
        try:
            ct_records = self.clinical_trials_client.search(structured_query)
            all_records.extend(ct_records)
        except Exception as e:
            logger.error(f"Error querying ClinicalTrials.gov: {e}")

        # 3. Query DrugBank
        try:
            db_records = self.drugbank_client.search(structured_query)
            all_records.extend(db_records)
        except Exception as e:
            logger.error(f"Error querying DrugBank: {e}")

        # 4. Deduplicate evidence records
        deduped_records = deduplicate_evidence(all_records)

        # 5. Build RetrievedEvidenceSet
        evidence_set = RetrievedEvidenceSet(
            query_id=structured_query.query_id,
            records=deduped_records,
            total_retrieved=len(deduped_records),
        )

        logger.info(
            f"Retrieval completed for query ID {structured_query.query_id}: "
            f"{len(deduped_records)} records retrieved."
        )
        return evidence_set
