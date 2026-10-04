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
    "review_narrative": 0.35,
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

            # Composite EQS
            eqs = (
                w["sim"] * sim
                + w["if"] * if_norm
                + w["rec"] * rec
                + w["cite"] * cite
                + w["stype"] * stype
            )

            ranked.append(RankedDocument(
                **doc.model_dump(),
                eqs_score=round(eqs, 4),
                eqs_components=EQSComponents(
                    semantic_similarity=round(sim, 4),
                    journal_impact=round(if_norm, 4),
                    recency=round(float(rec), 4),
                    citation_impact=round(float(cite), 4),
                    study_quality=round(stype, 4),
                ),
                study_type=stype_label,
            ))

        # Sort by EQS descending
        ranked.sort(key=lambda d: d.eqs_score, reverse=True)

        elapsed = int((time.time() - start) * 1000)
        logger.info(
            "ERA complete: ranked %d docs in %dms, top EQS=%.4f",
            len(ranked), elapsed, ranked[0].eqs_score if ranked else 0,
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

    async def _batch_classify_study_types(
        self, documents: list[UnifiedDocument]
    ) -> dict[int, str]:
        """Classify study types for all documents."""
        study_types: dict[int, str] = {}

        # First check if study_type_raw gives us enough info
        for i, doc in enumerate(documents):
            raw = (doc.study_type_raw or "").lower()
            if raw in STUDY_TYPE_WEIGHTS:
                study_types[i] = raw
                continue
            # Quick heuristics
            if "clinical trial" in raw or "interventional" in raw.lower():
                study_types[i] = "rct"
                continue
            if "observational" in raw.lower():
                study_types[i] = "cohort"
                continue

        # Use Gemini for the rest
        unclassified = [i for i in range(len(documents)) if i not in study_types]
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
                if isinstance(result, Exception):
                    study_types[idx] = "unknown"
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
