import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:pharmalyx_app/providers/app_state.dart';
import 'package:pharmalyx_app/screens/analysis_progress_screen.dart';
import 'package:pharmalyx_app/models/research_models.dart';
import 'package:pharmalyx_app/utils/markdown_report_generator.dart';

class MockLoadingAppState extends AppState {
  bool _mockIsResearching = false;
  String? _mockResearchError;
  PharmalyxQueryResponse? _mockLatestResponse;
  String _mockCurrentQuery = '';

  void setResearching(bool val) {
    _mockIsResearching = val;
    notifyListeners();
  }

  void setResearchError(String? error) {
    _mockResearchError = error;
    _mockIsResearching = false;
    notifyListeners();
  }

  void setLatestResponse(PharmalyxQueryResponse? resp) {
    _mockLatestResponse = resp;
    _mockIsResearching = false;
    notifyListeners();
  }

  void setQuery(String q) {
    _mockCurrentQuery = q;
    notifyListeners();
  }

  @override
  bool get isResearching => _mockIsResearching;

  @override
  String? get researchError => _mockResearchError;

  @override
  PharmalyxQueryResponse? get latestResearchResponse => _mockLatestResponse;

  @override
  String get currentQuery => _mockCurrentQuery;

  @override
  Future<void> fetchHistory() async {}
}

void main() {
  Widget createProgressScreen(MockLoadingAppState appState) {
    return ChangeNotifierProvider<AppState>.value(
      value: appState,
      child: MaterialApp(
        routes: {
          '/home': (context) => const Scaffold(body: Text('Home Screen')),
          '/investigation_results': (context) => const Scaffold(body: Text('Results Screen')),
        },
        home: const AnalysisProgressScreen(),
      ),
    );
  }

  group('AnalysisProgressScreen Loading and Error Handling Tests', () {
    testWidgets('Displays pipeline progress indicators when researching', (WidgetTester tester) async {
      final state = MockLoadingAppState();
      state.setResearching(true);

      await tester.pumpWidget(createProgressScreen(state));

      expect(find.text('Pharmalyx Pipeline Executing'), findsOneWidget);
      expect(find.text('6-agent intelligence pipeline is processing your query...'), findsOneWidget);
      expect(find.text('1. Query Understanding Agent (QUA)'), findsOneWidget);
      expect(find.text('2. Retrieval Agent (RA)'), findsOneWidget);
      expect(find.byKey(const Key('analysisProgressBackButton')), findsOneWidget);
    });

    testWidgets('Displays prominent error card when pipeline fails with researchError', (WidgetTester tester) async {
      final state = MockLoadingAppState();
      state.setQuery('What are adverse events of ibrutinib?');
      state.setResearchError('Connection to PubMed timed out after 10000ms. Please check your network.');

      await tester.pumpWidget(createProgressScreen(state));
      await tester.pumpAndSettle();

      expect(find.text('Pipeline Execution Error'), findsOneWidget);
      expect(find.text('Connection to PubMed timed out after 10000ms. Please check your network.'), findsOneWidget);
      expect(find.byKey(const Key('pipelineErrorBackButton')), findsOneWidget);
      expect(find.byKey(const Key('pipelineErrorRetryButton')), findsOneWidget);
    });

    testWidgets('Dashboard button navigates away from error screen to /home', (WidgetTester tester) async {
      final state = MockLoadingAppState();
      state.setResearchError('Service unavailable');

      await tester.pumpWidget(createProgressScreen(state));
      await tester.pumpAndSettle();

      await tester.tap(find.byKey(const Key('pipelineErrorBackButton')));
      await tester.pumpAndSettle();

      expect(find.text('Home Screen'), findsOneWidget);
    });

    testWidgets('Back button in AppBar navigates back when error is shown', (WidgetTester tester) async {
      final state = MockLoadingAppState();
      state.setResearchError('Error occurred');

      await tester.pumpWidget(createProgressScreen(state));
      await tester.pumpAndSettle();

      await tester.tap(find.byKey(const Key('analysisProgressBackButton')));
      await tester.pumpAndSettle();

      expect(find.text('Home Screen'), findsOneWidget);
    });
  });

  group('Query Relaxation and Report Generator Tests', () {
    test('PharmalyxQueryResponse serializes and deserializes relaxation metadata', () {
      final json = {
        'primary_molecule': 'Ibrutinib',
        'target_indication': 'Waldenstrom Macroglobulinemia',
        'molecule_identified': true,
        'response_text': 'Ibrutinib demonstrates clinical response.',
        'relaxation_applied': true,
        'relaxation_notes': 'Stage 2 relaxation applied: Relaxed field tags to standard keyword search.',
      };

      final resp = PharmalyxQueryResponse.fromJson(json);
      expect(resp.relaxationApplied, isTrue);
      expect(resp.relaxationNotes, contains('Stage 2 relaxation applied'));

      final outMap = resp.toJson();
      expect(outMap['relaxation_applied'], isTrue);
      expect(outMap['relaxation_notes'], contains('Stage 2 relaxation applied'));
    });

    test('MarkdownReportGenerator renders relaxation notice banner when applied', () {
      final resp = PharmalyxQueryResponse(
        primaryMolecule: 'Sotorasib',
        targetIndication: 'Non-Small Cell Lung Cancer',
        moleculeIdentified: true,
        responseText: 'Sotorasib clinical findings.',
        intentLabel: 'Evidence Retrieval',
        entityLabels: ['Sotorasib', 'NSCLC'],
        evidenceCards: [],
        contradictionAlerts: [],
        followUpSuggestions: [],
        evidenceStrength: 'Moderate',
        evidenceStrengthRationale: 'Based on Phase 2 trials.',
        evidenceSummary: PharmalyxEvidenceSummary(
          executive_summary: 'Sotorasib trial data shows confirmed response rate.',
        ),
        mainSummary: 'Executive summary',
        keyFindings: [],
        studyPopulations: '',
        methodologicalLimitations: '',
        recommendedReadings: [],
        sourceStatuses: {'pubmed': 'success'},
        totalSourcesRetrieved: 5,
        sourcesAnalysed: 5,
        processingTimeMs: 1200,
        sessionId: 'test-session',
        isValidForPdf: true,
        validationWarnings: [],
        bibtex: '',
        relaxationApplied: true,
        relaxationNotes: 'Stage 1 relaxation applied: Removed publication date filter.',
      );

      final markdown = MarkdownReportGenerator.generate(resp);
      expect(markdown, contains('> ℹ️ **Query Relaxation Applied:**'));
      expect(markdown, contains('Stage 1 relaxation applied'));
    });
  });
}
