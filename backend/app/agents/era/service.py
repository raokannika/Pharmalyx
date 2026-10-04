"""
Service layer for Evidence Ranking Agent (ERA).
Processes RetrievedEvidenceSet, calculates deterministic evidence quality scores, directness classification, and ranks items.
"""

import logging
from typing import List, Optional

from app.agents.era.utils import (
    calculate_citation_score,
    calculate_eqs,
    calculate_impact_factor,
    calculate_recency_score,
    calculate_semantic_similarity,
    calculate_study_type_score,
    classify_evidence_directness,
)
from app.models.evidence import RetrievedEvidenceSet
from app.models.ranking import EvidenceRankingResult, RankedEvidenceItem

logger = logging.getLogger(__name__)


class EvidenceRankingService:
    """Business logic service executing evidence scoring and ranking workflow."""

    def rank(
        self,
        retrieved_evidence: RetrievedEvidenceSet,
        query_keywords: Optional[List[str]] = None,
    ) -> EvidenceRankingResult:
        """Evaluate evidence records and assign deterministic rank positions.

        Args:
            retrieved_evidence: Input RetrievedEvidenceSet Pydantic model.
            query_keywords: Optional query keywords for semantic overlap evaluation.

        Returns:
            EvidenceRankingResult Pydantic model containing ordered RankedEvidenceItem list.
        """
        logger.info(f"EvidenceRankingService ranking query ID: {retrieved_evidence.query_id}")

        if not retrieved_evidence.records:
            logger.info("Empty evidence set provided to ERA service")
            return EvidenceRankingResult(
                query_id=retrieved_evidence.query_id,
                ranked_items=[],
            )

        unranked_items: List[RankedEvidenceItem] = []

        # 1. Compute sub-scores, directness classification, and EQS for each EvidenceRecord without mutating original record
        for record in retrieved_evidence.records:
            st_score = calculate_study_type_score(record.study_type)
            rec_score = calculate_recency_score(record.publication_date)
            imp_factor = calculate_impact_factor(record.source)
            cit_score = calculate_citation_score(record.citation_count)
            sem_score = calculate_semantic_similarity(record, query_keywords)
            rel_cat = classify_evidence_directness(record, query_keywords)
            eqs_score = calculate_eqs(
                study_type_score=st_score,
                recency_score=rec_score,
                citation_count=record.citation_count,
                impact_factor=imp_factor,
            )

            item = RankedEvidenceItem(
                evidence=record,
                semantic_similarity=sem_score,
                impact_factor=imp_factor,
                recency_score=rec_score,
                citation_score=cit_score,
                study_type_score=st_score,
                eqs=eqs_score,
                ranking_position=1,
                relevance_category=rel_cat,
            )
            unranked_items.append(item)

        # 2. Sort items deterministically descending by composite score (eqs * 0.7 + semantic_similarity * 0.3)
        # Using identifier as tie-breaker for strict reproducibility
        def sorting_key(item: RankedEvidenceItem):
            composite_score = 0.7 * item.eqs + 0.3 * item.semantic_similarity
            return (composite_score, item.eqs, item.evidence.identifier)

        sorted_items = sorted(unranked_items, key=sorting_key, reverse=True)

        # 3. Assign 1-indexed rank positions
        ranked_items: List[RankedEvidenceItem] = []
        for idx, item in enumerate(sorted_items, start=1):
            ranked_item = RankedEvidenceItem(
                evidence=item.evidence,
                semantic_similarity=item.semantic_similarity,
                impact_factor=item.impact_factor,
                recency_score=item.recency_score,
                citation_score=item.citation_score,
                study_type_score=item.study_type_score,
                eqs=item.eqs,
                ranking_position=idx,
                relevance_category=item.relevance_category,
            )
            ranked_items.append(ranked_item)

        logger.info(
            f"Successfully ranked {len(ranked_items)} evidence records for query ID: {retrieved_evidence.query_id}"
        )
        return EvidenceRankingResult(
            query_id=retrieved_evidence.query_id,
            ranked_items=ranked_items,
        )
