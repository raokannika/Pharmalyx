"""
Service layer for Contradiction Detection Agent (CDA).
Analyzes RankedEvidenceItem pairs from EvidenceRankingResult to detect contradictory findings.
"""

import logging
from typing import List

from app.agents.cda.utils import calculate_topic_overlap, classify_nli_relationship
from app.models.contradiction import ContradictionAnalysisResult, ContradictionItem
from app.models.ranking import EvidenceRankingResult

logger = logging.getLogger(__name__)


class ContradictionDetectionService:
    """Business logic service executing pairwise contradiction analysis on ranked evidence."""

    def detect_contradictions(
        self, ranking_result: EvidenceRankingResult
    ) -> ContradictionAnalysisResult:
        """Analyze evidence records for contradictions.

        Args:
            ranking_result: Input EvidenceRankingResult Pydantic model.

        Returns:
            ContradictionAnalysisResult Pydantic model containing ContradictionItem list and high_risk_flag.
        """
        logger.info(f"ContradictionDetectionService analyzing query ID: {ranking_result.query_id}")

        items = ranking_result.ranked_items
        if not items or len(items) < 2:
            logger.info("Fewer than 2 ranked items provided; returning empty contradiction analysis")
            return ContradictionAnalysisResult(
                query_id=ranking_result.query_id,
                contradictions=[],
                high_risk_flag=False,
            )

        contradictions: List[ContradictionItem] = []

        # Perform pairwise evaluation across ranked items
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                item_i = items[i]
                item_j = items[j]

                text_i = f"{item_i.evidence.title} {item_i.evidence.abstract_content or ''}"
                text_j = f"{item_j.evidence.title} {item_j.evidence.abstract_content or ''}"

                topic_overlap = calculate_topic_overlap(text_i, text_j)
                nli_rel, prob, score, alert = classify_nli_relationship(text_i, text_j, topic_overlap)

                claim_1 = f"[{item_i.evidence.identifier}] {item_i.evidence.title}"
                claim_2 = f"[{item_j.evidence.identifier}] {item_j.evidence.title}"

                c_item = ContradictionItem(
                    claim_1=claim_1,
                    claim_2=claim_2,
                    nli_relationship=nli_rel,
                    contradiction_probability=prob,
                    topic_overlap=topic_overlap,
                    contra_score=score,
                    alert_status=alert,
                )
                contradictions.append(c_item)

        # High risk flag is set if any pair presents a significant contradiction alert
        high_risk_flag = any(c.alert_status for c in contradictions)

        logger.info(
            f"Analyzed {len(contradictions)} pairs for query ID {ranking_result.query_id}. "
            f"High risk flag: {high_risk_flag}"
        )
        return ContradictionAnalysisResult(
            query_id=ranking_result.query_id,
            contradictions=contradictions,
            high_risk_flag=high_risk_flag,
        )
