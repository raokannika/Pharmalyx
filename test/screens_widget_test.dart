import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:pharmalyx_app/providers/app_state.dart';
import 'package:pharmalyx_app/screens/investigation_results_screen.dart';
import 'package:pharmalyx_app/screens/insights_library_screen.dart';
import 'package:pharmalyx_app/screens/command_center_screen.dart';
import 'package:pharmalyx_app/screens/main_shell_screen.dart';
import 'package:pharmalyx_app/widgets/research_guidance_sheet.dart';
import 'package:pharmalyx_app/models/research_models.dart';

class MockTestAppState extends AppState {
  final List<Map<String, dynamic>> _mockHistory = [];
  String? lastSubmittedQuery;
  int _currentTab = 0;

  @override
  int get selectedTabIndex => _currentTab;

  @override
  void setTabIndex(int index) {
    _currentTab = index;
    notifyListeners();
  }

  void setMockHistory(List<Map<String, dynamic>> items) {
    _mockHistory.clear();
    _mockHistory.addAll(items);
    notifyListeners();
  }

  @override
  List<Map<String, dynamic>> get history => List.unmodifiable(_mockHistory);

  @override
  Future<void> fetchHistory() async {}

  @override
  Future<void> submitResearchQuery(String rawQuery) async {
    lastSubmittedQuery = rawQuery;
    notifyListeners();
  }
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

  group('CommandCenterScreen UX Redesign & 5 Core Actions Tests', () {
    testWidgets('Renders welcome greeting, product explanation, and 5 core action entry points', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: CommandCenterScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Welcome header & mission
      expect(find.textContaining('Welcome,'), findsOneWidget);
      expect(find.textContaining('Pharmalyx synthesizes clinical trials'), findsOneWidget);

      // Action 1: New Investigation Entry Point & Example Query
      expect(find.text('START A RESEARCH INVESTIGATION'), findsOneWidget);
      expect(find.textContaining('EXAMPLE QUERY'), findsOneWidget);
      expect(find.text('Try Example'), findsOneWidget);
      expect(find.text('Investigate'), findsOneWidget);

      // Action 3: Evidence Library shortcut
      expect(find.text('Evidence Library'), findsOneWidget);
      expect(find.text('Open Library'), findsOneWidget);

      // Action 4: Executive Reports shortcut
      expect(find.text('Executive Reports'), findsOneWidget);

      // Action 5: Guidance & Methodology shortcut
      expect(find.text('Research Guidance'), findsOneWidget);
      expect(find.text('Read Methodology'), findsOneWidget);

      // Action 2: Recent Investigations feed header
      expect(find.text('RECENT INVESTIGATIONS'), findsOneWidget);

      // Verified Connected Repositories
      expect(find.text('CONNECTED REPOSITORIES'), findsOneWidget);
      expect(find.text('PubMed Central'), findsOneWidget);
      expect(find.text('ClinicalTrials.gov'), findsOneWidget);
      expect(find.text('DrugBank Open Data'), findsOneWidget);

      // Verify fake hardcoded cards are completely eliminated
      expect(find.text('MARKET PULSE'), findsNothing);
      expect(find.text('FDA Approvals'), findsNothing);
      expect(find.text('Patent Expiry'), findsNothing);
      expect(find.text('Oncology Market Q3'), findsNothing);
    });

    testWidgets('Tapping example query pill populates search field and triggers investigation', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: CommandCenterScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      final tryExampleButton = find.text('Try Example');
      expect(tryExampleButton, findsOneWidget);

      await tester.tap(tryExampleButton);
      await tester.pumpAndSettle();

      // Proves tab switched to Research (Tab 1) and query submitted
      expect(appState.selectedTabIndex, 1);
      expect(appState.lastSubmittedQuery, contains('Sotorasib in KRAS G12C'));
    });

    testWidgets('Empty investigations state displays helpful prompt and example button', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: CommandCenterScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('No Previous Investigations Found'), findsOneWidget);
      expect(find.text('Run Example Investigation'), findsOneWidget);

      // Clicking run example from empty state also submits query
      await tester.tap(find.text('Run Example Investigation'));
      await tester.pumpAndSettle();

      expect(appState.selectedTabIndex, 1);
      expect(appState.lastSubmittedQuery, contains('Sotorasib'));
    });

    testWidgets('Populated investigations state renders real data and accessible badges', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final sampleResponse = createSampleResponse();
      final appState = MockTestAppState();
      appState.setMockHistory([
        {
          'session_id': 'sess-dashboard-1',
          'query': 'Sotorasib in KRAS G12C NSCLC efficacy and safety',
          'molecule': 'Sotorasib',
          'summary': 'Confirmed response rate and progression-free survival findings.',
          'evidence_count': 14,
          'contradictions_count': 0,
          'strength': 'High',
          'timestamp': DateTime(2026, 10, 20, 14, 30),
          'response': sampleResponse,
        }
      ]);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: CommandCenterScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Renders molecule tag
      expect(find.text('SOTORASIB'), findsOneWidget);
      expect(find.text('Sotorasib in KRAS G12C NSCLC efficacy and safety'), findsOneWidget);
      expect(find.text('Confirmed response rate and progression-free survival findings.'), findsOneWidget);

      // Renders accessible badges with icon + text
      expect(find.text('14 Verified Sources'), findsOneWidget);
      expect(find.text('No Contradictions Detected'), findsOneWidget);
      expect(find.text('High Evidence Strength'), findsOneWidget);
      expect(find.text('Continue Investigation'), findsOneWidget);
    });
  });

  group('ResearchGuidanceSheet & Onboarding Modal Tests', () {
    testWidgets('Displays multi-section guidance and handles Try Example action', (tester) async {
      tester.view.physicalSize = const Size(1920, 1080);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final appState = MockTestAppState();
      bool exampleTriggered = false;

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: ResearchGuidanceSheet(
                onTryExampleQuery: () {
                  exampleTriggered = true;
                },
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Heading and sections
      expect(find.text('Pharmalyx Research Guidance'), findsOneWidget);
      expect(find.text('Platform Overview'), findsOneWidget);
      expect(find.text('Submitting Queries'), findsOneWidget);
      expect(find.text('Evidence Strength (EQS)'), findsOneWidget);
      expect(find.text('Contradiction Detection'), findsOneWidget);
      expect(find.text('Citations & Reports'), findsOneWidget);

      // Step to next section
      final nextStepButton = find.text('Next Step');
      expect(nextStepButton, findsOneWidget);
      await tester.tap(nextStepButton);
      await tester.pumpAndSettle();

      expect(find.text('Formulating Effective Clinical Questions'), findsOneWidget);

      // Tap try example
      final tryExampleBtn = find.text('Try This Example Investigation');
      expect(tryExampleBtn, findsOneWidget);
      await tester.tap(tryExampleBtn);
      await tester.pumpAndSettle();

      expect(exampleTriggered, isTrue);
      expect(appState.hasCompletedOnboarding, isTrue);
    });
  });

  group('MainShellScreen Responsive Shell Tests', () {
    testWidgets('Renders desktop NavigationRail at width 1200px', (tester) async {
      tester.view.physicalSize = const Size(1200, 900);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: MainShellScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byType(NavigationRail), findsOneWidget);
      expect(find.byType(NavigationBar), findsNothing);
      expect(find.text('Dashboard'), findsOneWidget);
      expect(find.text('Research'), findsOneWidget);
      expect(find.text('Library'), findsOneWidget);
      expect(find.text('Activity'), findsOneWidget);
      expect(find.text('Settings'), findsOneWidget);
    });

    testWidgets('Renders mobile NavigationBar at width 400px without horizontal overflow', (tester) async {
      tester.view.physicalSize = const Size(400, 800);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final appState = MockTestAppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: MainShellScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byType(NavigationBar), findsOneWidget);
      expect(find.byType(NavigationRail), findsNothing);
      expect(find.text('Dashboard'), findsOneWidget);
    });
  });
}
