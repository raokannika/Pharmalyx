import unittest
from app.agents.cda import ContradictionDetectionAgent, ContradictionDetectionService, detect_contradictions
from app.agents.era.agent import rank_evidence
from app.agents.qua.agent import understand_query
from app.agents.ra.agent import retrieve_evidence
from app.models.common import NLIRelationship, SourceType
from app.models.contradiction import ContradictionAnalysisResult, ContradictionItem
from app.models.evidence import EvidenceRecord
from app.models.ranking import EvidenceRankingResult, RankedEvidenceItem


class TestContradictionDetectionAgent(unittest.TestCase):

    def setUp(self):
        # Item 1: Positive finding on efficacy
        self.rec1 = EvidenceRecord(
            title="Metformin demonstrates efficacy and significant reduction in disease progression",
            source=SourceType.PUBMED,
            identifier="PMID:POS01",
            abstract_content="Positive therapeutic outcome and neuroprotective efficacy observed.",
        )
        # Item 2: Negative/contradictory finding on same topic
        self.rec2 = EvidenceRecord(
            title="Metformin fails to show efficacy and causes adverse treatment risk",
            source=SourceType.PUBMED,
            identifier="PMID:NEG02",
            abstract_content="Ineffective treatment showing lack of efficacy and adverse toxic effects.",
        )
        # Item 3: Neutral/different topic finding
        self.rec3 = EvidenceRecord(
            title="Pharmacokinetic profile of compound in healthy volunteers",
            source=SourceType.DRUGBANK,
            identifier="DB0099",
            abstract_content="Metabolic clearance rate and plasma half-life values.",
        )

        item1 = RankedEvidenceItem(
            evidence=self.rec1,
            semantic_similarity=0.9,
            impact_factor=3.5,
            recency_score=0.9,
            citation_score=50.0,
            study_type_score=0.9,
            eqs=0.85,
            ranking_position=1,
        )
        item2 = RankedEvidenceItem(
            evidence=self.rec2,
            semantic_similarity=0.85,
            impact_factor=3.5,
            recency_score=0.85,
            citation_score=30.0,
            study_type_score=0.7,
            eqs=0.75,
            ranking_position=2,
        )
        item3 = RankedEvidenceItem(
            evidence=self.rec3,
            semantic_similarity=0.3,
            impact_factor=3.0,
            recency_score=0.9,
            citation_score=80.0,
            study_type_score=0.5,
            eqs=0.70,
            ranking_position=3,
        )

        self.ranking_result = EvidenceRankingResult(
            query_id="q-cda-test-100",
            ranked_items=[item1, item2, item3],
        )

    def test_1_cda_agent_facade_functionality(self):
        """Test ContradictionDetectionAgent class facade."""
        agent = ContradictionDetectionAgent()
        res = agent.detect(self.ranking_result)
        self.assertIsInstance(res, ContradictionAnalysisResult)

    def test_2_cda_service_functionality(self):
        """Test ContradictionDetectionService process."""
        service = ContradictionDetectionService()
        res = service.detect_contradictions(self.ranking_result)
        self.assertIsInstance(res, ContradictionAnalysisResult)

    def test_3_correct_input_type(self):
        """Test function accepts EvidenceRankingResult and sets query_id correctly."""
        res = detect_contradictions(self.ranking_result)
        self.assertEqual(res.query_id, "q-cda-test-100")

    def test_4_correct_output_type(self):
        """Test output is ContradictionAnalysisResult containing ContradictionItem entries."""
        res = detect_contradictions(self.ranking_result)
        self.assertIsInstance(res, ContradictionAnalysisResult)
        for item in res.contradictions:
            self.assertIsInstance(item, ContradictionItem)

    def test_5_supporting_evidence_relationship(self):
        """Test two supportive positive evidence items classify as ENTAILMENT."""
        rec_a = EvidenceRecord(
            title="Metformin improves efficacy and positive outcomes in trials",
            identifier="ID:POS_A",
        )
        rec_b = EvidenceRecord(
            title="Metformin treatment demonstrates efficacy and positive therapeutic response",
            identifier="ID:POS_B",
        )
        items = [
            RankedEvidenceItem(evidence=rec_a, ranking_position=1),
            RankedEvidenceItem(evidence=rec_b, ranking_position=2),
        ]
        res = detect_contradictions(EvidenceRankingResult(query_id="q-supp", ranked_items=items))
        self.assertEqual(len(res.contradictions), 1)
        self.assertEqual(res.contradictions[0].nli_relationship, NLIRelationship.ENTAILMENT)
        self.assertFalse(res.high_risk_flag)

    def test_6_contradicting_evidence_relationship(self):
        """Test opposing positive vs negative evidence items classify as CONTRADICTION."""
        res = detect_contradictions(self.ranking_result)
        # Pair (item1, item2) has opposing sentiment on metformin efficacy
        c_pair = res.contradictions[0]
        self.assertEqual(c_pair.nli_relationship, NLIRelationship.CONTRADICTION)
        self.assertGreaterEqual(c_pair.contradiction_probability, 0.5)
        self.assertTrue(res.high_risk_flag)

    def test_7_neutral_undetermined_relationship(self):
        """Test unrelated evidence topics classify as NEUTRAL."""
        rec_x = EvidenceRecord(title="Cardiovascular safety in hypertension cohort", identifier="ID:X")
        rec_y = EvidenceRecord(title="Chemical synthesis pathway of biguanide derivatives", identifier="ID:Y")
        items = [
            RankedEvidenceItem(evidence=rec_x, ranking_position=1),
            RankedEvidenceItem(evidence=rec_y, ranking_position=2),
        ]
        res = detect_contradictions(EvidenceRankingResult(query_id="q-neut", ranked_items=items))
        self.assertEqual(len(res.contradictions), 1)
        self.assertEqual(res.contradictions[0].nli_relationship, NLIRelationship.NEUTRAL)

    def test_8_multiple_evidence_records(self):
        """Test pairwise processing of N evidence records produces N*(N-1)/2 pairs."""
        res = detect_contradictions(self.ranking_result)
        # 3 items produce 3*2/2 = 3 pairs
        self.assertEqual(len(res.contradictions), 3)

    def test_9_contradiction_score_range(self):
        """Test contra_score and probabilities are strictly bounded between 0.0 and 1.0."""
        res = detect_contradictions(self.ranking_result)
        for c in res.contradictions:
            self.assertGreaterEqual(c.contra_score, 0.0)
            self.assertLessEqual(c.contra_score, 1.0)
            self.assertGreaterEqual(c.contradiction_probability, 0.0)
            self.assertLessEqual(c.contradiction_probability, 1.0)
            self.assertGreaterEqual(c.topic_overlap, 0.0)
            self.assertLessEqual(c.topic_overlap, 1.0)

    def test_10_empty_and_single_ranked_result(self):
        """Test handling of empty and 1-item ranking results without raising exceptions."""
        empty_res = detect_contradictions(EvidenceRankingResult(query_id="q-0", ranked_items=[]))
        self.assertEqual(len(empty_res.contradictions), 0)
        self.assertFalse(empty_res.high_risk_flag)

        single_item = RankedEvidenceItem(evidence=self.rec1, ranking_position=1)
        single_res = detect_contradictions(EvidenceRankingResult(query_id="q-1", ranked_items=[single_item]))
        self.assertEqual(len(single_res.contradictions), 0)
        self.assertFalse(single_res.high_risk_flag)

    def test_11_deterministic_behavior(self):
        """Test repeated execution on identical input produces exact same results."""
        res1 = detect_contradictions(self.ranking_result)
        res2 = detect_contradictions(self.ranking_result)

        self.assertEqual(res1.high_risk_flag, res2.high_risk_flag)
        self.assertEqual(len(res1.contradictions), len(res2.contradictions))
        for c1, c2 in zip(res1.contradictions, res2.contradictions):
            self.assertEqual(c1.nli_relationship, c2.nli_relationship)
            self.assertEqual(c1.contra_score, c2.contra_score)
            self.assertEqual(c1.contradiction_probability, c2.contradiction_probability)

    def test_12_no_mutation_of_original_evidence_ranking_result(self):
        """Test CDA does not mutate original EvidenceRankingResult or evidence items."""
        orig_count = len(self.ranking_result.ranked_items)
        orig_ids = [item.evidence.identifier for item in self.ranking_result.ranked_items]

        detect_contradictions(self.ranking_result)

        self.assertEqual(len(self.ranking_result.ranked_items), orig_count)
        self.assertEqual([item.evidence.identifier for item in self.ranking_result.ranked_items], orig_ids)

    def test_13_end_to_end_pipeline_integration(self):
        """Test executing QUA -> RA -> ERA -> CDA end-to-end."""
        sq = understand_query("Can Metformin treat Alzheimer's disease?")
        ra_res = retrieve_evidence(sq)
        era_res = rank_evidence(ra_res, query_keywords=sq.extracted_keywords)
        cda_res = detect_contradictions(era_res)

        self.assertIsInstance(cda_res, ContradictionAnalysisResult)
        self.assertEqual(cda_res.query_id, sq.query_id)


if __name__ == "__main__":
    unittest.main()
