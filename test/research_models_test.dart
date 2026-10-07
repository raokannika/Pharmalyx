import 'package:flutter_test/flutter_test.dart';
import 'package:pharmalyx_app/models/research_models.dart';

void main() {
  group('Research Models Edge Cases & Serialization Tests', () {
    test('PharmalyxQueryResponse parses null/empty payload safely with sensible defaults', () {
      final response = PharmalyxQueryResponse.fromJson({});

      expect(response.primaryMolecule, 'Unspecified Molecule');
      expect(response.targetIndication, 'Unspecified Indication');
      expect(response.mainSummary, '');
      expect(response.evidenceStrength, 'Moderate');
      expect(response.evidenceCards, isEmpty);
      expect(response.contradictionAlerts, isEmpty);
      expect(response.keyFindings, isEmpty);
    });

    test('PharmalyxQueryResponse parses complete nested JSON with full fidelity', () {
      final fullJson = {
        'session_id': 'sess-001',
        'query_id': 'q-001',
        'primary_molecule': 'Metformin',
        'molecule_identified': true,
        'target_indication': "Alzheimer's Disease",
        'main_summary': 'Neuroprotective potential observed in preclinical trials.',
        'evidence_strength': 'High',
        'evidence_strength_rationale': 'Strong mechanistic evidence and favorable safety profile.',
        'is_valid_for_pdf': true,
        'bibtex': '@article{zhang2024, title={Metformin}}',
        'evidence_cards': [
          {
            'doc_id': 'PMID:998877',
            'title': 'Metformin Reduces Amyloid Beta',
            'authors_short': 'Zhang et al.',
            'journal': 'Neurobiology of Aging',
            'year': 2024,
            'pmid': '998877',
            'doi': '10.1016/j.neurobiolaging.2024.01.002',
            'url': 'https://pubmed.ncbi.nlm.nih.gov/998877/',
            'abstract_excerpt': 'Metformin treatment resulted in reduced plaque accumulation.',
            'study_type': 'Preclinical Trial',
            'eqs_score': 0.91,
            'source': 'pubmed',
            'has_contradiction': true,
            'contradiction_badge': 'Efficacy Debate',
          }
        ],
        'contradiction_alerts': [
          {
            'alert_id': 'c-1',
            'severity': 'high',
            'entity': 'Cognitive Outcomes',
            'headline': 'Mixed results in human trials',
            'claim_1_excerpt': 'Significant cognitive improvement observed.',
            'claim_1_source': 'Study A',
            'claim_2_excerpt': 'No significant difference compared to placebo.',
            'claim_2_source': 'Study B',
            'contra_score': 0.78,
            'explanation': 'Differences in patient cohort age and baseline severity.',
          }
        ],
        'key_findings': [
          {
            'finding': 'Decreased tau phosphorylation',
            'citation': 'Zhang et al. (2024)',
            'evidence_level': 'High',
          }
        ],
        'recommended_readings': [
          {
            'title': 'Targeting AMPK in AD',
            'citation': 'Smith et al. (2023)',
            'justification': 'Essential review on the mechanism of action.',
          }
        ],
        'evidence_summary': {
          'executive_summary': 'Promising repurposing candidate.',
          'molecule_overview': 'Biguanide antidiabetic agent.',
          'clinical_evidence_synthesis': 'Phase 2 trials ongoing.',
          'final_decision_recommendation': 'Advance to Phase 2b repurposing study.',
        }
      };

      final response = PharmalyxQueryResponse.fromJson(fullJson);

      expect(response.sessionId, 'sess-001');
      expect(response.primaryMolecule, 'Metformin');
      expect(response.moleculeIdentified, isTrue);
      expect(response.evidenceStrength, 'High');
      expect(response.evidenceCards.length, 1);

      final card = response.evidenceCards.first;
      expect(card.docId, 'PMID:998877');
      expect(card.title, 'Metformin Reduces Amyloid Beta');
      expect(card.hasContradiction, isTrue);
      expect(card.contradictionBadge, 'Efficacy Debate');

      expect(response.contradictionAlerts.length, 1);
      final contra = response.contradictionAlerts.first;
      expect(contra.severity, 'high');
      expect(contra.contraScore, 0.78);

      expect(response.keyFindings.length, 1);
      expect(response.recommendedReadings.length, 1);
      expect(response.evidenceSummary.executive_summary, 'Promising repurposing candidate.');
    });

    test('PharmalyxEvidenceCard citation formatting formats various combinations accurately', () {
      // 1. Full metadata
      final fullCard = PharmalyxEvidenceCard(
        docId: 'c1',
        title: 'Montelukast in Asthma',
        authorsShort: 'Williams et al',
        journal: 'New England Journal of Medicine',
        year: 2023,
        pmid: '34567890',
        doi: '10.1056/NEJMoa2301111',
        url: 'https://nejm.org/article',
        abstractExcerpt: 'Trial details...',
        studyType: 'Randomized Controlled Trial',
        eqsScore: 0.95,
        eqsComponents: EQSComponents(),
        source: 'pubmed',
        hasContradiction: false,
      );
      final cit1 = fullCard.toFormattedCitation();
      expect(cit1, contains('Williams et al.'));
      expect(cit1, contains('(2023).'));
      expect(cit1, contains('Montelukast in Asthma.'));
      expect(cit1, contains('New England Journal of Medicine.'));
      expect(cit1, contains('PMID: 34567890'));

      // 2. Missing year and journal, only title and URL
      final minimalCard = PharmalyxEvidenceCard(
        docId: 'c2',
        title: 'DrugBank Montelukast Entry',
        authorsShort: '',
        journal: '',
        year: 0,
        url: 'https://go.drugbank.com/drugs/DB00471',
        abstractExcerpt: '',
        studyType: 'Database',
        eqsScore: 0.70,
        eqsComponents: EQSComponents(),
        source: 'drugbank',
        hasContradiction: false,
      );
      final cit2 = minimalCard.toFormattedCitation();
      expect(cit2, contains('DrugBank Montelukast Entry.'));
      expect(cit2, contains('https://go.drugbank.com/drugs/DB00471'));
    });

    test('toJson and fromJson cycle preserves data integrity', () {
      final card = PharmalyxEvidenceCard(
        docId: 'doc-99',
        title: 'Preservation Test Title',
        authorsShort: 'Author A',
        journal: 'Journal J',
        year: 2022,
        pmid: '12345',
        doi: '10.1000/182',
        url: 'https://example.com',
        abstractExcerpt: 'Excerpt text',
        studyType: 'Review',
        eqsScore: 0.75,
        eqsComponents: EQSComponents(recency: 0.8),
        source: 'clinicaltrials',
        hasContradiction: false,
      );

      final json = card.toJson();
      final revived = PharmalyxEvidenceCard.fromJson(json);

      expect(revived.docId, card.docId);
      expect(revived.title, card.title);
      expect(revived.authorsShort, card.authorsShort);
      expect(revived.journal, card.journal);
      expect(revived.year, card.year);
      expect(revived.pmid, card.pmid);
      expect(revived.eqsScore, card.eqsScore);
    });

    test('PharmalyxEvidenceSummary handles string JSON and list formats gracefully', () {
      final summaryFromString = PharmalyxEvidenceSummary.fromJson(
        '{"executive_summary": "Direct JSON string summary"}'
      );
      expect(summaryFromString.executive_summary, 'Direct JSON string summary');

      final summaryFromPlain = PharmalyxEvidenceSummary.fromJson('Just a plain string summary');
      expect(summaryFromPlain.executive_summary, 'Just a plain string summary');
    });
  });
}
