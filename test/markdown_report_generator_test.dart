import 'package:flutter_test/flutter_test.dart';
import 'package:pharmalyx_app/models/research_models.dart';
import 'package:pharmalyx_app/utils/markdown_report_generator.dart';

void main() {
  group('MarkdownReportGenerator Tests', () {
    test('Generates full Markdown report with all sections present', () {
      final resp = PharmalyxQueryResponse(
        primaryMolecule: 'Montelukast',
        targetIndication: 'Asthma',
        moleculeIdentified: true,
        responseText: 'Comprehensive analysis of montelukast in asthma.',
        intentLabel: 'Drug Repurposing',
        entityLabels: ['Montelukast', 'Asthma'],
        evidenceCards: [
          PharmalyxEvidenceCard(
            docId: 'PMID:12345678',
            title: 'Efficacy of Montelukast in Pediatric Asthma Patients',
            authorsShort: 'Smith J et al.',
            journal: 'JAMA Pediatrics',
            year: 2023,
            pmid: '12345678',
            doi: '10.1001/jamapediatrics.2023.01',
            url: 'https://pubmed.ncbi.nlm.nih.gov/12345678/',
            abstractExcerpt: 'Montelukast showed significant improvement in FEV1.',
            studyType: 'Meta-Analysis / Systematic Review',
            eqsScore: 0.92,
            eqsComponents: EQSComponents.fromJson({}),
            source: 'pubmed',
            hasContradiction: false,
          ),
        ],
        contradictionAlerts: [
          PharmalyxContradictionAlert(
            alertId: 'CA-101',
            severity: 'high',
            entity: 'Neuropsychiatric events',
            headline: 'Conflicting safety profiles in pediatric trials',
            claim1Excerpt: 'No neuropsychiatric signals observed in cohort A.',
            claim1Source: 'Smith 2023',
            claim2Excerpt: 'Elevated anxiety reported in cohort B.',
            claim2Source: 'FDA 2020 Boxed Warning',
            contraScore: 0.88,
            explanation: 'Differences likely stem from pediatric sub-population vulnerability.',
            endpoint: 'Neuropsychiatric adverse events in pediatric vs general population',
            differenceSummary: 'Smith 2023 evaluated adult cohort; FDA evaluated pediatric surveillance',
            conflictNature: 'Apparent divergence attributable to pediatric population susceptibility',
          ),
        ],
        followUpSuggestions: ['Evaluate long-term pediatric safety profiles'],
        evidenceStrength: 'High',
        evidenceStrengthRationale: 'Multiple randomized controlled trials and meta-analyses.',
        evidenceSummary: PharmalyxEvidenceSummary(
          executive_summary: 'Montelukast demonstrates strong efficacy in asthma control.',
          molecule_overview: 'Montelukast is an approved leukotriene receptor antagonist.',
          current_approved_uses: 'Prophylaxis and chronic treatment of asthma.',
          target_indication_analysis: 'Targeting pediatric and adult persistent asthma.',
          unmet_medical_need: 'Need for steroid-sparing oral controller medications.',
          clinical_evidence_synthesis: 'Aggregated clinical data demonstrates 22% reduction in exacerbations.',
          ongoing_completed_trials: 'NCT01234567 completed with positive endpoints.',
          patent_ip_landscape: 'Core patents expired; generic landscape active.',
          fto_considerations: 'Clear FTO for standard formulations.',
          market_opportunity: 'Global asthma therapeutics market exceed \$20B.',
          competitive_landscape: 'Competes with inhaled corticosteroids and biologics.',
          regulatory_feasibility: 'FDA approved; well-defined regulatory framework.',
          risks_limitations: 'Neuropsychiatric events reported under FDA Boxed Warning.',
          repurposing_opportunity_assessment: 'Strong feasibility with established safety baseline.',
          final_decision_recommendation: 'GO (Advance to clinical validation)',
        ),
        mainSummary: 'Montelukast is effective in asthma management.',
        keyFindings: [
          KeyFinding(
            finding: 'Statistically significant improvement in lung function',
            citation: 'Smith et al., 2023 [PMID: 12345678]',
            pmid: '12345678',
            evidenceLevel: 'High',
          ),
        ],
        studyPopulations: 'Pediatric and adult patients aged 6-65',
        methodologicalLimitations: 'Heterogeneity across observational cohorts',
        recommendedReadings: [
          RecommendedReading(
            title: 'Global Initiative for Asthma Guidelines',
            citation: 'GINA 2023',
            pmid: '37000000',
            justification: 'Foundational clinical guideline reference',
          ),
        ],
        sourceStatuses: {'pubmed': 'success', 'clinicaltrials': 'success'},
        totalSourcesRetrieved: 50,
        sourcesAnalysed: 25,
        processingTimeMs: 1420,
        sessionId: 'test-session-123',
        isValidForPdf: true,
        validationWarnings: [],
        bibtex: '@article{smith2023montelukast,\n  title={Efficacy of Montelukast},\n  author={Smith, J.},\n  year={2023}\n}',
      );

      final md = MarkdownReportGenerator.generate(resp);

      expect(md, contains('# Pharmalyx Research Intelligence Report'));
      expect(md, contains('**Primary Molecule**: Montelukast'));
      expect(md, contains('**Target Indication**: Asthma'));
      expect(md, contains('**Evidence Strength**: High'));
      expect(md, contains('## 1. Executive Summary'));
      expect(md, contains('Montelukast demonstrates strong efficacy in asthma control.'));
      expect(md, contains('## 2. Molecule Overview & Approved Uses'));
      expect(md, contains('## 4. Clinical Evidence & Key Findings'));
      expect(md, contains('Statistically significant improvement in lung function (Smith et al., 2023 [PMID: 12345678])'));
      expect(md, contains('### Study Populations & Cohorts'));
      expect(md, contains('Pediatric and adult patients aged 6-65'));
      expect(md, contains('### Methodological Limitations'));
      expect(md, contains('Heterogeneity across observational cohorts'));
      expect(md, contains('## 5. Contradictions & Safety Uncertainties'));
      expect(md, contains('⚠️ Conflicting safety profiles in pediatric trials'));
      expect(md, contains('**Compared Endpoint / Outcome**: Neuropsychiatric adverse events'));
      expect(md, contains('- **Finding 1 (Smith 2023)**: "No neuropsychiatric signals observed in cohort A."'));
      expect(md, contains('- **Finding 2 (FDA 2020 Boxed Warning)**: "Elevated anxiety reported in cohort B."'));
      expect(md, contains('- **Study Differences & Context**: Smith 2023 evaluated adult cohort; FDA evaluated pediatric surveillance'));
      expect(md, contains('- **Conflict Assessment**: Apparent divergence attributable to pediatric population susceptibility'));
      expect(md, contains('### Safety & Risk Considerations'));
      expect(md, contains('Neuropsychiatric events reported under FDA Boxed Warning.'));
      expect(md, contains('## 9. Ranked Evidence Table (1 Sources)'));
      expect(md, contains('| 1 | [Efficacy of Montelukast in Pediatric Asthma Patients](https://pubmed.ncbi.nlm.nih.gov/12345678/) | Smith J et al. | 2023 | PUBMED | Meta-Analysis / Systematic Review | 0.920 | 12345678 |'));
      expect(md, contains('```bibtex'));
      expect(md, contains('@article{smith2023montelukast'));
      expect(md, isNot(contains('null')));
      expect(md, isNot(contains('Instance of')));
    });

    test('Generates valid Markdown with empty evidence and reports insufficient evidence for contradictions', () {
      final resp = PharmalyxQueryResponse(
        primaryMolecule: 'Aspirin',
        targetIndication: 'Pain',
        moleculeIdentified: true,
        responseText: 'Aspirin summary.',
        intentLabel: 'Research',
        entityLabels: [],
        evidenceCards: [],
        contradictionAlerts: [],
        followUpSuggestions: [],
        evidenceStrength: 'Moderate',
        evidenceStrengthRationale: 'Standard evidence profile',
        evidenceSummary: PharmalyxEvidenceSummary(),
        mainSummary: 'Aspirin main summary.',
        keyFindings: [],
        studyPopulations: '',
        methodologicalLimitations: '',
        recommendedReadings: [],
        sourceStatuses: {},
        totalSourcesRetrieved: 0,
        sourcesAnalysed: 0,
        processingTimeMs: 0,
        sessionId: 'session-456',
        isValidForPdf: true,
        validationWarnings: [],
        bibtex: '',
      );

      final md = MarkdownReportGenerator.generate(resp);

      expect(md, contains('# Pharmalyx Research Intelligence Report'));
      expect(md, contains('**Primary Molecule**: Aspirin'));
      expect(md, contains('**Target Indication**: Pain'));
      expect(md, contains('Available evidence is insufficient to establish a contradiction'));
      expect(md, isNot(contains('## 9. Ranked Evidence Table')));
      expect(md, isNot(contains('```bibtex')));
      expect(md, isNot(contains('null')));
    });

    test('Reports directional consistency when >= 2 sources and no contradictions', () {
      final card1 = PharmalyxEvidenceCard(
        docId: 'DOC-1',
        title: 'Study 1',
        authorsShort: 'Author A',
        journal: 'Journal A',
        year: 2023,
        pmid: '111',
        url: 'https://pubmed.ncbi.nlm.nih.gov/111/',
        abstractExcerpt: 'Abstract 1',
        studyType: 'RCT',
        eqsScore: 0.88,
        eqsComponents: EQSComponents.fromJson({}),
        source: 'pubmed',
        hasContradiction: false,
      );
      final card2 = PharmalyxEvidenceCard(
        docId: 'DOC-2',
        title: 'Study 2',
        authorsShort: 'Author B',
        journal: 'Journal B',
        year: 2024,
        pmid: '222',
        url: 'https://pubmed.ncbi.nlm.nih.gov/222/',
        abstractExcerpt: 'Abstract 2',
        studyType: 'RCT',
        eqsScore: 0.85,
        eqsComponents: EQSComponents.fromJson({}),
        source: 'pubmed',
        hasContradiction: false,
      );

      final resp = PharmalyxQueryResponse(
        primaryMolecule: 'Metformin',
        targetIndication: 'T2D',
        moleculeIdentified: true,
        responseText: 'Metformin summary.',
        intentLabel: 'Efficacy',
        entityLabels: ['Metformin'],
        evidenceCards: [card1, card2],
        contradictionAlerts: [],
        followUpSuggestions: [],
        evidenceStrength: 'Strong',
        evidenceStrengthRationale: 'Two consistent RCTs',
        evidenceSummary: PharmalyxEvidenceSummary(
          executive_summary: 'Consistent efficacy across trials.',
        ),
        mainSummary: 'Summary',
        keyFindings: [],
        studyPopulations: '',
        methodologicalLimitations: '',
        recommendedReadings: [],
        sourceStatuses: {'pubmed': 'success'},
        totalSourcesRetrieved: 2,
        sourcesAnalysed: 2,
        processingTimeMs: 100,
        sessionId: 'session-cons',
        isValidForPdf: true,
        validationWarnings: [],
        bibtex: '',
      );

      final md = MarkdownReportGenerator.generate(resp);

      expect(md, contains('No contradictions detected: analysis completed across retrieved records and demonstrates directional consistency.'));
    });

    test('Serialization toJson preserves evidence cards and metadata', () {
      final card = PharmalyxEvidenceCard(
        docId: 'DOC-1',
        title: 'Study 1',
        authorsShort: 'Doe J',
        journal: 'Nature',
        year: 2022,
        pmid: '999',
        doi: '10.1038/s41586-022',
        url: 'https://nature.com/articles/1',
        abstractExcerpt: 'Snippet',
        studyType: 'RCT',
        eqsScore: 0.85,
        eqsComponents: EQSComponents.fromJson({}),
        source: 'pubmed',
        hasContradiction: false,
      );

      final resp = PharmalyxQueryResponse(
        primaryMolecule: 'Metformin',
        targetIndication: 'Diabetes',
        moleculeIdentified: true,
        responseText: 'Metformin response',
        intentLabel: 'Query',
        entityLabels: ['Metformin'],
        evidenceCards: [card],
        contradictionAlerts: [],
        followUpSuggestions: [],
        evidenceStrength: 'High',
        evidenceStrengthRationale: '',
        evidenceSummary: PharmalyxEvidenceSummary(),
        mainSummary: 'Summary',
        keyFindings: [],
        studyPopulations: '',
        methodologicalLimitations: '',
        recommendedReadings: [],
        sourceStatuses: {'pubmed': 'success'},
        totalSourcesRetrieved: 10,
        sourcesAnalysed: 5,
        processingTimeMs: 500,
        sessionId: 'session-json',
        isValidForPdf: true,
        validationWarnings: [],
        bibtex: '@article{doe2022,\ntitle={Study 1}\n}',
      );

      final jsonMap = resp.toJson();

      expect(jsonMap['primary_molecule'], equals('Metformin'));
      expect(jsonMap['target_indication'], equals('Diabetes'));
      expect(jsonMap['evidence_cards'], isA<List>());
      expect((jsonMap['evidence_cards'] as List).length, equals(1));
      expect(jsonMap['evidence_cards'][0]['title'], equals('Study 1'));
      expect(jsonMap['evidence_cards'][0]['pmid'], equals('999'));
      expect(jsonMap['bibtex'], contains('@article{doe2022'));
    });

    test('toFormattedCitation formats full and partial citations correctly', () {
      final fullCard = PharmalyxEvidenceCard(
        docId: 'PMID:12345678',
        title: 'Efficacy of Montelukast in Asthma',
        authorsShort: 'Smith J et al.',
        journal: 'JAMA',
        year: 2023,
        pmid: '12345678',
        doi: '10.1001/jama.2023',
        url: 'https://pubmed.ncbi.nlm.nih.gov/12345678/',
        abstractExcerpt: 'Abstract',
        studyType: 'RCT',
        eqsScore: 0.95,
        eqsComponents: EQSComponents.fromJson({}),
        source: 'pubmed',
        hasContradiction: false,
      );

      expect(
        fullCard.toFormattedCitation(),
        equals('Smith J et al. (2023). Efficacy of Montelukast in Asthma. JAMA. PMID: 12345678'),
      );

      final partialCard = PharmalyxEvidenceCard(
        docId: 'NCT01234567',
        title: 'Trial of Montelukast in Children',
        authorsShort: '',
        journal: 'ClinicalTrials.gov',
        year: 2021,
        pmid: null,
        doi: null,
        url: 'https://clinicaltrials.gov/study/NCT01234567',
        abstractExcerpt: '',
        studyType: 'Interventional Trial',
        eqsScore: 0.75,
        eqsComponents: EQSComponents.fromJson({}),
        source: 'clinicaltrials',
        hasContradiction: false,
      );

      expect(
        partialCard.toFormattedCitation(),
        equals('(2021). Trial of Montelukast in Children. ClinicalTrials.gov. https://clinicaltrials.gov/study/NCT01234567'),
      );
    });
  });
}
