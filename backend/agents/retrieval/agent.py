"""
Agent 2: Retrieval Agent (RA).

Executes parallel document retrieval across PubMed, ClinicalTrials.gov,
DrugBank, and Patent databases. Tracks source statuses and relevance.
"""

from __future__ import annotations

import asyncio
import time
import logging
import uuid

from models.schemas import (
    StructuredQuery, UnifiedDocument, RetrievalResult, RetrievalStats,
    DocumentSource, SourceStatus, IntentType,
)
from agents.retrieval.connectors.pubmed import PubMedConnector
from agents.retrieval.connectors.clinicaltrials import ClinicalTrialsConnector
from agents.retrieval.connectors.drugbank import DrugBankConnector
from config import settings

logger = logging.getLogger("pharmalyx.agent.retrieval")


class RetrievalAgent:
    """Agent 2: Multi-source document retrieval, normalisation, and source status tracking."""

    def __init__(self):
        self.pubmed = PubMedConnector()
        self.clinical_trials = ClinicalTrialsConnector()
        self.drugbank = DrugBankConnector()

    async def process(self, sq: StructuredQuery) -> RetrievalResult:
        start = time.time()
        logger.info("Retrieval Agent starting for molecule='%s' indication='%s'",
                    sq.grounding.primary_molecule, sq.grounding.target_indication)

        stats = RetrievalStats()
        all_docs: list[UnifiedDocument] = []

        # Run connectors concurrently with source error boundaries
        results = await asyncio.gather(
            self._fetch_pubmed_safe(sq, stats),
            self._fetch_clinical_trials_safe(sq, stats),
            self._fetch_drugbank_safe(sq, stats),
            return_exceptions=True,
        )

        for res in results:
            if isinstance(res, list):
                all_docs.extend(res)

        # Calculate relevance scores for molecule and indication
        for doc in all_docs:
            self._compute_relevance(doc, sq)

        # Deduplicate
        unique_docs = self._deduplicate(all_docs)
        stats.total_after_dedup = len(unique_docs)
        stats.retrieval_time_ms = int((time.time() - start) * 1000)

        logger.info(
            "Retrieval complete: %d docs in %dms (PubMed=%s, CT=%s, DB=%s)",
            stats.total_after_dedup,
            stats.retrieval_time_ms,
            stats.pubmed_status.value,
            stats.clinicaltrials_status.value,
            stats.drugbank_status.value,
        )

        return RetrievalResult(documents=unique_docs, stats=stats)

    async def _fetch_pubmed_safe(self, sq: StructuredQuery, stats: RetrievalStats) -> list[UnifiedDocument]:
        try:
            query = sq.pubmed_query_string
            if not query:
                mol = sq.grounding.primary_molecule if sq.grounding.molecule_identified else ""
                ind = sq.grounding.target_indication if sq.grounding.target_indication not in ("Unspecified Indication", "None", "") else ""
                if mol and ind:
                    query = f'"{mol}"[TIAB] AND "{ind}"[TIAB]'
                elif mol:
                    query = f'"{mol}"[TIAB]'
                elif ind:
                    query = f'"{ind}"[TIAB]'
                else:
                    query = "pharmacology"

            date_range = None
            if sq.temporal_filter:
                date_range = {
                    "from": str(sq.temporal_filter.from_year),
                    "to": str(sq.temporal_filter.to_year),
                }

            pmids = await self.pubmed.search(
                query, max_results=settings.MAX_PUBMED_RESULTS, date_range=date_range
            )
            if not pmids:
                stats.pubmed_status = SourceStatus.EMPTY
                return []

            raw_articles = await self.pubmed.fetch_abstracts(pmids)
            docs = [self._normalise_pubmed(a) for a in raw_articles if a.get("abstract")]

            stats.pubmed_fetched = len(docs)
            stats.pubmed_status = SourceStatus.SUCCESS if docs else SourceStatus.EMPTY
            return docs
        except Exception as e:
            logger.warning("PubMed connector failed: %s", e)
            stats.pubmed_status = SourceStatus.ERROR
            return []

    async def _fetch_clinical_trials_safe(self, sq: StructuredQuery, stats: RetrievalStats) -> list[UnifiedDocument]:
        try:
            condition = sq.clinicaltrials_params.get("condition", "")
            intervention = sq.clinicaltrials_params.get("intervention", "")

            if not condition and not intervention:
                if sq.grounding.target_indication and sq.grounding.target_indication not in ("Unspecified Indication", "None"):
                    condition = sq.grounding.target_indication
                if sq.grounding.molecule_identified:
                    intervention = sq.grounding.primary_molecule

            if condition in ("Unspecified Indication", "None"):
                condition = ""
            if intervention in ("Unspecified Molecule", "None"):
                intervention = ""

            raw_studies = await self.clinical_trials.search(
                condition=condition,
                intervention=intervention,
                max_results=settings.MAX_CLINICAL_TRIALS,
            )
            docs = [self._normalise_ct(s) for s in raw_studies]

            stats.clinicaltrials_fetched = len(docs)
            stats.clinicaltrials_status = SourceStatus.SUCCESS if docs else SourceStatus.EMPTY
            return docs
        except Exception as e:
            logger.warning("ClinicalTrials connector failed: %s", e)
            stats.clinicaltrials_status = SourceStatus.ERROR
            return []

    async def _fetch_drugbank_safe(self, sq: StructuredQuery, stats: RetrievalStats) -> list[UnifiedDocument]:
        try:
            if not sq.grounding.molecule_identified:
                stats.drugbank_status = SourceStatus.EMPTY
                return []

            profile = await self.drugbank.get_drug(sq.grounding.primary_molecule)
            if not profile:
                stats.drugbank_status = SourceStatus.UNAVAILABLE if not self.drugbank._available else SourceStatus.EMPTY
                return []

            doc = self._normalise_drugbank(profile)
            stats.drugbank_fetched = 1
            stats.drugbank_status = SourceStatus.SUCCESS
            return [doc]
        except Exception as e:
            logger.warning("DrugBank connector failed: %s", e)
            stats.drugbank_status = SourceStatus.ERROR
            return []

    def _compute_relevance(self, doc: UnifiedDocument, sq: StructuredQuery):
        """Compute keyword relevance for molecule and indication."""
        text = f"{doc.title} {doc.abstract}".lower()

        # Molecule relevance
        if sq.grounding.molecule_identified and sq.grounding.primary_molecule.lower() in text:
            doc.molecule_relevance = 1.0
        else:
            doc.molecule_relevance = 0.5 if sq.grounding.molecule_identified else 0.0

        # Indication relevance
        target_ind = sq.grounding.target_indication.lower()
        if target_ind and target_ind != "unspecified indication" and target_ind in text:
            doc.indication_relevance = 1.0
        else:
            doc.indication_relevance = 0.5

    # -------------------------------------------------------------------------
    # Normalisers
    # -------------------------------------------------------------------------

    def _normalise_pubmed(self, article: dict) -> UnifiedDocument:
        return UnifiedDocument(
            doc_id=str(uuid.uuid4()),
            source=DocumentSource.PUBMED,
            pmid=article.get("pmid"),
            doi=article.get("doi"),
            title=article.get("title", ""),
            abstract=article.get("abstract", ""),
            authors=article.get("authors", []),
            journal=article.get("journal", ""),
            publication_year=article.get("publication_year"),
            mesh_terms=article.get("mesh_terms", []),
            url=article.get("url", ""),
            is_simulated=False,
            retrieval_method="api_keyword",
        )

    def _normalise_ct(self, study: dict) -> UnifiedDocument:
        return UnifiedDocument(
            doc_id=str(uuid.uuid4()),
            source=DocumentSource.CLINICALTRIALS,
            nct_id=study.get("nct_id"),
            title=study.get("title", ""),
            abstract=study.get("abstract", ""),
            full_text=study.get("full_text"),
            authors=study.get("authors", []),
            journal=f"ClinicalTrials.gov ({study.get('phase', 'N/A')})",
            publication_year=study.get("publication_year"),
            study_type_raw=study.get("study_type", ""),
            url=study.get("url", ""),
            is_simulated=False,
            retrieval_method="api_keyword",
        )

    def _normalise_drugbank(self, profile: dict) -> UnifiedDocument:
        abstract = profile.get("abstract", "")
        if profile.get("indication"):
            abstract += f"\n\nIndication: {profile['indication']}"
        if profile.get("mechanism_of_action"):
            abstract += f"\n\nMechanism: {profile['mechanism_of_action']}"

        return UnifiedDocument(
            doc_id=str(uuid.uuid4()),
            source=DocumentSource.DRUGBANK,
            drugbank_id=profile.get("drugbank_id"),
            title=profile.get("title", ""),
            abstract=abstract,
            authors=[],
            journal="DrugBank",
            url=profile.get("url", ""),
            is_simulated=False,
            retrieval_method="api_keyword",
        )

    def _deduplicate(self, docs: list[UnifiedDocument]) -> list[UnifiedDocument]:
        """Remove duplicate documents based on PMID, NCT ID, or title."""
        seen_ids: set[str] = set()
        seen_titles: set[str] = set()
        unique: list[UnifiedDocument] = []

        for doc in docs:
            key = doc.pmid or doc.nct_id or doc.drugbank_id
            if key and key in seen_ids:
                continue
            if key:
                seen_ids.add(key)

            title_norm = doc.title.lower().strip()
            if title_norm and title_norm in seen_titles:
                continue
            if title_norm:
                seen_titles.add(title_norm)

            unique.append(doc)

        return unique
