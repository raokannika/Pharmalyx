"""
Regression tests for intent-aware report framing, PDF validation, and dual-arm comparison retrieval.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock

from models.schemas import (
    StructuredQuery, MoleculeGrounding, IntentType, ExtractedEntity,
    RankedDocument, DocumentSource, EvidenceSummary, EvidenceCard,
    ContradictionReport, RetrievalResult, RetrievalStats, SourceStatus,
)
from agents.qua.agent import QueryUnderstandingAgent
from agents.retrieval.agent import RetrievalAgent
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent
from services.gemini_service import GeminiService


def get_mock_gemini():
    service = GeminiService()
    service.generate_json = AsyncMock(side_effect=Exception("LLM offline fallback test"))
    return service


def test_safety_adverse_effects_intent_and_validation():
    """Safety queries without indication should be framed cleanly and valid for PDF."""
    async def _run():
        mock_gemini = get_mock_gemini()
        qua = QueryUnderstandingAgent(mock_gemini)
        sq = await qua.process("What are the major safety risks and adverse effects of montelukast?")

        assert sq.grounding.primary_molecule.lower() == "montelukast"
        assert sq.grounding.user_intent == IntentType.CONTRADICTION_CHECK
        assert sq.grounding.target_indication == "Unspecified Indication"

        rga = ResponseGenerationAgent(mock_gemini)
        summary = EvidenceSummary(
            primary_molecule="Montelukast",
            target_indication="Unspecified Indication",
            molecule_identified=True,
            executive_summary="Safety and adverse effect assessment for Montelukast.",
        )
        cards = [
            EvidenceCard(
                doc_id="1",
                title="Montelukast Safety Profile",
                authors_short="Smith et al.",
                journal="J Allergy Clin Immunol",
                year=2021,
                pmid="123456",
                abstract_excerpt="Neuropsychiatric adverse events associated with montelukast...",
                study_type="Meta-Analysis",
                eqs_score=0.85,
                source="pubmed",
            )
        ]

        validation = rga.validate_report_for_export(
            grounding=sq.grounding,
            summary=summary,
            cards=cards,
            user_intent=sq.grounding.user_intent,
        )
        # Non-repurposing intents with unspecified indication should remain valid for PDF export
        assert validation.is_valid is True
        assert "target_indication" not in validation.missing_fields

        md = rga._build_markdown_fallback(sq.grounding, summary, sq)
        assert "# Safety & Adverse Effect Assessment: Montelukast" in md
        assert "Repurposing Assessment" not in md

    asyncio.run(_run())


def test_mechanism_pharmacology_intent():
    """Mechanism of action queries should be framed as Mechanism & Pharmacology."""
    async def _run():
        mock_gemini = get_mock_gemini()
        qua = QueryUnderstandingAgent(mock_gemini)
        sq = await qua.process("What is the mechanism of action of metformin?")

        assert sq.grounding.primary_molecule.lower() == "metformin"
        assert sq.grounding.user_intent == IntentType.DRUG_INTERACTION

        rga = ResponseGenerationAgent(mock_gemini)
        summary = EvidenceSummary(
            primary_molecule="Metformin",
            target_indication="Unspecified Indication",
            molecule_identified=True,
            executive_summary="Mechanism of action evaluation for Metformin.",
        )
        md = rga._build_markdown_fallback(sq.grounding, summary, sq)
        assert "# Mechanism of Action & Interaction Profile: Metformin" in md
        assert "Repurposing Assessment" not in md

    asyncio.run(_run())


def test_broad_drug_overview_intent():
    """Broad drug overview queries should be framed as Drug Intelligence Briefing."""
    async def _run():
        mock_gemini = get_mock_gemini()
        qua = QueryUnderstandingAgent(mock_gemini)
        sq = await qua.process("Give me an overview of montelukast evidence.")

        assert sq.grounding.primary_molecule.lower() == "montelukast"
        assert sq.grounding.user_intent in (IntentType.GENERAL_SUMMARY, IntentType.EVIDENCE_RETRIEVAL)

        rga = ResponseGenerationAgent(mock_gemini)
        summary = EvidenceSummary(
            primary_molecule="Montelukast",
            target_indication="Unspecified Indication",
            molecule_identified=True,
            executive_summary="Overview of Montelukast.",
        )
        md = rga._build_markdown_fallback(sq.grounding, summary, sq)
        assert "# Drug Intelligence & Evidence Overview: Montelukast" in md
        assert "Repurposing Assessment" not in md

    asyncio.run(_run())


def test_explicit_drug_and_indication_preservation():
    """Explicit drug + indication queries should preserve repurposing framing and require indication."""
    async def _run():
        mock_gemini = get_mock_gemini()
        qua = QueryUnderstandingAgent(mock_gemini)
        sq = await qua.process("Evaluate metformin for drug repurposing in non-alcoholic fatty liver disease")

        assert sq.grounding.primary_molecule.lower() == "metformin"
        assert "fatty liver" in sq.grounding.target_indication.lower() or "nafld" in sq.grounding.target_indication.lower()
        assert sq.grounding.user_intent == IntentType.DRUG_REPURPOSING

        rga = ResponseGenerationAgent(mock_gemini)
        summary = EvidenceSummary(
            primary_molecule="Metformin",
            target_indication="Non-alcoholic fatty liver disease",
            molecule_identified=True,
            executive_summary="Repurposing evaluation of Metformin for NAFLD.",
        )
        md = rga._build_markdown_fallback(sq.grounding, summary, sq)
        assert f"# Drug Repurposing Assessment: {sq.grounding.primary_molecule} for {sq.grounding.target_indication}" in md

    asyncio.run(_run())


def test_two_drug_comparison_dual_arm_retrieval():
    """Two-drug comparison queries should query both molecules and score both fairly."""
    async def _run():
        mock_gemini = get_mock_gemini()
        qua = QueryUnderstandingAgent(mock_gemini)
        sq = await qua.process("Compare semaglutide vs tirzepatide for cardiovascular risk reduction")

        assert sq.comparison_mode is True
        assert "Semaglutide" in sq.grounding.primary_molecule or "semaglutide" in sq.grounding.primary_molecule.lower()
        assert len(sq.comparison_entities) >= 1
        assert any("tirzepatide" in c.lower() for c in sq.comparison_entities)
        assert sq.grounding.user_intent == IntentType.DRUG_COMPARISON

        ra = RetrievalAgent()
        # Mock connectors to verify multi-arm search calls
        pubmed_searches = []

        async def mock_pubmed_search(query, max_results=10, date_range=None):
            pubmed_searches.append(query)
            if "semaglutide" in query.lower() and "tirzepatide" in query.lower():
                return ["101"]
            elif "semaglutide" in query.lower():
                return ["102"]
            elif "tirzepatide" in query.lower():
                return ["103"]
            return []

        async def mock_pubmed_abstracts(pmids):
            docs = []
            for pmid in pmids:
                if pmid == "101":
                    docs.append({"pmid": "101", "title": "Head-to-head trial of Semaglutide vs Tirzepatide", "abstract": "Comparing semaglutide and tirzepatide for cardiovascular outcomes."})
                elif pmid == "102":
                    docs.append({"pmid": "102", "title": "Semaglutide cardiovascular outcomes", "abstract": "Semaglutide reduces MACE."})
                elif pmid == "103":
                    docs.append({"pmid": "103", "title": "Tirzepatide cardiovascular safety", "abstract": "Tirzepatide safety and weight loss."})
            return docs

        ra.pubmed.search = AsyncMock(side_effect=mock_pubmed_search)
        ra.pubmed.fetch_abstracts = AsyncMock(side_effect=mock_pubmed_abstracts)
        ra.clinical_trials.search = AsyncMock(return_value=[])
        ra.drugbank.get_drug = AsyncMock(return_value=None)

        result = await ra.process(sq)

        # Verify that searches were conducted for both molecules and head-to-head co-occurrence
        assert any("semaglutide" in q.lower() and "tirzepatide" in q.lower() for q in pubmed_searches)
        assert any('semaglutide' in q.lower() for q in pubmed_searches)
        assert any('tirzepatide' in q.lower() for q in pubmed_searches)

        # Check documents retrieved for both molecules
        assert len(result.documents) == 3
        pmids_retrieved = {d.pmid for d in result.documents}
        assert pmids_retrieved == {"101", "102", "103"}

        # Check relevance scoring: documents containing either Semaglutide OR Tirzepatide should have molecule_relevance = 1.0
        for doc in result.documents:
            assert doc.molecule_relevance == 1.0

    asyncio.run(_run())


def test_single_molecule_retrieval_preservation():
    """Single molecule query should use standard single-query retrieval without multi-arm overhead."""
    async def _run():
        mock_gemini = get_mock_gemini()
        qua = QueryUnderstandingAgent(mock_gemini)
        sq = await qua.process("What are the benefits of montelukast for asthma?")

        assert sq.comparison_mode is False
        assert sq.grounding.primary_molecule.lower() == "montelukast"
        assert "asthma" in sq.grounding.target_indication.lower()

        ra = RetrievalAgent()
        pubmed_searches = []

        async def mock_pubmed_search(query, max_results=10, date_range=None):
            pubmed_searches.append(query)
            return ["201"]

        async def mock_pubmed_abstracts(pmids):
            return [{"pmid": "201", "title": "Montelukast for asthma", "abstract": "Montelukast efficacy in asthma."}]

        ra.pubmed.search = AsyncMock(side_effect=mock_pubmed_search)
        ra.pubmed.fetch_abstracts = AsyncMock(side_effect=mock_pubmed_abstracts)
        ra.clinical_trials.search = AsyncMock(return_value=[])
        ra.drugbank.get_drug = AsyncMock(return_value=None)

        result = await ra.process(sq)

        # Verify single query
        assert len(pubmed_searches) == 1
        assert 'montelukast' in pubmed_searches[0].lower()
        assert 'asthma' in pubmed_searches[0].lower()
        assert len(result.documents) == 1
        assert result.documents[0].molecule_relevance == 1.0

    asyncio.run(_run())
