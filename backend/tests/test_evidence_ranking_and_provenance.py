"""
Unit and regression tests for evidence ranking, relevance tiering, and truthful provenance.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock

from models.schemas import (
    StructuredQuery, MoleculeGrounding, ExtractedEntity,
    UnifiedDocument, RankedDocument, DocumentSource, EvidenceSummary,
    EvidenceStrength, ContradictionReport
)
from agents.retrieval.agent import RetrievalAgent
from agents.ranking.agent import EvidenceRankingAgent
from agents.summarisation.agent import SummarisationAgent
from agents.response.agent import ResponseGenerationAgent


@pytest.fixture
def anyio_backend():
    return "asyncio"


def test_relevance_tier_classification():
    """Verify that retrieval agent classifies documents into appropriate relevance tiers."""
    ra = RetrievalAgent()
    
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="Non-Alcoholic Fatty Liver Disease",
        ),
        entities=[
            ExtractedEntity(entity_text="Metformin", entity_type="Drug", canonical_name="Metformin"),
            ExtractedEntity(entity_text="NAFLD", entity_type="Disease", canonical_name="Non-Alcoholic Fatty Liver Disease"),
        ],
    )
    
    # 1. Tier 1: Direct primary evidence (mentions Metformin + NAFLD prominently)
    doc_direct = UnifiedDocument(
        title="Efficacy and safety of Metformin in patients with non-alcoholic fatty liver disease (NAFLD)",
        abstract="This randomized trial evaluated Metformin monotherapy in NAFLD patients...",
        mesh_terms=["Metformin", "Non-alcoholic Fatty Liver Disease"],
    )
    ra._compute_relevance(doc_direct, sq)
    assert doc_direct.relevance_tier == 1
    assert "Direct" in doc_direct.relevance_label
    assert doc_direct.query_relevance_score >= 0.90

    # 2. Tier 2: Active comparator/combination
    doc_combo = UnifiedDocument(
        title="Canagliflozin versus Metformin in PCOS patients with non-alcoholic fatty liver disease",
        abstract="A comparison between canagliflozin and metformin in PCOS subjects with NAFLD...",
    )
    ra._compute_relevance(doc_combo, sq)
    assert doc_combo.relevance_tier == 2
    assert "Comparator" in doc_combo.relevance_label or "Combination" in doc_combo.relevance_label
    assert doc_combo.query_relevance_score == 0.82

    # 3. Tier 3: Concomitant / Background therapy (PF-06835919 on Metformin)
    doc_bg = UnifiedDocument(
        title="A PHASE 2A STUDY TO EVALUATE SAFETY, TOLERABILITY AND PHARMACODYNAMICS OF PF-06835919 IN ADULTS WITH NON-ALCOHOLIC FATTY LIVER DISEASE ON METFORMIN",
        abstract="Subjects with NAFLD on stable metformin therapy were treated with PF-06835919...",
    )
    ra._compute_relevance(doc_bg, sq)
    assert doc_bg.relevance_tier == 3
    assert "Background" in doc_bg.relevance_label or "Concomitant" in doc_bg.relevance_label
    assert doc_bg.query_relevance_score == 0.60

    # 4. Tier 4: Indirect / Indication-only evidence (NAFLD only, no Metformin)
    doc_indirect = UnifiedDocument(
        title="Effect of Ketogenic Diet and Lifestyle Intervention on non-alcoholic fatty liver disease",
        abstract="Ketogenic dietary therapy significantly improved hepatic steatosis in non-alcoholic fatty liver disease...",
        mesh_terms=["Diet, Ketogenic", "Non-alcoholic Fatty Liver Disease"],
    )
    ra._compute_relevance(doc_indirect, sq)
    assert doc_indirect.relevance_tier == 4
    assert "Indication-Only" in doc_indirect.relevance_label or "Indirect" in doc_indirect.relevance_label
    assert doc_indirect.query_relevance_score == 0.35

    # 5. Tier 5: Low/Distant relevance (neither primary molecule nor target indication)
    doc_unrelated = UnifiedDocument(
        title="A study of hypertension management in geriatric cohorts",
        abstract="Blood pressure control was assessed using ACE inhibitors...",
    )
    ra._compute_relevance(doc_unrelated, sq)
    assert doc_unrelated.relevance_tier == 5
    assert doc_unrelated.query_relevance_score == 0.15


def test_concomitant_generic_molecules_classification():
    """Verify that background/concomitant classification works generically across different molecules and diseases."""
    ra = RetrievalAgent()
    
    # Scenario A: Pembrolizumab in Melanoma
    sq_pembro = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Pembrolizumab",
            molecule_identified=True,
            target_indication="Melanoma",
        ),
    )
    doc_pembro_bg = UnifiedDocument(
        title="Efficacy of Lenvatinib in patients with advanced melanoma on pembrolizumab",
        abstract="Patients with metastatic melanoma on background pembrolizumab received lenvatinib...",
    )
    ra._compute_relevance(doc_pembro_bg, sq_pembro)
    assert doc_pembro_bg.relevance_tier == 3
    assert doc_pembro_bg.query_relevance_score == 0.60

    # Scenario B: Montelukast in Pediatric Asthma
    sq_mont = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Montelukast",
            molecule_identified=True,
            target_indication="Pediatric Asthma",
        ),
        expanded_terms={"Pediatric Asthma": ["asthma"]},
    )
    doc_mont_addon = UnifiedDocument(
        title="Dupilumab as add-on to montelukast in severe pediatric asthma",
        abstract="Children with severe asthma inadequately controlled on montelukast received dupilumab...",
    )
    ra._compute_relevance(doc_mont_addon, sq_mont)
    assert doc_mont_addon.relevance_tier == 3
    assert doc_mont_addon.query_relevance_score == 0.60


@pytest.mark.anyio
async def test_ranking_agent_combines_eqs_and_relevance():
    """Verify that ranking agent preserves raw EQS and uses final_rank_score to prioritize direct evidence."""
    gemini_mock = MagicMock()
    gemini_mock.get_query_embedding = AsyncMock(return_value=[0.1] * 128)
    gemini_mock.get_embedding = AsyncMock(return_value=[0.1] * 128)
    gemini_mock.batch_get_embeddings = AsyncMock(return_value=[[0.1] * 128, [0.1] * 128])
    gemini_mock.classify_study_type = AsyncMock(return_value="rct")
    gemini_mock.generate_json = AsyncMock(return_value={})
    era = EvidenceRankingAgent(gemini=gemini_mock)
    
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="NAFLD",
        ),
    )
    
    # Doc A: Indirect study with high raw study quality (e.g. meta-analysis of diet in NAFLD)
    doc_a = UnifiedDocument(
        doc_id="doc_a",
        title="Meta-analysis of Dietary Interventions for NAFLD",
        study_type_raw="Meta-Analysis",
        publication_year=2023,
        citation_count=100,
        relevance_tier=4,
        query_relevance_score=0.40,
        relevance_label="Tier 4: Indication-Only Evidence",
    )
    
    # Doc B: Direct Phase 3 trial on Metformin for NAFLD with moderate raw citation count
    doc_b = UnifiedDocument(
        doc_id="doc_b",
        title="Phase 3 Randomized Controlled Trial of Metformin in NAFLD",
        study_type_raw="Phase 3 Clinical Trial",
        publication_year=2022,
        citation_count=20,
        relevance_tier=1,
        query_relevance_score=1.00,
        relevance_label="Tier 1: Direct Primary Evidence",
    )
    
    ranked = await era.process([doc_a, doc_b], sq)
    
    assert len(ranked) == 2
    # Direct doc (doc_b) should rank first because final_rank_score weighs query relevance
    assert ranked[0].doc_id == "doc_b"
    assert ranked[1].doc_id == "doc_a"
    
    # Both documents must retain their raw eqs_score and have final_rank_score calculated
    assert ranked[0].eqs_score > 0.0
    assert ranked[0].final_rank_score == pytest.approx(
        ranked[0].eqs_score * (0.35 + 0.65 * ranked[0].query_relevance_score), 0.01
    )
    assert ranked[1].final_rank_score == pytest.approx(
        ranked[1].eqs_score * (0.35 + 0.65 * ranked[1].query_relevance_score), 0.01
    )
    # Indirect document must NOT be discarded
    assert ranked[1].relevance_tier == 4


def test_comparison_mode_relevance():
    """Verify that multi-molecule comparison queries recognize both molecules as relevant."""
    ra = RetrievalAgent()
    
    sq = StructuredQuery(
        grounding=MoleculeGrounding(
            primary_molecule="Metformin",
            molecule_identified=True,
            target_indication="Type 2 Diabetes",
        ),
        comparison_mode=True,
        comparison_entities=["Berberine"],
    )
    
    doc_berberine = UnifiedDocument(
        title="Berberine versus Metformin in patients with Type 2 Diabetes",
        abstract="We compared the metabolic effects of berberine and metformin...",
    )
    ra._compute_relevance(doc_berberine, sq)
    assert doc_berberine.relevance_tier in (1, 2)
    assert doc_berberine.query_relevance_score >= 0.80


def test_truthful_provenance_generation():
    """Verify that provenance text accurately reflects only databases that contributed actual records."""
    gemini_mock = MagicMock()
    sa = SummarisationAgent(gemini=gemini_mock)
    
    # Case 1: Both PubMed and ClinicalTrials.gov
    docs_pm_ct = [
        RankedDocument(source=DocumentSource.PUBMED, title="PubMed Study", eqs_score=0.8),
        RankedDocument(source=DocumentSource.CLINICALTRIALS, title="NCT Study", eqs_score=0.7),
    ]
    prov1 = sa._build_provenance_description(docs_pm_ct)
    assert "ClinicalTrials.gov" in prov1
    assert "PubMed" in prov1
    assert "DrugBank" not in prov1
    assert "Patent" not in prov1
    
    # Case 2: Only PubMed
    docs_pm_only = [
        RankedDocument(source=DocumentSource.PUBMED, title="PubMed Study 1", eqs_score=0.8),
        RankedDocument(source=DocumentSource.PUBMED, title="PubMed Study 2", eqs_score=0.75),
    ]
    prov2 = sa._build_provenance_description(docs_pm_only)
    assert "PubMed" in prov2
    assert "ClinicalTrials.gov" not in prov2
    
    # Fallback summary check
    sq = StructuredQuery(
        grounding=MoleculeGrounding(primary_molecule="Metformin", target_indication="NAFLD")
    )
    summary = sa._fallback_summary(sq, 0.0, docs_pm_ct)
    assert "ClinicalTrials.gov" in summary.executive_summary
    assert "PubMed" in summary.executive_summary
    assert "Patent registries were not queried directly" in summary.patent_ip_landscape


@pytest.mark.anyio
async def test_rga_builds_evidence_cards_with_relevance():
    """Verify that RGA attaches tier and ranking fields to EvidenceCards and CSV export."""
    gemini_mock = MagicMock()
    gemini_mock.generate_json = AsyncMock(return_value={"response_text": "Executive response text", "follow_up_suggestions": ["Q1", "Q2", "Q3"]})
    
    rga = ResponseGenerationAgent(gemini=gemini_mock)
    
    ranked_docs = [
        RankedDocument(
            doc_id="doc-1",
            title="Metformin in NAFLD",
            authors=["Smith J"],
            eqs_score=0.85,
            final_rank_score=0.85,
            relevance_tier=1,
            relevance_label="Tier 1: Direct Primary Evidence",
            query_relevance_score=1.0,
            source=DocumentSource.PUBMED,
        ),
        RankedDocument(
            doc_id="doc-2",
            title="Dietary therapy in NAFLD",
            authors=["Johnson A"],
            eqs_score=0.88,
            final_rank_score=0.5368,
            relevance_tier=4,
            relevance_label="Tier 4: Indication-Only Evidence",
            query_relevance_score=0.4,
            source=DocumentSource.CLINICALTRIALS,
        ),
    ]
    
    cards = rga._build_evidence_cards(ranked_docs, ContradictionReport())
    assert len(cards) == 2
    assert cards[0].relevance_tier == 1
    assert cards[0].final_rank_score == 0.85
    assert cards[1].relevance_tier == 4
    assert cards[1].final_rank_score == 0.5368
    
    csv_rows = rga._generate_csv_rows(ranked_docs)
    assert len(csv_rows) == 2
    assert csv_rows[0]["Relevance Tier"] == 1
    assert csv_rows[0]["Final Rank Score"] == 0.85
    assert csv_rows[1]["Relevance Tier"] == 4
    assert csv_rows[1]["Final Rank Score"] == 0.5368
