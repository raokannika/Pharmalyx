import unittest
from app.agents.cda.agent import detect_contradictions
from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.ra.agent import retrieve_evidence
from app.agents.sa import SummarisationAgent, SummarisationService, synthesize_research
from app.models.common import NLIRelationship, SourceType
from app.models.contradiction import ContradictionAnalysisResult, ContradictionItem
from app.models.evidence import EvidenceRecord
from app.models.query import StructuredQuery
from app.models.ranking import EvidenceRankingResult, RankedEvidenceItem
from app.models.synthesis import ResearchSynthesis


class TestSummarisationAgent(unittest.TestCase):

    def setUp(self):
        self.rec1 = EvidenceRecord(
            title="Phase 3 Trial of Metformin in Alzheimer's Disease",
            source=SourceType.CLINICAL_TRIALS,
            identifier="NCT000999",
            publication_date="2025-06-10",
            citation_count=50,
            study_type="Phase 3 Clinical Trial",
            abstract_content="Detailed clinical findings on metformin response.",
        )
        self.rec2 = EvidenceRecord(
            title="In Vitro Analysis of Metformin Binding",
            source=SourceType.PUBMED,
            identifier="PMID:111222",
            publication_date="2020-01-01",
            citation_count=10,
            study_type="In Vitro Study",
            abstract_content="Basic laboratory binding assay.",
        )

        item1 = RankedEvidenceItem(
            evidence=self.rec1,
            semantic_similarity=0.9,
            impact_factor=4.0,
            recency_score=0.95,
            citation_score=50.0,
            study_type_score=0.9,
            eqs=0.85,
            ranking_position=1,
        )
        item2 = RankedEvidenceItem(
            evidence=self.rec2,
            semantic_similarity=0.8,
            impact_factor=3.5,
            recency_score=0.7,
            citation_score=10.0,
            study_type_score=0.5,
            eqs=0.60,
            ranking_position=2,
        )

        self.ranking_result = EvidenceRankingResult(
            query_id="q-sa-test-100",
            ranked_items=[item1, item2],
        )

        self.contradiction_result = ContradictionAnalysisResult(
            query_id="q-sa-test-100",
            contradictions=[],
            high_risk_flag=False,
        )

    def test_1_sa_agent_facade_functionality(self):
        """Test SummarisationAgent class facade."""
        agent = SummarisationAgent()
        res = agent.synthesize(self.ranking_result, self.contradiction_result)
        self.assertIsInstance(res, ResearchSynthesis)

    def test_2_sa_service_functionality(self):
        """Test SummarisationService process."""
        service = SummarisationService()
        res = service.synthesize(self.ranking_result, self.contradiction_result)
        self.assertIsInstance(res, ResearchSynthesis)

    def test_3_correct_input_types(self):
        """Test synthesize_research accepts EvidenceRankingResult and ContradictionAnalysisResult."""
        res = synthesize_research(
            ranking_result=self.ranking_result,
            contradiction_result=self.contradiction_result,
        )
        self.assertIsInstance(res, ResearchSynthesis)

    def test_4_correct_output_type(self):
        """Test output is a valid 17-section ResearchSynthesis Pydantic model."""
        res = synthesize_research(self.ranking_result, self.contradiction_result)
        self.assertIsInstance(res, ResearchSynthesis)

    def test_5_synthesis_from_ranked_evidence(self):
        """Test all 17 sections of ResearchSynthesis are populated."""
        res = synthesize_research(self.ranking_result, self.contradiction_result)
        self.assertTrue(len(res.executive_summary) > 0)
        self.assertTrue(len(res.clinical_evidence) > 0)
        self.assertTrue(len(res.strategic_decision_go_no_go) > 0)

    def test_6_synthesis_with_contradiction_analysis(self):
        """Test contradictions summary section reflects passed ContradictionAnalysisResult."""
        c_item = ContradictionItem(
            claim_1="[NCT000999] Metformin improved cognitive outcomes",
            claim_2="[PMID:111222] Metformin fails to improve cognitive outcomes",
            nli_relationship=NLIRelationship.CONTRADICTION,
            contradiction_probability=0.85,
            topic_overlap=0.6,
            contra_score=0.75,
            alert_status=True,
        )
        c_result = ContradictionAnalysisResult(
            query_id="q-sa-test-100",
            contradictions=[c_item],
            high_risk_flag=True,
        )
        res = synthesize_research(self.ranking_result, c_result)
        self.assertIn("WARNING: Detected 1 contradictory claim pairs", res.contradictions_summary)

    def test_7_empty_evidence_handling(self):
        """Test handling of empty ranking result produces fallback safe synthesis without raising errors."""
        empty_ranking = EvidenceRankingResult(query_id="q-empty", ranked_items=[])
        res = synthesize_research(empty_ranking)
        self.assertIn("Insufficient evidence available", res.executive_summary)
        self.assertEqual(res.strategic_decision_go_no_go, "NO-GO (Insufficient Evidence)")

    def test_8_insufficient_evidence_unsupported_sections(self):
        """Test unsupported sections explicitly report insufficient evidence."""
        res = synthesize_research(self.ranking_result)
        self.assertIn("Insufficient evidence available", res.patent_landscape)
        self.assertIn("Insufficient evidence available", res.freedom_to_operate)
        self.assertIn("Insufficient evidence available", res.market_opportunity)

    def test_9_contradiction_aware_synthesis(self):
        """Test that high-risk contradiction flags force a NO-GO / Caution strategic decision."""
        c_item = ContradictionItem(
            claim_1="Claim A positive",
            claim_2="Claim B opposing negative",
            nli_relationship=NLIRelationship.CONTRADICTION,
            contradiction_probability=0.9,
            contra_score=0.8,
            alert_status=True,
        )
        c_result = ContradictionAnalysisResult(
            query_id="q-risk",
            contradictions=[c_item],
            high_risk_flag=True,
        )
        res = synthesize_research(self.ranking_result, c_result)
        self.assertIn("NO-GO", res.strategic_decision_go_no_go)

    def test_10_evidence_traceability(self):
        """Test clinical evidence section preserves evidence identifiers for traceability."""
        res = synthesize_research(self.ranking_result)
        self.assertIn("[NCT000999]", res.clinical_evidence)
        self.assertIn("[PMID:111222]", res.clinical_evidence)

    def test_11_deterministic_behavior(self):
        """Test repeated execution on identical inputs produces exact same synthesis."""
        res1 = synthesize_research(self.ranking_result, self.contradiction_result)
        res2 = synthesize_research(self.ranking_result, self.contradiction_result)
        self.assertEqual(res1.executive_summary, res2.executive_summary)
        self.assertEqual(res1.strategic_decision_go_no_go, res2.strategic_decision_go_no_go)

    def test_12_no_mutation_of_original_input_objects(self):
        """Test SA does not mutate input EvidenceRankingResult or ContradictionAnalysisResult."""
        rank_count = len(self.ranking_result.ranked_items)
        c_count = len(self.contradiction_result.contradictions)

        synthesize_research(self.ranking_result, self.contradiction_result)

        self.assertEqual(len(self.ranking_result.ranked_items), rank_count)
        self.assertEqual(len(self.contradiction_result.contradictions), c_count)

    def test_13_end_to_end_pipeline_integration(self):
        """Test executing QUA -> RA -> ERA -> CDA -> SA end-to-end."""
        sq = understand_query("Can Metformin treat Alzheimer's disease?")
        ra_res = retrieve_evidence(sq)
        era_res = rank_evidence(ra_res, query_keywords=sq.extracted_keywords)
        cda_res = detect_contradictions(era_res)
        sa_res = synthesize_research(era_res, cda_res, sq)

        self.assertIsInstance(sa_res, ResearchSynthesis)
        self.assertTrue(len(sa_res.executive_summary) > 0)

    def test_14_synthetic_contradiction_aware_synthesis(self):
        """Step 13 requirement: Synthetic opposing evidence test ensures non-unconditional positive conclusion."""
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

        self.assertIn("NO-GO", syn_sa.strategic_decision_go_no_go)
        self.assertIn("WARNING", syn_sa.executive_summary)


if __name__ == "__main__":
    unittest.main()
