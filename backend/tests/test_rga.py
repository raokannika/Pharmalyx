"""
Unit and Integration tests for Response Generation / Assembly Agent (RGA).
"""

import unittest
from app.agents.cda import detect_contradictions
from app.agents.era import rank_evidence
from app.agents.qua import understand_query
from app.agents.ra import retrieve_evidence
from app.agents.rga.agent import ResponseAgent, generate_response
from app.agents.rga.service import ResponseService
from app.agents.rga.utils import (
    build_citations,
    build_evidence_cards,
    format_bibtex_citations,
    format_csv_citations,
    generate_followup_queries,
    validate_report_for_export,
)
from app.agents.sa import synthesize_research
from app.models.common import MoleculeEntity, SourceType
from app.models.contradiction import ContradictionAnalysisResult, ContradictionItem
from app.models.evidence import EvidenceRecord, RetrievedEvidenceSet
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult, RankedEvidenceItem
from app.models.response import ReportValidationResult, ResearchResponse
from app.models.synthesis import ResearchSynthesis


class TestResponseGenerationAgent(unittest.TestCase):
    """Test suite for Phase 9 Response Generation / Assembly Agent (RGA)."""

    def setUp(self):
        self.sq = StructuredQuery(
            query_id="q-test-100",
            original_query="Can Metformin treat Alzheimer's disease?",
            intent="drug_repurposing",
            molecules=[MoleculeEntity(name="Metformin")],
            target_indication="Alzheimer's disease",
            extracted_keywords=["metformin", "alzheimers"],
        )

        self.ev1 = EvidenceRecord(
            identifier="NCT04567890",
            title="Phase 3 Trial of Metformin in Alzheimer's Patients",
            source=SourceType.CLINICAL_TRIALS,
            study_type="Phase 3 Clinical Trial",
            citation_count=15,
            publication_date="2023-11-01",
        )
        self.ev2 = EvidenceRecord(
            identifier="PMID:34567890",
            title="Metformin Neuroprotective Pathways in Alzheimer's Disease",
            source=SourceType.PUBMED,
            study_type="Preclinical / In Vitro Study",
            citation_count=45,
            publication_date="2023-05-12",
        )

        self.item1 = RankedEvidenceItem(
            evidence=self.ev1, ranking_position=1, eqs=0.78, semantic_similarity=0.85
        )
        self.item2 = RankedEvidenceItem(
            evidence=self.ev2, ranking_position=2, eqs=0.65, semantic_similarity=0.75
        )

        self.ranking_result = EvidenceRankingResult(
            query_id="q-test-100", ranked_items=[self.item1, self.item2]
        )

        self.contradiction_item = ContradictionItem(
            claim_1="[NCT04567890] Metformin demonstrates cognitive improvement",
            claim_2="[PMID:34567890] Metformin shows neutral cognitive effect",
            nli_relationship="ENTAILMENT",
            contradiction_probability=0.05,
            contra_score=0.0,
            alert_status=False,
        )

        self.contradiction_result = ContradictionAnalysisResult(
            query_id="q-test-100",
            contradictions=[self.contradiction_item],
            high_risk_flag=False,
        )

        self.synthesis = synthesize_research(
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )

    def test_1_rga_agent_facade_functionality(self):
        """Test ResponseAgent class facade and generate_response function."""
        agent = ResponseAgent()
        res = agent.generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertIsInstance(res, ResearchResponse)
        self.assertEqual(res.query_id, "q-test-100")

    def test_2_rga_service_functionality(self):
        """Test ResponseService assemble_response method."""
        service = ResponseService()
        res = service.assemble_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertIsInstance(res, ResearchResponse)
        self.assertTrue(len(res.final_answer) > 0)

    def test_3_correct_output_model_and_fields(self):
        """Test assembled output is a valid ResearchResponse with expected top-level fields."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertIsInstance(res.structured_synthesis, ResearchSynthesis)
        self.assertIsInstance(res.evidence_summary, list)
        self.assertIsInstance(res.contradiction_alerts, list)
        self.assertIsInstance(res.citations, list)
        self.assertIsInstance(res.evidence_cards, list)
        self.assertIsInstance(res.suggested_followups, list)
        self.assertIsInstance(res.strategic_decision, str)
        self.assertIsInstance(res.validation_result, ReportValidationResult)

    def test_4_molecule_grounding_and_target_indication_preservation(self):
        """Test primary molecule and target indication are preserved in assembled response."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertIn("Metformin", res.final_answer)
        self.assertIn("Alzheimer's disease", res.final_answer)

    def test_5_evidence_cards_generation_and_fields(self):
        """Test evidence cards are properly generated with rank, eqs, and metadata."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertEqual(len(res.evidence_cards), 2)
        card1 = res.evidence_cards[0]
        self.assertEqual(card1["ranking_position"], 1)
        self.assertEqual(card1["eqs"], 0.78)
        self.assertEqual(card1["identifier"], "NCT04567890")
        self.assertEqual(card1["source"], "CLINICAL_TRIALS")

    def test_6_evidence_identifiers_preservation(self):
        """Test original evidence identifiers (NCT, PMID) are strictly preserved."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        identifiers = [c["identifier"] for c in res.evidence_cards]
        self.assertIn("NCT04567890", identifiers)
        self.assertIn("PMID:34567890", identifiers)

    def test_7_eqs_preservation_in_evidence_cards(self):
        """Test EQS scores are preserved across evidence cards."""
        cards = build_evidence_cards(self.ranking_result)
        self.assertEqual(cards[0]["eqs"], 0.78)
        self.assertEqual(cards[1]["eqs"], 0.65)

    def test_8_citation_preservation_and_formatters(self):
        """Test citation preservation and BibTeX/CSV export formatting."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertEqual(len(res.citations), 2)
        self.assertIn("bibtex", res.export_metadata)
        self.assertIn("csv", res.export_metadata)

        bibtex = format_bibtex_citations(res.citations)
        csv = format_csv_citations(res.citations)

        self.assertIn("@article{NCT04567890", bibtex)
        self.assertIn("NCT04567890,CLINICAL_TRIALS", csv)

    def test_9_contradiction_alerts_preservation(self):
        """Test contradiction alerts from CDA are preserved in final response."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertEqual(len(res.contradiction_alerts), 1)
        self.assertEqual(res.contradiction_alerts[0].nli_relationship, "ENTAILMENT")

    def test_10_no_go_caution_decision_preservation(self):
        """Test high-risk contradiction flags force NO-GO decision preservation from SA to RGA."""
        rec_pos = EvidenceRecord(
            title="Metformin demonstrates efficacy and improves cognitive outcomes in Alzheimer's disease",
            identifier="PMID:POS",
        )
        rec_neg = EvidenceRecord(
            title="Metformin fails to improve cognitive outcomes and causes adverse risks in Alzheimer's disease",
            identifier="PMID:NEG",
        )
        item_pos = RankedEvidenceItem(evidence=rec_pos, ranking_position=1, eqs=0.8)
        item_neg = RankedEvidenceItem(evidence=rec_neg, ranking_position=2, eqs=0.7)

        syn_ranking = EvidenceRankingResult(query_id="q-syn", ranked_items=[item_pos, item_neg])
        syn_cda = detect_contradictions(syn_ranking)
        syn_sa = synthesize_research(syn_ranking, syn_cda)
        syn_rga = generate_response(
            synthesis=syn_sa, ranking_result=syn_ranking, contradiction_result=syn_cda
        )

        self.assertIn("NO-GO", syn_rga.strategic_decision)
        self.assertIn("NO-GO", syn_rga.final_answer)

    def test_11_insufficient_evidence_preservation(self):
        """Test unsupported sections preserve explicit insufficient-evidence statement."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        self.assertEqual(
            res.structured_synthesis.patent_landscape,
            "Insufficient evidence available in the retrieved dataset.",
        )
        self.assertEqual(
            res.structured_synthesis.market_opportunity,
            "Insufficient evidence available in the retrieved dataset.",
        )

    def test_12_followup_queries_generation(self):
        """Test follow-up queries are generated dynamically based on context."""
        followups = generate_followup_queries(self.sq, self.synthesis, self.contradiction_result)
        self.assertTrue(len(followups) >= 3)
        self.assertTrue(any("Metformin" in f for f in followups))

    def test_13_pre_pdf_export_validation(self):
        """Test pre-PDF report validation logic correctly identifies complete reports."""
        res = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        val = validate_report_for_export(res, self.sq)
        self.assertTrue(val.is_valid)
        self.assertTrue(val.can_export_pdf)
        self.assertEqual(len(val.missing_fields), 0)

        # Invalid report case (empty executive summary)
        bad_synthesis = ResearchSynthesis(executive_summary="")
        bad_res = ResearchResponse(query_id="bad-q", structured_synthesis=bad_synthesis)
        bad_val = validate_report_for_export(bad_res)
        self.assertFalse(bad_val.is_valid)
        self.assertIn("executive_summary", bad_val.missing_fields)

    def test_14_empty_evidence_handling(self):
        """Test empty evidence dataset produces safe fallback response without exceptions."""
        empty_ranking = EvidenceRankingResult(query_id="q-empty", ranked_items=[])
        empty_sa = synthesize_research(empty_ranking)
        empty_res = generate_response(synthesis=empty_sa, ranking_result=empty_ranking)

        self.assertIsInstance(empty_res, ResearchResponse)
        self.assertEqual(len(empty_res.evidence_cards), 0)
        self.assertEqual(len(empty_res.citations), 0)
        self.assertEqual(empty_res.strategic_decision, "NO-GO (Insufficient Evidence)")

    def test_15_no_mutation_of_upstream_objects(self):
        """Test RGA does not mutate upstream SA, ERA, CDA, or QUA input objects."""
        s_count = len(self.ranking_result.ranked_items)
        c_count = len(self.contradiction_result.contradictions)

        generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )

        self.assertEqual(len(self.ranking_result.ranked_items), s_count)
        self.assertEqual(len(self.contradiction_result.contradictions), c_count)

    def test_16_deterministic_behavior(self):
        """Test repeated execution on identical inputs produces exact same output fields."""
        res1 = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )
        res2 = generate_response(
            synthesis=self.synthesis,
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
            structured_query=self.sq,
        )

        self.assertEqual(res1.final_answer, res2.final_answer)
        self.assertEqual(res1.strategic_decision, res2.strategic_decision)
        self.assertEqual(len(res1.evidence_cards), len(res2.evidence_cards))

    def test_17_end_to_end_pipeline_integration(self):
        """Test complete 6-agent pipeline execution: QUA -> RA -> ERA -> CDA -> SA -> RGA."""
        sq = understand_query("Can Metformin treat Alzheimer's disease?")
        ra_res = retrieve_evidence(sq)
        era_res = rank_evidence(ra_res, query_keywords=sq.extracted_keywords)
        cda_res = detect_contradictions(era_res)
        sa_res = synthesize_research(era_res, cda_res, sq)
        rga_res = generate_response(sa_res, era_res, cda_res, sq)

        self.assertIsInstance(rga_res, ResearchResponse)
        self.assertTrue(len(rga_res.final_answer) > 0)
        self.assertTrue(len(rga_res.evidence_cards) > 0)
        self.assertTrue(len(rga_res.citations) > 0)
        self.assertTrue(rga_res.validation_result.is_valid)


if __name__ == "__main__":
    unittest.main()
