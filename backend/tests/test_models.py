import unittest
from pydantic import ValidationError

from app.models.common import SourceType, NLIRelationship, Citation, MoleculeEntity
from app.models.query import StructuredQuery
from app.models.evidence import EvidenceRecord, RetrievedEvidenceSet
from app.models.ranking import RankedEvidenceItem, EvidenceRankingResult
from app.models.contradiction import ContradictionItem, ContradictionAnalysisResult
from app.models.synthesis import ResearchSynthesis
from app.models.response import ResearchResponse


class TestPydanticModels(unittest.TestCase):

    def test_valid_query_model(self):
        query = StructuredQuery(
            original_query="What is the efficacy of Metformin in Type 2 Diabetes?",
            intent="efficacy_analysis",
            molecules=[MoleculeEntity(name="Metformin", cas_number="657-24-9")],
            target_indication="Type 2 Diabetes",
        )
        self.assertIsNotNone(query.query_id)
        self.assertEqual(query.original_query, "What is the efficacy of Metformin in Type 2 Diabetes?")
        self.assertEqual(len(query.molecules), 1)

    def test_invalid_query_model_empty_query(self):
        with self.assertRaises(ValidationError):
            StructuredQuery(original_query="   ")

    def test_valid_evidence_model(self):
        record = EvidenceRecord(
            title="Metformin and Cardiovascular Outcomes",
            source=SourceType.PUBMED,
            identifier="PMID:12345678",
            abstract_content="Sample abstract text on cardiovascular benefits...",
            authors=["Smith J", "Doe A"],
            citation_count=45,
            study_type="RCT",
        )
        evidence_set = RetrievedEvidenceSet(query_id="q-101", records=[record], total_retrieved=1)
        self.assertEqual(evidence_set.total_retrieved, 1)
        self.assertEqual(evidence_set.records[0].identifier, "PMID:12345678")

    def test_invalid_evidence_model_negative_citation(self):
        with self.assertRaises(ValidationError):
            EvidenceRecord(
                title="Test Paper",
                identifier="PMID:000",
                citation_count=-5,
            )

    def test_valid_ranking_model(self):
        record = EvidenceRecord(title="Clinical Trial of Metformin", identifier="NCT0001")
        item = RankedEvidenceItem(
            evidence=record,
            semantic_similarity=0.92,
            impact_factor=15.4,
            recency_score=0.85,
            citation_score=120.0,
            study_type_score=0.9,
            eqs=0.88,
            ranking_position=1,
        )
        result = EvidenceRankingResult(query_id="q-101", ranked_items=[item])
        self.assertEqual(result.ranked_items[0].ranking_position, 1)
        self.assertEqual(result.ranked_items[0].eqs, 0.88)

    def test_invalid_ranking_model_out_of_range_score(self):
        record = EvidenceRecord(title="Test", identifier="ID1")
        with self.assertRaises(ValidationError):
            RankedEvidenceItem(
                evidence=record,
                semantic_similarity=1.5,  # > 1.0 invalid
                ranking_position=1,
            )

    def test_valid_contradiction_model(self):
        item = ContradictionItem(
            claim_1="Metformin reduces cardiovascular mortality by 15%.",
            claim_2="Metformin shows no significant reduction in cardiovascular mortality.",
            nli_relationship=NLIRelationship.CONTRADICTION,
            contradiction_probability=0.89,
            topic_overlap=0.95,
            contra_score=0.84,
            alert_status=True,
        )
        analysis = ContradictionAnalysisResult(query_id="q-101", contradictions=[item], high_risk_flag=True)
        self.assertTrue(analysis.high_risk_flag)
        self.assertEqual(analysis.contradictions[0].contra_score, 0.84)

    def test_invalid_contradiction_model_probability(self):
        with self.assertRaises(ValidationError):
            ContradictionItem(
                claim_1="Claim A",
                claim_2="Claim B",
                contradiction_probability=-0.1,  # < 0 invalid
            )

    def test_valid_synthesis_model(self):
        synthesis = ResearchSynthesis(
            executive_summary="Metformin is a primary first-line therapy.",
            molecule_overview="Biguanide class antihyperglycemic agent.",
            strategic_decision_go_no_go="GO",
        )
        self.assertEqual(synthesis.executive_summary, "Metformin is a primary first-line therapy.")
        self.assertEqual(synthesis.strategic_decision_go_no_go, "GO")

    def test_valid_response_model(self):
        response = ResearchResponse(
            query_id="q-101",
            final_answer="Comprehensive synthesis of Metformin evidence.",
            structured_synthesis=ResearchSynthesis(executive_summary="Summary text"),
            citations=[Citation(id="c1", source_type=SourceType.PUBMED, identifier="PMID:123", title="Paper Title")],
        )
        self.assertEqual(response.query_id, "q-101")
        self.assertEqual(len(response.citations), 1)


if __name__ == "__main__":
    unittest.main()
