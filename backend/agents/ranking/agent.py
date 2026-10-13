"""
Agent 3: Evidence Ranking Agent (ERA).

Re-ranks candidate documents using the composite Evidence Quality Score (EQS).
Incorporates semantic relevance, journal authority, publication recency,
citation impact, and study methodology type.

EQS(d) = α·Sim(q,d) + β·IF(d) + γ·Rec(d) + δ·Cite(d) + ε·StudyType(d)
Default weights: α=0.35, β=0.20, γ=0.15, δ=0.15, ε=0.15
"""

from __future__ import annotations

import math
import time
import logging
import asyncio
from typing import Any

import numpy as np

from models.schemas import (
    StructuredQuery, UnifiedDocument, RankedDocument, EQSComponents,
)
from services.gemini_service import GeminiService

logger = logging.getLogger("pharmalyx.agent.ranking")

# Study type quality weights (evidence hierarchy)
STUDY_TYPE_WEIGHTS = {
    "meta_analysis": 1.0,
    "systematic_review": 0.9,
    "rct": 0.8,
    "cohort": 0.6,
    "case_control": 0.5,
    "cross_sectional": 0.4,
    "trial_registration": 0.35,
    "review_narrative": 0.35,
    "in_vivo": 0.32,
    "in_vitro": 0.3,
    "computational": 0.25,
    "case_report": 0.2,
    "unknown": 0.15,
}

# EQS component weights
DEFAULT_WEIGHTS = {
    "sim": 0.35,
    "if": 0.20,
    "rec": 0.15,
    "cite": 0.15,
    "stype": 0.15,
}

CURRENT_YEAR = 2025


class EvidenceRankingAgent:
    """Agent 3: Ranks documents by Evidence Quality Score."""

    def __init__(self, gemini: GeminiService):
        self.gemini = gemini

    async def process(
        self,
        documents: list[UnifiedDocument],
        structured_query: StructuredQuery,
        weights: dict[str, float] | None = None,
    ) -> list[RankedDocument]:
        start = time.time()
        w = weights or DEFAULT_WEIGHTS

        if not documents:
            return []

        logger.info("ERA ranking %d documents", len(documents))

        # Step 1: Get query embedding for semantic similarity
        query_text = structured_query.pubmed_query_string or " ".join(
            e.canonical_name or e.entity_text for e in structured_query.entities
        )
        query_embedding = await self.gemini.get_query_embedding(query_text)

        # Step 2: Get document embeddings and compute similarity
        doc_embeddings = await self._batch_embed_documents(documents)

        # Step 3: Classify study types (batch via Gemini)
        study_types = await self._batch_classify_study_types(documents)

        # Step 4: Compute EQS for each document
        max_cite = max((d.citation_count for d in documents), default=1) or 1
        max_if = max((d.impact_factor for d in documents), default=1) or 1

        ranked: list[RankedDocument] = []
        for i, doc in enumerate(documents):
            # Semantic similarity
            sim = 0.0
            if query_embedding and i < len(doc_embeddings) and doc_embeddings[i]:
                sim = self._cosine_similarity(query_embedding, doc_embeddings[i])

            # Impact factor (normalised)
            if_norm = min(doc.impact_factor / max(max_if, 1), 1.0)

            # Recency
            year = doc.publication_year or CURRENT_YEAR
            rec = math.exp(-0.1 * (CURRENT_YEAR - year))

            # Citation impact (log-normalised)
            cite = math.log1p(doc.citation_count) / math.log1p(max_cite) if max_cite > 0 else 0

            # Study type quality
            stype_label = study_types.get(i, "unknown")
            stype = STUDY_TYPE_WEIGHTS.get(stype_label, 0.15)

            # Composite EQS (Evidence Quality Score)
            eqs = (
                w["sim"] * sim
                + w["if"] * if_norm
                + w["rec"] * rec
                + w["cite"] * cite
                + w["stype"] * stype
            )

            # Query-specific Final Rank Score: combines objective EQS with Molecule/Indication directness
            q_rel = getattr(doc, "query_relevance_score", 1.0)
            if structured_query.grounding.molecule_identified:
                final_rank = eqs * (0.35 + 0.65 * q_rel)
            else:
                final_rank = eqs

            tier = getattr(doc, "relevance_tier", 1)
            label = getattr(doc, "relevance_label", "Direct Primary Evidence")
            explanation = f"Tier {tier}: {label} (Query Relevance={q_rel:.2f}, EQS={eqs:.3f})"

            ranked.append(RankedDocument(
                **doc.model_dump(),
                eqs_score=round(eqs, 4),
                final_rank_score=round(final_rank, 4),
                eqs_components=EQSComponents(
                    semantic_similarity=round(sim, 4),
                    journal_impact=round(if_norm, 4),
                    recency=round(float(rec), 4),
                    citation_impact=round(float(cite), 4),
                    study_quality=round(stype, 4),
                ),
                study_type=stype_label,
                relevance_explanation=explanation,
            ))

        # Sort by Final Rank Score descending (with EQS as secondary tiebreaker)
        ranked.sort(key=lambda d: (d.final_rank_score, d.eqs_score), reverse=True)

        elapsed = int((time.time() - start) * 1000)
        logger.info(
            "ERA complete: ranked %d docs in %dms, top FinalRank=%.4f (top EQS=%.4f)",
            len(ranked), elapsed, ranked[0].final_rank_score if ranked else 0,
            ranked[0].eqs_score if ranked else 0,
        )
        return ranked

    async def _batch_embed_documents(
        self, documents: list[UnifiedDocument]
    ) -> list[list[float]]:
        """Get embeddings for all documents (batched)."""
        embeddings: list[list[float]] = []
        # Process in batches to avoid rate limits
        batch_size = 5
        for i in range(0, len(documents), batch_size):
            batch = documents[i : i + batch_size]
            tasks = [
                self.gemini.get_embedding(
                    f"{d.title} {d.abstract[:500]}" if d.abstract else d.title
                )
                for d in batch
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for r in results:
                if isinstance(r, Exception):
                    embeddings.append([])
                else:
                    embeddings.append(r)
        return embeddings

    @staticmethod
    def _heuristic_classify_study_type(doc: UnifiedDocument) -> str:
        """Deterministically classify study type from metadata, title, and abstract."""
        raw = (doc.study_type_raw or "").lower()
        title = (doc.title or "").lower()
        abstract = (doc.abstract or "").lower()
        full_text = f"{title} {abstract}"

        if doc.nct_id or "clinicaltrial" in (doc.source.value if hasattr(doc.source, "value") else str(doc.source)):
            if not doc.abstract or len(doc.abstract.strip()) <= 30:
                return "trial_registration"
            if "randomized" in full_text or "rct" in full_text or "placebo" in full_text or "phase 3" in full_text or "phase 2" in full_text:
                return "rct"
            return "trial_registration"

        if "meta-analysis" in raw or "meta-analysis" in title or "meta analysis" in title:
            return "meta_analysis"
        if "systematic review" in raw or "systematic review" in title:
            return "systematic_review"
        if "randomized controlled trial" in raw or "randomized" in title or "placebo-controlled" in title or "double-blind" in title:
            return "rct"
        if "cohort" in raw or "cohort study" in title or "prospective cohort" in full_text:
            return "cohort"
        if "case-control" in raw or "case-control" in title:
            return "case_control"
        if "cross-sectional" in raw or "cross-sectional" in title:
            return "cross_sectional"
        if "case report" in raw or "case report" in title or "case series" in title:
            return "case_report"
        if "review" in raw or "review" in title:
            return "review_narrative"
        if "in vitro" in title or "in vitro" in abstract or "cell culture" in abstract:
            return "in_vitro"
        if "in vivo" in title or "mice" in title or "murine" in title or "rat " in title or "rats" in title or "animal model" in abstract:
            return "in_vivo"
        if "docking" in title or "molecular dynamics" in title or "in silico" in title or "computational" in title:
            return "computational"

        # Check in abstract
        if "randomized controlled trial" in abstract or "randomly assigned" in abstract:
            return "rct"
        if "systematic review" in abstract:
            return "systematic_review"
        if "meta-analysis" in abstract:
            return "meta_analysis"
        if "cohort" in abstract:
            return "cohort"
        if "case report" in abstract:
            return "case_report"

        return "unknown"

    async def _batch_classify_study_types(
        self, documents: list[UnifiedDocument]
    ) -> dict[int, str]:
        """Classify study types for all documents combining heuristics and Gemini."""
        study_types: dict[int, str] = {}

        # First evaluate deterministic rule-based classifications
        for i, doc in enumerate(documents):
            h_type = self._heuristic_classify_study_type(doc)
            if h_type != "unknown":
                study_types[i] = h_type

        # Use Gemini for remaining ambiguous records
        unclassified = [i for i in range(len(documents)) if i not in study_types]
        if unclassified:
            batch_size = 5
            for batch_start in range(0, len(unclassified), batch_size):
                batch_indices = unclassified[batch_start : batch_start + batch_size]
                tasks = [
                    self.gemini.classify_study_type(
                        documents[i].title,
                        documents[i].abstract[:500],
                    )
                    for i in batch_indices
                ]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for idx, result in zip(batch_indices, results):
                    if isinstance(result, Exception) or not result or result == "unknown":
                        study_types[idx] = self._heuristic_classify_study_type(documents[idx])
                    else:
                        study_types[idx] = result

        return study_types

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if not a or not b or len(a) != len(b):
            return 0.0
        a_arr = np.array(a, dtype=np.float32)
        b_arr = np.array(b, dtype=np.float32)
        dot = np.dot(a_arr, b_arr)
        norm_a = np.linalg.norm(a_arr)
        norm_b = np.linalg.norm(b_arr)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(dot / (norm_a * norm_b))
