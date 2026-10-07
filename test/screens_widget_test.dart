import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:pharmalyx_app/providers/app_state.dart';
import 'package:pharmalyx_app/screens/investigation_results_screen.dart';
import 'package:pharmalyx_app/screens/insights_library_screen.dart';
import 'package:pharmalyx_app/models/research_models.dart';

class MockTestAppState extends AppState {
  final List<Map<String, dynamic>> _mockHistory = [];

  void setMockHistory(List<Map<String, dynamic>> items) {
    _mockHistory.clear();
    _mockHistory.addAll(items);
    notifyListeners();
  }

  @override
  List<Map<String, dynamic>> get history => List.unmodifiable(_mockHistory);

  @override
  Future<void> fetchHistory() async {}
}

void main() {
  PharmalyxQueryResponse createSampleResponse({bool emptyEvidence = false}) {
    return PharmalyxQueryResponse(
      primaryMolecule: 'Montelukast',
      targetIndication: 'Pediatric Asthma',
      moleculeIdentified: true,
      responseText: 'Clinical efficacy observed across diverse pediatric cohorts.',
      intentLabel: 'Drug Repurposing',
      entityLabels: ['Montelukast', 'Pediatric Asthma'],
      evidenceCards: emptyEvidence
          ? []
          : [
              PharmalyxEvidenceCard(
                docId: 'PMID:12345678',
                title: 'Pediatric Asthma and Montelukast',
                authorsShort: 'Davis et al.',
                journal: 'Pediatrics',
                year: 2023,
                pmid: '12345678',
                url: 'https://pubmed.ncbi.nlm.nih.gov/12345678/',
                abstractExcerpt: 'Trial demonstrated significant improvement in FEV1.',
                studyType: 'Phase 3 RCT',
                eqsScore: 0.91,
                eqsComponents: EQSComponents(),
                source: 'pubmed',
                hasContradiction: false,
              ),
            ],
      contradictionAlerts: [
        PharmalyxContradictionAlert(
          alertId: 'contra-1',
          severity: 'medium',
          entity: 'Dosage Efficacy',
          headline: 'Variable response at lower doses',
          claim1Excerpt: '4mg daily was sufficient.',
          claim1Source: 'Study 1',
          claim2Excerpt: '10mg daily was required for severe cases.',
          claim2Source: 'Study 2',
          contraScore: 0.65,
          explanation: 'Dose response varies with patient age.',
        ),
      ],
      followUpSuggestions: ['What are the adverse effects?'],
      evidenceStrength: 'High',
      evidenceStrengthRationale: 'Multiple randomized controlled trials support efficacy.',
      evidenceSummary: PharmalyxEvidenceSummary(
        executive_summary: 'Comprehensive pediatric asthma evaluation.',
        clinical_evidence_synthesis: 'High quality trial data available.',
      ),
      mainSummary: 'Clinical efficacy observed across diverse pediatric cohorts.',
      keyFindings: [
        KeyFinding(
          finding: 'Improves nighttime symptoms significantly.',
          citation: 'Davis et al. (2023)',
          evidenceLevel: 'High',
        ),
      ],
      studyPopulations: 'Children aged 6-14 years',
      methodologicalLimitations: 'Short study duration in trial 2.',
      recommendedReadings: [
        RecommendedReading(
          title: 'Montelukast Pediatric Guidelines',
          citation: 'Global Asthma Network (2024)',
          justification: 'Current clinical practice review.',
        ),
      ],
      sourceStatuses: {'pubmed': 'complete'},
      totalSourcesRetrieved: 25,
      sourcesAnalysed: 10,
      processingTimeMs: 1200,
      sessionId: 'sess-widget-test',
      isValidForPdf: true,
      validationWarnings: [],
      bibtex: '@article{davis2023, title={Montelukast}}',
    );
  }

  group('InvestigationResultsScreen Widget Tests', () {
    testWidgets('Renders AppBar and tab titles for a valid research response', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final sampleResponse = createSampleResponse();
      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Builder(
              builder: (context) {
                return Navigator(
                  onGenerateRoute: (_) => MaterialPageRoute(
                    builder: (_) => const InvestigationResultsScreen(),
                    settings: RouteSettings(arguments: sampleResponse),
                  ),
                );
              },
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Check header info
      expect(find.text('Investigation Results'), findsOneWidget);
      expect(find.textContaining('Montelukast'), findsAtLeastNWidgets(1));
      expect(find.textContaining('Pediatric Asthma'), findsAtLeastNWidgets(1));

      // Check tabs
      expect(find.text('Executive'), findsOneWidget);
      expect(find.text('Clinical Evidence'), findsOneWidget);
      expect(find.text('Contradictions'), findsOneWidget);
      expect(find.text('Evidence Cards'), findsOneWidget);
    });

    testWidgets('Switches to Evidence Cards tab and renders card items', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final sampleResponse = createSampleResponse();
      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Builder(
              builder: (context) {
                return Navigator(
                  onGenerateRoute: (_) => MaterialPageRoute(
                    builder: (_) => const InvestigationResultsScreen(),
                    settings: RouteSettings(arguments: sampleResponse),
                  ),
                );
              },
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      // Tap on Evidence Cards tab
      final evidenceTab = find.text('Evidence Cards');
      expect(evidenceTab, findsOneWidget);
      await tester.tap(evidenceTab);
      await tester.pumpAndSettle();

      // Verify evidence card content
      expect(find.text('Pediatric Asthma and Montelukast'), findsOneWidget);
      expect(find.textContaining('Davis et al.'), findsOneWidget);
    });

    testWidgets('Handles empty evidence state without crashing', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final sampleResponse = createSampleResponse(emptyEvidence: true);
      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Builder(
              builder: (context) {
                return Navigator(
                  onGenerateRoute: (_) => MaterialPageRoute(
                    builder: (_) => const InvestigationResultsScreen(),
                    settings: RouteSettings(arguments: sampleResponse),
                  ),
                );
              },
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      final evidenceTab = find.text('Evidence Cards');
      await tester.tap(evidenceTab);
      await tester.pumpAndSettle();

      // Should render without error
      expect(find.text('Investigation Results'), findsOneWidget);
    });
  });

  group('InsightsLibraryScreen Widget Tests', () {
    testWidgets('Renders empty state when history is empty', (tester) async {
      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: InsightsLibraryScreen(),
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Insights Library'), findsOneWidget);
      expect(find.text('No past investigations found.'), findsOneWidget);
      expect(find.text('New Analysis'), findsOneWidget);
    });

    testWidgets('Renders history cards when items exist in history', (tester) async {
      final sampleResponse = createSampleResponse();
      final appState = MockTestAppState();
      appState.setMockHistory([
        {
          'session_id': 'sess-hist-1',
          'query': 'Can Montelukast treat pediatric asthma?',
          'title': 'Can Montelukast treat pediatric asthma?',
          'primary_molecule': 'Montelukast',
          'target_indication': 'Pediatric Asthma',
          'date': '2026-10-06T12:00:00Z',
          'response': sampleResponse,
        }
      ]);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: InsightsLibraryScreen(),
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Insights Library'), findsOneWidget);
      expect(find.textContaining('Montelukast'), findsAtLeastNWidgets(1));
    });
  });
}
