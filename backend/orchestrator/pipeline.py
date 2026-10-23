"""
Pharmalyx — Agent Pipeline Orchestrator.

Executes all 6 agents sequentially with strict data contracts, Molecule Grounding,
and source failure resiliency:
Agent 1 (QUA) → Agent 2 (RA) → Agent 3 (ERA) & Agent 4 (CDA) → Agent 5 (SA) → Agent 6 (RGA)
"""

from __future__ import annotations

import asyncio
import time
import logging
from typing import Any

from models.schemas import (
    QueryRequest, QueryResponse, StructuredQuery, RetrievalResult,
    RankedDocument, ContradictionReport, EvidenceSummary,
)
from services.gemini_service import GeminiService
from agents.qua.agent import QueryUnderstandingAgent
from agents.retrieval.agent import RetrievalAgent
from agents.ranking.agent import EvidenceRankingAgent
from agents.contradiction.agent import ContradictionDetectionAgent
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent

logger = logging.getLogger("pharmalyx.orchestrator")


class AgentPipeline:
    """Orchestrates the 6-agent research intelligence pipeline."""

    def __init__(self, gemini: GeminiService):
        self.gemini = gemini
        self.qua = QueryUnderstandingAgent(gemini)
        self.ra = RetrievalAgent()
        self.era = EvidenceRankingAgent(gemini)
        self.cda = ContradictionDetectionAgent(gemini)
        self.sa = SummarisationAgent(gemini)
        self.rga = ResponseGenerationAgent(gemini)

    async def run(self, request: QueryRequest) -> QueryResponse:
        """Run the full 6-agent pipeline end-to-end."""
        pipeline_start = time.time()
        logger.info("Pipeline started for query: '%s' (session=%s)",
                    request.raw_query[:60], request.session_id)

        # ---------------------------------------------------------------------
        # Step 1: Agent 1 — Query Understanding Agent (QUA)
        # ---------------------------------------------------------------------
        logger.info("[1/6] Running Query Understanding Agent...")
        history_msgs = request.conversation_history or []
        sq: StructuredQuery = await self.qua.process(
            raw_query=request.raw_query,
            conversation_history=history_msgs,
            user_preferences=request.user_preferences.model_dump(),
        )

        # ---------------------------------------------------------------------
        # Step 2: Agent 2 — Retrieval Agent (RA)
        # ---------------------------------------------------------------------
        logger.info("[2/6] Running Retrieval Agent for molecule='%s'...", sq.grounding.primary_molecule)
        retrieval_result: RetrievalResult = await self.ra.process(sq)

        source_statuses = {
            "pubmed": retrieval_result.stats.pubmed_status.value,
            "clinicaltrials": retrieval_result.stats.clinicaltrials_status.value,
            "drugbank": retrieval_result.stats.drugbank_status.value,
            "patents": retrieval_result.stats.patents_status.value,
        }

        # ---------------------------------------------------------------------
        # Step 3: Agent 3 — Evidence Ranking Agent (ERA)
        # ---------------------------------------------------------------------
        logger.info("[3/6] Running Evidence Ranking Agent...")
        ranked_docs: list[RankedDocument] = await self.era.process(
            documents=retrieval_result.documents,
            structured_query=sq,
        )

        # ---------------------------------------------------------------------
        # Step 4: Agent 4 — Contradiction Detection Agent (CDA)
        # ---------------------------------------------------------------------
        logger.info("[4/6] Running Contradiction Detection Agent...")
        contradiction_report: ContradictionReport = await self.cda.process(
            ranked_documents=ranked_docs,
            top_n=20,
        )

        # ---------------------------------------------------------------------
        # Step 5: Agent 5 — Summarisation Agent (SA)
        # ---------------------------------------------------------------------
        logger.info("[5/6] Running Summarisation Agent...")
        evidence_summary: EvidenceSummary = await self.sa.process(
            ranked_documents=ranked_docs,
            contradiction_report=contradiction_report,
            sq=sq,
            verbosity=request.user_preferences.verbosity,
            source_statuses=source_statuses,
            retrieval_stats=retrieval_result.stats,
        )

        # ---------------------------------------------------------------------
        # Step 6: Agent 6 — Response Generation Agent (RGA)
        # ---------------------------------------------------------------------
        logger.info("[6/6] Running Response Generation Agent...")
        history_dicts = [m.model_dump() for m in history_msgs]
        final_response: QueryResponse = await self.rga.process(
            original_query=request.raw_query,
            sq=sq,
            ranked_documents=ranked_docs,
            contradiction_report=contradiction_report,
            evidence_summary=evidence_summary,
            conversation_history=history_dicts,
            session_id=request.session_id,
            source_statuses=source_statuses,
            retrieval_stats=retrieval_result.stats,
        )

        total_ms = int((time.time() - pipeline_start) * 1000)
        final_response.processing_time_ms = total_ms

        logger.info(
            "Pipeline complete in %dms (molecule='%s', docs=%d, contradictions=%d, valid_pdf=%s)",
            total_ms, sq.grounding.primary_molecule, len(ranked_docs),
            contradiction_report.contradiction_count, final_response.is_valid_for_pdf,
        )

        return final_response
