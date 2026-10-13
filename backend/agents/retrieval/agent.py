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
            date_range = None
            if sq.temporal_filter:
                date_range = {
                    "from": str(sq.temporal_filter.from_year),
                    "to": str(sq.temporal_filter.to_year),
                }

            ind = sq.grounding.target_indication if sq.grounding.target_indication not in ("Unspecified Indication", "None", "") else ""

            if sq.comparison_mode and sq.comparison_entities:
                # Multi-arm comparison retrieval: Primary molecule, comparison entities, and head-to-head co-occurrence
                queries = []
                mol = sq.grounding.primary_molecule if sq.grounding.molecule_identified else ""

                # Co-occurrence arm
                for comp in sq.comparison_entities:
                    if mol and comp:
                        if ind:
                            queries.append(f'"{mol}"[TIAB] AND "{comp}"[TIAB] AND "{ind}"[TIAB]')
                        else:
                            queries.append(f'"{mol}"[TIAB] AND "{comp}"[TIAB]')

                # Primary molecule arm
                if mol:
                    if ind:
                        queries.append(f'"{mol}"[TIAB] AND "{ind}"[TIAB]')
                    else:
                        queries.append(f'"{mol}"[TIAB]')

                # Comparison entities arms
                for comp in sq.comparison_entities:
                    if comp:
                        if ind:
                            queries.append(f'"{comp}"[TIAB] AND "{ind}"[TIAB]')
                        else:
                            queries.append(f'"{comp}"[TIAB]')

                # Fetch PMIDs concurrently for all arms
                per_query_limit = max(5, settings.MAX_PUBMED_RESULTS // max(1, len(queries)))
                search_tasks = [
                    self.pubmed.search(q, max_results=per_query_limit, date_range=date_range)
                    for q in queries
                ]
                search_results = await asyncio.gather(*search_tasks, return_exceptions=True)

                all_pmids: list[str] = []
                seen_pmids: set[str] = set()
                for res in search_results:
                    if isinstance(res, list):
                        for pmid in res:
                            if pmid not in seen_pmids:
                                seen_pmids.add(pmid)
                                all_pmids.append(pmid)

                # Cap total PMIDs to settings.MAX_PUBMED_RESULTS
                pmids = all_pmids[:settings.MAX_PUBMED_RESULTS]
            else:
                query = sq.pubmed_query_string
                if not query:
                    mol = sq.grounding.primary_molecule if sq.grounding.molecule_identified else ""
                    if mol and ind:
                        query = f'"{mol}"[TIAB] AND "{ind}"[TIAB]'
                    elif mol:
                        query = f'"{mol}"[TIAB]'
                    elif ind:
                        query = f'"{ind}"[TIAB]'
                    else:
                        query = "pharmacology"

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

            if sq.comparison_mode and sq.comparison_entities:
                interventions = []
                if intervention:
                    interventions.append(intervention)
                for comp in sq.comparison_entities:
                    if comp and comp not in interventions:
                        interventions.append(comp)

                per_limit = max(3, settings.MAX_CLINICAL_TRIALS // max(1, len(interventions)))
                ct_tasks = [
                    self.clinical_trials.search(
                        condition=condition,
                        intervention=itv,
                        max_results=per_limit,
                    )
                    for itv in interventions
                ]
                ct_results = await asyncio.gather(*ct_tasks, return_exceptions=True)
                raw_studies = []
                seen_ncts = set()
                for res in ct_results:
                    if isinstance(res, list):
                        for s in res:
                            nct = s.get("nct_id")
                            if nct and nct not in seen_ncts:
                                seen_ncts.add(nct)
                                raw_studies.append(s)
                            elif not nct:
                                raw_studies.append(s)
            else:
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

            molecules = [sq.grounding.primary_molecule]
            if sq.comparison_mode and sq.comparison_entities:
                for c in sq.comparison_entities:
                    if c and c not in molecules:
                        molecules.append(c)

            docs = []
            for mol in molecules:
                profile = await self.drugbank.get_drug(mol)
                if profile:
                    docs.append(self._normalise_drugbank(profile))

            if not docs:
                stats.drugbank_status = SourceStatus.UNAVAILABLE if not self.drugbank._available else SourceStatus.EMPTY
                return []

            stats.drugbank_fetched = len(docs)
            stats.drugbank_status = SourceStatus.SUCCESS
            return docs
        except Exception as e:
            logger.warning("DrugBank connector failed: %s", e)
            stats.drugbank_status = SourceStatus.ERROR
            return []

    def _compute_relevance(self, doc: UnifiedDocument, sq: StructuredQuery):
        """
        Compute granular molecule and indication relevance and assign explicit evidence tiers:
        - Tier 1: Direct Primary Evidence (molecule is primary intervention in target indication)
        - Tier 2: Active Comparator / Combination (head-to-head or combination in target indication)
        - Tier 3: Background / Concomitant Treatment (molecule is baseline / concomitant therapy)
        - Tier 4: Indirect / Indication-Only Evidence or Off-Target Evidence
        - Tier 5: Low / Distant Relevance
        """
        title_lower = (doc.title or "").lower()
        abstract_lower = (doc.abstract or "").lower()
        full_text_lower = f"{title_lower} {abstract_lower}"
        mesh_lower = [m.lower() for m in doc.mesh_terms] if doc.mesh_terms else []

        # If no specific molecule identified in query, score purely by indication
        if not sq.grounding.molecule_identified:
            target_ind = (sq.grounding.target_indication or "").lower()
            if target_ind and target_ind != "unspecified indication" and (target_ind in full_text_lower or any(target_ind in m for m in mesh_lower)):
                doc.relevance_tier = 1
                doc.relevance_label = "Indication Overview Evidence"
                doc.query_relevance_score = 1.0
                doc.molecule_relevance = 1.0
                doc.indication_relevance = 1.0
            else:
                doc.relevance_tier = 1
                doc.relevance_label = "General Evidence"
                doc.query_relevance_score = 1.0
                doc.molecule_relevance = 1.0
                doc.indication_relevance = 1.0
            return

        # Target molecules to search for (including comparison entities if in comparison mode)
        primary_mol = sq.grounding.primary_molecule.lower().strip()
        target_molecules = [primary_mol]
        if sq.comparison_mode and sq.comparison_entities:
            for ce in sq.comparison_entities:
                if ce.lower().strip():
                    target_molecules.append(ce.lower().strip())

        # Expanded synonym terms if available
        expanded_mol_terms = []
        for term, syns in sq.expanded_terms.items():
            if any(tm in term.lower() for tm in target_molecules):
                expanded_mol_terms.extend([s.lower() for s in syns])

        all_mol_terms = list(set(target_molecules + expanded_mol_terms))

        # Check molecule occurrence locations
        mol_in_title = any(m in title_lower for m in all_mol_terms)
        mol_in_mesh = any(any(m in mesh_term for m in all_mol_terms) for mesh_term in mesh_lower)
        mol_in_abstract = any(m in abstract_lower for m in all_mol_terms)
        mol_present = mol_in_title or mol_in_mesh or mol_in_abstract

        # Target indication matching
        target_ind = (sq.grounding.target_indication or "").lower().strip()
        expanded_ind_terms = []
        if target_ind and target_ind != "unspecified indication":
            for term, syns in sq.expanded_terms.items():
                if target_ind in term.lower() or term.lower() in target_ind:
                    expanded_ind_terms.extend([s.lower() for s in syns])

        all_ind_terms = list(set([target_ind] + expanded_ind_terms)) if target_ind and target_ind != "unspecified indication" else []

        ind_in_title = any(it in title_lower for it in all_ind_terms) if all_ind_terms else False
        ind_in_mesh = any(any(it in mesh_term for it in all_ind_terms) for mesh_term in mesh_lower) if all_ind_terms else False
        ind_in_abstract = any(it in abstract_lower for it in all_ind_terms) if all_ind_terms else False
        ind_present = ind_in_title or ind_in_mesh or ind_in_abstract or not all_ind_terms

        # Comparator & Concomitant heuristics
        is_comparator_pattern = False
        is_concomitant_pattern = False

        if mol_present:
            # 1. Check if the target molecule is in a background / concomitant role
            for m in all_mol_terms:
                concomitant_templates = [
                    f"on {m}",
                    f"add-on to {m}",
                    f"add-on therapy to {m}",
                    f"added to {m}",
                    f"as an add-on to {m}",
                    f"adjunct to {m}",
                    f"adjunctive to {m}",
                    f"background {m}",
                    f"concomitant {m}",
                    f"treated with background {m}",
                    f"receiving background {m}",
                    f"stable {m}",
                    f"stable dose of {m}",
                    f"inadequately controlled on {m}",
                    f"inadequately controlled with {m}",
                    f"inadequate response to {m}",
                    f"refractory to {m}",
                    f"resistant to {m}",
                    f"intolerant to {m}",
                    f"failure on {m}",
                    f"failing {m}",
                    f"plus background {m}",
                    f"patients on {m}",
                    f"subjects on {m}",
                    f"adults on {m}",
                    f"participants on {m}",
                ]
                if any(sig in full_text_lower for sig in concomitant_templates):
                    # Check if molecule appears in title outside of background/concomitant phrases
                    title_without_concomitant = title_lower
                    for sig in concomitant_templates:
                        title_without_concomitant = title_without_concomitant.replace(sig, " ")
                    if m not in title_without_concomitant:
                        is_concomitant_pattern = True
                        break

            # 2. Check if the target molecule is an active comparator or combination partner
            if not is_concomitant_pattern:
                for m in all_mol_terms:
                    comparator_templates = [
                        f"versus {m}", f"{m} versus",
                        f"vs. {m}", f"{m} vs.",
                        f"vs {m}", f"{m} vs ",
                        f"compared with {m}", f"{m} compared with",
                        f"compared to {m}", f"{m} compared to",
                        f"in combination with {m}", f"{m} in combination with",
                        f" and {m} combination", f"combination of {m}",
                        f"plus {m}", f"{m} plus",
                        f"+ {m}", f"{m} +",
                        f"head-to-head",
                    ]
                    if any(sig in full_text_lower for sig in comparator_templates):
                        is_comparator_pattern = True
                        break

        # 3. Check for Bioequivalence / Pharmacokinetic study in healthy volunteers
        is_bioequivalence = False
        bioeq_terms = [
            "bioequivalence", "bioequivalent", "bioavailability", "pharmacokinetics of",
            "pharmacokinetic study", "in healthy subjects", "in healthy volunteers",
            "in healthy adult", "in healthy chinese", "in healthy male", "in healthy fasting",
        ]
        if any(term in full_text_lower for term in bioeq_terms):
            # If the user's target indication is a specific disease (e.g. asthma) and the study is in healthy subjects
            if target_ind and target_ind != "unspecified indication" and any(h in full_text_lower for h in ["healthy subjects", "healthy volunteers", "healthy adult", "healthy male"]):
                is_bioequivalence = True
            elif "bioequivalence" in title_lower or "bioequivalence" in full_text_lower:
                is_bioequivalence = True

        # 4. Check for Secondary / Comorbid or Combination indication mismatch
        # e.g. User asks for asthma, but study is primarily allergic rhinitis / levocetirizine combination
        is_comorbid_or_combo_indication = False
        if target_ind and "asthma" in target_ind:
            is_rhinitis_primary = ("allergic rhinitis" in title_lower or "rhinitis" in title_lower) and "asthma" not in title_lower
            is_combo_rhinitis = any(co in full_text_lower for co in ["montelukast and levocetirizine", "montelukast/levocetirizine", "bilastine", "ebastine", "antihistamine"])
            if is_rhinitis_primary or (is_combo_rhinitis and "allergic rhinitis" in full_text_lower and "asthma" not in title_lower):
                is_comorbid_or_combo_indication = True

        # Assign Granular Tiers
        if is_bioequivalence and mol_present:
            # Tier 3: Indirect Bioequivalence / Healthy Volunteer PK Evidence
            # (Valid evidence for molecule pharmacokinetics, but indirect for disease-specific outcomes)
            doc.relevance_tier = 3
            doc.relevance_label = "Indirect Bioequivalence / PK Evidence"
            doc.query_relevance_score = 0.55
            doc.molecule_relevance = 0.95
            doc.indication_relevance = 0.40
        elif is_comorbid_or_combo_indication and mol_present:
            # Tier 3: Indirect / Comorbid Indication Evidence (e.g. Allergic Rhinitis / Combination)
            doc.relevance_tier = 3
            doc.relevance_label = "Indirect Allergic Rhinitis / Combination Evidence"
            doc.query_relevance_score = 0.65
            doc.molecule_relevance = 0.90
            doc.indication_relevance = 0.50
        elif mol_present and ind_present:
            if is_concomitant_pattern:
                # Tier 3: Concomitant / Background Treatment
                doc.relevance_tier = 3
                doc.relevance_label = "Background / Concomitant Treatment"
                doc.query_relevance_score = 0.60
                doc.molecule_relevance = 0.60
                doc.indication_relevance = 1.0
            elif is_comparator_pattern:
                # Tier 2: Active Comparator / Combination
                doc.relevance_tier = 2
                doc.relevance_label = "Active Comparator / Combination"
                doc.query_relevance_score = 0.82
                doc.molecule_relevance = 0.85
                doc.indication_relevance = 1.0
            else:
                # Tier 1: Direct Primary Evidence
                doc.relevance_tier = 1
                doc.relevance_label = "Direct Primary Evidence"
                doc.query_relevance_score = 1.0
                doc.molecule_relevance = 1.0
                doc.indication_relevance = 1.0
        elif ind_present and not mol_present:
            # Tier 4: Indirect / Indication-Only Evidence
            doc.relevance_tier = 4
            doc.relevance_label = "Indirect / Indication-Only Evidence"
            doc.query_relevance_score = 0.35
            doc.molecule_relevance = 0.25
            doc.indication_relevance = 1.0
        elif mol_present and not ind_present:
            # Tier 4: Indirect / Off-Target Indication Evidence
            doc.relevance_tier = 4
            doc.relevance_label = "Indirect / Off-Target Evidence"
            doc.query_relevance_score = 0.35
            doc.molecule_relevance = 1.0
            doc.indication_relevance = 0.25
        else:
            # Tier 5: Low / Distant Relevance
            doc.relevance_tier = 5
            doc.relevance_label = "Low / Distant Relevance"
            doc.query_relevance_score = 0.15
            doc.molecule_relevance = 0.10
            doc.indication_relevance = 0.10

    # -------------------------------------------------------------------------
    # Normalisers
    # -------------------------------------------------------------------------

    def _normalise_pubmed(self, article: dict) -> UnifiedDocument:
        return UnifiedDocument(
            doc_id=str(uuid.uuid4()),
            source=DocumentSource.PUBMED,
            pmid=article.get("pmid"),
            doi=article.get("doi"),
            title=article.get("title") or "",
            abstract=article.get("abstract") or "",
            authors=article.get("authors") or [],
            journal=article.get("journal") or "",
            publication_year=article.get("publication_year"),
            mesh_terms=article.get("mesh_terms") or [],
            url=article.get("url") or "",
            is_simulated=False,
            retrieval_method="api_keyword",
        )

    def _normalise_ct(self, study: dict) -> UnifiedDocument:
        return UnifiedDocument(
            doc_id=str(uuid.uuid4()),
            source=DocumentSource.CLINICALTRIALS,
            nct_id=study.get("nct_id"),
            title=study.get("title") or "",
            abstract=study.get("abstract") or "",
            full_text=study.get("full_text"),
            authors=study.get("authors") or [],
            journal=f"ClinicalTrials.gov ({study.get('phase', 'N/A')})",
            publication_year=study.get("publication_year"),
            study_type_raw=study.get("study_type") or "",
            url=study.get("url") or "",
            is_simulated=False,
            retrieval_method="api_keyword",
        )

    def _normalise_drugbank(self, profile: dict) -> UnifiedDocument:
        abstract = profile.get("abstract") or ""
        if profile.get("indication"):
            abstract += f"\n\nIndication: {profile['indication']}"
        if profile.get("mechanism_of_action"):
            abstract += f"\n\nMechanism: {profile['mechanism_of_action']}"

        return UnifiedDocument(
            doc_id=str(uuid.uuid4()),
            source=DocumentSource.DRUGBANK,
            drugbank_id=profile.get("drugbank_id"),
            title=profile.get("title") or "",
            abstract=abstract,
            authors=[],
            journal="DrugBank",
            url=profile.get("url") or "",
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
