import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:pharmalyx_app/providers/app_state.dart';
import 'package:pharmalyx_app/services/pharmalyx_api_service.dart';
import 'package:pharmalyx_app/screens/login_screen.dart';
import 'package:pharmalyx_app/screens/main_shell_screen.dart';
import 'package:pharmalyx_app/screens/new_investigation_screen.dart';
import 'package:pharmalyx_app/screens/investigation_results_screen.dart';
import 'package:pharmalyx_app/screens/evidence_results_screen.dart';
import 'package:pharmalyx_app/screens/contradiction_detail_screen.dart';
import 'package:pharmalyx_app/screens/report_preview_screen.dart';
import 'package:pharmalyx_app/screens/research_chat_screen.dart';
import 'package:pharmalyx_app/models/research_models.dart';
import 'package:pharmalyx_app/services/session_storage_stub.dart';
import 'package:pharmalyx_app/services/session_storage.dart';
import 'package:pharmalyx_app/main.dart';

void main() {
  PharmalyxQueryResponse createTestResponse() {
    return PharmalyxQueryResponse(
      primaryMolecule: 'Montelukast',
      targetIndication: 'Pediatric Asthma',
      moleculeIdentified: true,
      responseText: 'Sample response text for test',
      intentLabel: 'Drug Repurposing',
      entityLabels: ['Montelukast', 'Pediatric Asthma'],
      evidenceCards: [
        PharmalyxEvidenceCard(
          docId: 'PMID:1001',
          title: 'Trial on Montelukast',
          authorsShort: 'Smith et al.',
          journal: 'NEJM',
          year: 2024,
          pmid: '1001',
          url: 'https://pubmed.ncbi.nlm.nih.gov/1001/',
          abstractExcerpt: 'Demonstrated efficacy in cohort.',
          studyType: 'Phase 3 RCT',
          eqsScore: 0.95,
          eqsComponents: EQSComponents(),
          source: 'pubmed',
          hasContradiction: false,
        ),
      ],
      contradictionAlerts: [
        PharmalyxContradictionAlert(
          alertId: 'contra-test-1',
          severity: 'high',
          entity: 'Dosage',
          headline: 'Dosage discrepancy in severe cases',
          claim1Excerpt: 'Low dose is sufficient.',
          claim1Source: 'Study A',
          claim2Excerpt: 'High dose required.',
          claim2Source: 'Study B',
          contraScore: 0.82,
          explanation: 'Disagreement between pediatric vs adult cohorts.',
        ),
      ],
      followUpSuggestions: ['What are alternative therapies?'],
      evidenceStrength: 'High',
      evidenceStrengthRationale: 'Robust clinical data.',
      evidenceSummary: PharmalyxEvidenceSummary(
        executive_summary: 'Test summary.',
        clinical_evidence_synthesis: 'Test synthesis.',
      ),
      mainSummary: 'Sample response text for test',
      keyFindings: [],
      studyPopulations: 'Pediatric',
      methodologicalLimitations: 'None',
      recommendedReadings: [],
      sourceStatuses: {'pubmed': 'complete'},
      totalSourcesRetrieved: 10,
      sourcesAnalysed: 5,
      processingTimeMs: 800,
      sessionId: 'sess-test-123',
      isValidForPdf: true,
      validationWarnings: [],
      bibtex: '',
    );
  }

  void setupScreenSize(WidgetTester tester) {
    tester.view.physicalSize = const Size(1920, 1080);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });
  }

  group('Authentication Defects & LoginScreen Tests', () {
    testWidgets('Empty credentials display validation errors and error banner', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: LoginScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Submit empty form
      final submitButton = find.text('INITIALIZE SESSION');
      expect(submitButton, findsOneWidget);
      await tester.tap(submitButton);
      await tester.pumpAndSettle();

      // Verify validation error messages
      expect(find.text('Agent ID is required'), findsOneWidget);
      expect(find.text('Passkey is required'), findsOneWidget);
      expect(find.text('Please enter valid credentials to initialize session.'), findsOneWidget);
    });

    testWidgets('Passkey shorter than 6 characters displays minimum length error', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: LoginScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Enter valid Agent ID and short passkey
      final textFields = find.byType(TextFormField);
      expect(textFields, findsNWidgets(2));
      await tester.enterText(textFields.at(0), 'AGENT-99');
      await tester.enterText(textFields.at(1), '123');

      // Submit form
      await tester.tap(find.text('INITIALIZE SESSION'));
      await tester.pumpAndSettle();

      // Verify passkey length validation error
      expect(find.text('Passkey must be at least 6 characters'), findsOneWidget);
    });

    testWidgets('Password visibility toggle toggles obscure state and icon', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: LoginScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Check initial obscured icon (visibility_off)
      expect(find.byIcon(Icons.visibility_off_rounded), findsOneWidget);
      expect(find.byIcon(Icons.visibility_rounded), findsNothing);

      // Tap toggle button
      await tester.tap(find.byIcon(Icons.visibility_off_rounded));
      await tester.pumpAndSettle();

      // Now visibility icon should be shown
      expect(find.byIcon(Icons.visibility_rounded), findsOneWidget);
      expect(find.byIcon(Icons.visibility_off_rounded), findsNothing);

      // Tap toggle button again
      await tester.tap(find.byIcon(Icons.visibility_rounded));
      await tester.pumpAndSettle();

      expect(find.byIcon(Icons.visibility_off_rounded), findsOneWidget);
    });

    testWidgets('Arbitrary or invalid credentials are rejected by backend, show error message, and do not navigate to home', (tester) async {
      setupScreenSize(tester);

      final client = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/login') {
          return http.Response(
            jsonEncode({'detail': 'Invalid username or password'}),
            401,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final appState = AppState(apiService: api);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            initialRoute: '/login',
            routes: {
              '/login': (_) => const LoginScreen(),
              '/home': (_) => const Scaffold(body: Text('Home Dashboard Screen')),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.at(0), 'arbitrary_intruder');
      await tester.enterText(textFields.at(1), 'arbitrary_pass123');

      await tester.tap(find.text('INITIALIZE SESSION'));
      await tester.pumpAndSettle();

      // Proves arbitrary credentials CANNOT gain authenticated access:
      expect(find.text('Invalid username or password'), findsOneWidget);
      expect(appState.isAuthenticated, isFalse);
      expect(appState.authToken, isNull);
      expect(find.text('Home Dashboard Screen'), findsNothing);
    });

    testWidgets('Backend or network failure displays error banner and never grants access to home', (tester) async {
      setupScreenSize(tester);

      final client = MockClient((request) async {
        throw http.ClientException('Connection refused: server offline');
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final appState = AppState(apiService: api);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            initialRoute: '/login',
            routes: {
              '/login': (_) => const LoginScreen(),
              '/home': (_) => const Scaffold(body: Text('Home Dashboard Screen')),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.at(0), 'any_agent');
      await tester.enterText(textFields.at(1), 'validPasscode999');

      await tester.tap(find.text('INITIALIZE SESSION'));
      await tester.pumpAndSettle();

      // Network errors must never grant access
      expect(find.textContaining('Connection refused'), findsOneWidget);
      expect(appState.isAuthenticated, isFalse);
      expect(appState.authToken, isNull);
      expect(find.text('Home Dashboard Screen'), findsNothing);
    });

    testWidgets('Create New User / Register opens registration dialog, creates account, and logs in', (tester) async {
      setupScreenSize(tester);

      final client = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/register') {
          final body = jsonDecode(request.body);
          expect(body['username'], 'new_researcher');
          expect(body['password'], 'securePass123');
          expect(body['email'], 'new@pharmalyx.org');
          return http.Response(
            jsonEncode({
              'token': 'tok_reg_success_123',
              'user': {
                'user_id': 'u_101',
                'username': 'new_researcher',
                'email': 'new@pharmalyx.org',
                'role': 'researcher',
                'created_at': '2026-10-18T10:00:00Z',
              },
              'message': 'User registered successfully',
            }),
            201,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final appState = AppState(apiService: api);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            initialRoute: '/login',
            routes: {
              '/login': (_) => const LoginScreen(),
              '/home': (_) => const Scaffold(body: Text('Home Dashboard Screen')),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Open registration dialog
      final registerButton = find.text('Create New User / Register');
      expect(registerButton, findsOneWidget);
      await tester.tap(registerButton);
      await tester.pumpAndSettle();

      // Verify modal dialog appears
      expect(find.text('Create Researcher Account'), findsOneWidget);

      // Fill in registration form
      await tester.enterText(find.byKey(const Key('reg_username_field')), 'new_researcher');
      await tester.enterText(find.byKey(const Key('reg_email_field')), 'new@pharmalyx.org');
      await tester.enterText(find.byKey(const Key('reg_password_field')), 'securePass123');
      await tester.enterText(find.byKey(const Key('reg_confirm_password_field')), 'securePass123');

      // Submit registration
      await tester.tap(find.byKey(const Key('reg_submit_button')));
      await tester.pumpAndSettle();

      // Proves user is registered, authenticated, and navigated to /home
      expect(appState.isAuthenticated, isTrue);
      expect(appState.userName, 'new_researcher');
      expect(appState.authToken, 'tok_reg_success_123');
      expect(find.text('Home Dashboard Screen'), findsOneWidget);
    });

    testWidgets('Registration with duplicate username displays conflict error and does not navigate', (tester) async {
      setupScreenSize(tester);

      final client = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/register') {
          return http.Response(
            jsonEncode({'detail': "Username 'existing_user' is already registered"}),
            409,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final appState = AppState(apiService: api);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            initialRoute: '/login',
            routes: {
              '/login': (_) => const LoginScreen(),
              '/home': (_) => const Scaffold(body: Text('Home Dashboard Screen')),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Create New User / Register'));
      await tester.pumpAndSettle();

      await tester.enterText(find.byKey(const Key('reg_username_field')), 'existing_user');
      await tester.enterText(find.byKey(const Key('reg_password_field')), 'securePass123');
      await tester.enterText(find.byKey(const Key('reg_confirm_password_field')), 'securePass123');

      await tester.tap(find.byKey(const Key('reg_submit_button')));
      await tester.pumpAndSettle();

      expect(find.text("Username 'existing_user' is already registered"), findsOneWidget);
      expect(appState.isAuthenticated, isFalse);
      expect(find.text('Home Dashboard Screen'), findsNothing);
    });

    testWidgets('Valid registered credentials authenticate successfully, update AppState, and navigate to /home', (tester) async {
      setupScreenSize(tester);

      final client = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/login') {
          final body = jsonDecode(request.body);
          if (body['username'] == 'dr_analyst' && body['password'] == 'researchPass2026') {
            return http.Response(
              jsonEncode({
                'token': 'tok_login_valid_456',
                'user': {
                  'user_id': 'u_202',
                  'username': 'dr_analyst',
                  'email': 'dr@pharmalyx.org',
                  'role': 'lead_researcher',
                  'created_at': '2026-10-18T08:00:00Z',
                },
                'message': 'Login successful',
              }),
              200,
              headers: {'content-type': 'application/json'},
            );
          }
        }
        return http.Response('Unauthorized', 401);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final appState = AppState(apiService: api);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            initialRoute: '/login',
            routes: {
              '/login': (_) => const LoginScreen(),
              '/home': (_) => const Scaffold(body: Text('Home Dashboard Screen')),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.at(0), 'dr_analyst');
      await tester.enterText(textFields.at(1), 'researchPass2026');

      await tester.tap(find.text('INITIALIZE SESSION'));
      await tester.pumpAndSettle();

      // Verified AppState username and auth session are updated
      expect(appState.isAuthenticated, isTrue);
      expect(appState.userName, 'dr_analyst');
      expect(appState.authToken, 'tok_login_valid_456');

      // Verified navigation to /home succeeded
      expect(find.text('Home Dashboard Screen'), findsOneWidget);
    });
  });

  group('Navigation & Back Button Tests', () {
    testWidgets('MainShellScreen back pop on tab > 0 switches back to Tab 0 without route pop', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: MainShellScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Switch to tab 1 (Research)
      appState.setTabIndex(1);
      await tester.pumpAndSettle();
      expect(appState.selectedTabIndex, 1);

      // Simulate system / device back navigation invocation
      final popResult = await tester.binding.handlePopRoute();
      expect(popResult, isTrue); // Handled by PopScope
      await tester.pumpAndSettle();

      // Verify tab switched back to Tab 0 (Home)
      expect(appState.selectedTabIndex, 0);

      // MainShellScreen is still present
      expect(find.byType(MainShellScreen), findsOneWidget);
    });

    testWidgets('NewInvestigationScreen leading back button pops back cleanly', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: Builder(
                builder: (context) => ElevatedButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const NewInvestigationScreen()),
                  ),
                  child: const Text('Open New Investigation'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      // Open screen
      await tester.tap(find.text('Open New Investigation'));
      await tester.pumpAndSettle();

      expect(find.text('New Investigation'), findsOneWidget);

      final backButton = find.byKey(const Key('newInvestigationBackButton'));
      await tester.tap(backButton);
      await tester.pumpAndSettle();

      // Popped back to home screen
      expect(find.text('Open New Investigation'), findsOneWidget);
    });

    testWidgets('InvestigationResultsScreen leading back button pops back cleanly', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();
      final sampleResponse = createTestResponse();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: Builder(
                builder: (context) => ElevatedButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => const InvestigationResultsScreen(),
                      settings: RouteSettings(arguments: sampleResponse),
                    ),
                  ),
                  child: const Text('Open Investigation Results'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Open Investigation Results'));
      await tester.pumpAndSettle();

      expect(find.text('Investigation Results'), findsOneWidget);

      // Tap leading back button in AppBar
      final backButton = find.descendant(of: find.byType(AppBar), matching: find.byType(IconButton)).first;
      await tester.tap(backButton);
      await tester.pumpAndSettle();

      expect(find.text('Open Investigation Results'), findsOneWidget);
    });

    testWidgets('EvidenceResultsScreen leading back button pops back cleanly', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();
      final sampleResponse = createTestResponse();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: Builder(
                builder: (context) => ElevatedButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => EvidenceResultsScreen(response: sampleResponse),
                    ),
                  ),
                  child: const Text('Open Evidence Results'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Open Evidence Results'));
      await tester.pumpAndSettle();

      // Tap leading back button in AppBar
      final backButton = find.descendant(of: find.byType(AppBar), matching: find.byType(IconButton)).first;
      await tester.tap(backButton);
      await tester.pumpAndSettle();

      expect(find.text('Open Evidence Results'), findsOneWidget);
    });

    testWidgets('ContradictionDetailScreen leading back button pops back cleanly', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();
      final sampleResponse = createTestResponse();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: Builder(
                builder: (context) => ElevatedButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => ContradictionDetailScreen(response: sampleResponse),
                    ),
                  ),
                  child: const Text('Open Contradictions'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Open Contradictions'));
      await tester.pumpAndSettle();

      // Tap leading back button in AppBar
      final backButton = find.descendant(of: find.byType(AppBar), matching: find.byType(IconButton)).first;
      await tester.tap(backButton);
      await tester.pumpAndSettle();

      expect(find.text('Open Contradictions'), findsOneWidget);
    });

    testWidgets('ReportPreviewScreen leading back button pops back cleanly', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: Builder(
                builder: (context) => ElevatedButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const ReportPreviewScreen()),
                  ),
                  child: const Text('Open Report Preview'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Open Report Preview'));
      await tester.pumpAndSettle();

      expect(find.text('Executive Research Report'), findsOneWidget);

      // Tap leading back button in AppBar
      final backButton = find.descendant(of: find.byType(AppBar), matching: find.byType(IconButton)).first;
      await tester.tap(backButton);
      await tester.pumpAndSettle();

      expect(find.text('Open Report Preview'), findsOneWidget);
    });

    testWidgets('ResearchChatScreen renders back button and pops cleanly when pushed as route', (tester) async {
      setupScreenSize(tester);
      final appState = AppState();

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: Scaffold(
              body: Builder(
                builder: (context) => ElevatedButton(
                  onPressed: () => Navigator.pushNamed(context, '/research'),
                  child: const Text('Launch Research Route'),
                ),
              ),
            ),
            routes: {
              '/research': (_) => const ResearchChatScreen(),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Launch Research Route'));
      await tester.pumpAndSettle();

      expect(find.text('PHARMALYX RESEARCH'), findsOneWidget);

      // Leading back button in AppBar is present when pushed
      final backButton = find.descendant(of: find.byType(AppBar), matching: find.byType(IconButton)).first;
      await tester.tap(backButton);
      await tester.pumpAndSettle();

      expect(find.text('Launch Research Route'), findsOneWidget);
    });
  });

  group('Browser Refresh & Investigation Restoration Tests', () {
    setUp(() {
      PlatformSessionStorage.resetStore();
    });

    tearDown(() {
      PlatformSessionStorage.resetStore();
    });

    test('initializeAuth() restores token and currentUser from SessionStorage when token is valid', () async {
      final storage = SessionStorage();
      storage.setItem('pharmalyx_auth_token', 'valid-jwt-token-123');
      storage.setItem('pharmalyx_active_session_id', 'sess-saved-456');

      final mockClient = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/me') {
          return http.Response(
            jsonEncode({
              'user_id': 'u-001',
              'username': 'Dr. Researcher',
              'role': 'researcher',
              'created_at': '2026-01-01T00:00:00Z',
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final apiService = PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000');
      final appState = AppState(apiService: apiService, storage: storage);

      expect(appState.isAuthenticated, isFalse);

      await appState.initializeAuth();

      expect(appState.isInitialized, isTrue);
      expect(appState.isAuthenticated, isTrue);
      expect(appState.authToken, equals('valid-jwt-token-123'));
      expect(appState.currentUser?['username'], equals('Dr. Researcher'));
      expect(appState.currentSessionId, equals('sess-saved-456'));
      expect(appState.sessionExpired, isFalse);
    });

    test('initializeAuth() detects expired token (401), clears storage, and sets sessionExpired = true', () async {
      final storage = SessionStorage();
      storage.setItem('pharmalyx_auth_token', 'expired-token-789');

      final mockClient = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/me') {
          return http.Response(
            jsonEncode({'detail': 'Invalid or expired authentication token'}),
            401,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final apiService = PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000');
      final appState = AppState(apiService: apiService, storage: storage);

      await appState.initializeAuth();

      expect(appState.isInitialized, isTrue);
      expect(appState.isAuthenticated, isFalse);
      expect(appState.sessionExpired, isTrue);
      expect(storage.getItem('pharmalyx_auth_token'), isNull);
    });

    testWidgets('LoginScreen displays session expiration warning banner when sessionExpired == true', (tester) async {
      setupScreenSize(tester);

      final mockClient = MockClient((request) async {
        return http.Response(jsonEncode({'detail': 'Token expired'}), 401);
      });
      final storage = SessionStorage();
      storage.setItem('pharmalyx_auth_token', 'bad-token');

      final expiredState = AppState(
        apiService: PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000'),
        storage: storage,
      );
      await expiredState.initializeAuth();

      expect(expiredState.sessionExpired, isTrue);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: expiredState,
          child: const MaterialApp(
            home: LoginScreen(),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.byKey(const Key('session_expired_banner')), findsOneWidget);
      expect(find.text('Your research session has expired. Please sign in to resume your investigation.'), findsOneWidget);
    });

    testWidgets('Successful login redirects to pendingRedirectRoute if set and clears pending route', (tester) async {
      setupScreenSize(tester);

      final mockClient = MockClient((request) async {
        if (request.url.path == '/api/v1/auth/login') {
          return http.Response(
            jsonEncode({
              'token': 'token-999',
              'user': {'user_id': 'u-99', 'username': 'agent007'},
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final appState = AppState(
        apiService: PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000'),
      );
      appState.setPendingRedirect('/investigation_results?sessionId=sess-sotorasib');

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            home: const LoginScreen(),
            routes: {
              '/home': (_) => const Scaffold(body: Text('Home Screen Target')),
              '/investigation_results?sessionId=sess-sotorasib': (_) =>
                  const Scaffold(body: Text('Restored Sotorasib Route Target')),
            },
          ),
        ),
      );
      await tester.pumpAndSettle();

      final textFields = find.byType(TextFormField);
      await tester.enterText(textFields.at(0), 'agent007');
      await tester.enterText(textFields.at(1), 'passkey123');
      await tester.tap(find.text('INITIALIZE SESSION'));
      await tester.pumpAndSettle();

      expect(find.text('Restored Sotorasib Route Target'), findsOneWidget);
      expect(appState.pendingRedirectRoute, isNull);
    });

    testWidgets('InvestigationResultsScreen restores investigation from query param sessionId when response is null (simulating Ctrl+R refresh)', (tester) async {
      setupScreenSize(tester);

      final sotorasibResp = createTestResponse();

      final mockClient = MockClient((request) async {
        if (request.url.path == '/api/v1/sessions/sess-test-123') {
          return http.Response(
            jsonEncode({
              'session_id': 'sess-test-123',
              'title': 'Sotorasib in KRAS G12C NSCLC',
              'conversation_history': [
                {'role': 'user', 'content': 'Evaluate Sotorasib'},
              ],
              'latest_result': {
                'response_payload': sotorasibResp.toJson(),
              },
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final appState = AppState(
        apiService: PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000'),
      );

      // Verify initially no latest response (simulates browser reload)
      expect(appState.latestResearchResponse, isNull);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: MaterialApp(
            initialRoute: '/investigation_results?sessionId=sess-test-123',
            onGenerateRoute: (settings) {
              final uri = Uri.parse(settings.name ?? '');
              final sid = uri.queryParameters['sessionId'];
              return MaterialPageRoute(
                builder: (_) => InvestigationResultsScreen(sessionId: sid),
                settings: settings,
              );
            },
          ),
        ),
      );

      // Settle async restoration
      await tester.pump();
      await tester.pumpAndSettle();

      // Verify the restored screen displays primary molecule and indiction
      expect(find.text('Investigation Results'), findsOneWidget);
      expect(find.text('Montelukast • Pediatric Asthma'), findsOneWidget);
      expect(appState.latestResearchResponse, isNotNull);
      expect(appState.currentSessionId, equals('sess-test-123'));
    });

    testWidgets('InvestigationResultsScreen restores from state.lastActiveSessionId when query param is absent', (tester) async {
      setupScreenSize(tester);

      final testResp = createTestResponse();

      final mockClient = MockClient((request) async {
        if (request.url.path == '/api/v1/sessions/sess-last-active') {
          return http.Response(
            jsonEncode({
              'session_id': 'sess-last-active',
              'title': 'Investigation of Montelukast',
              'conversation_history': [],
              'latest_result': {
                'response_payload': testResp.toJson(),
              },
            }),
            200,
            headers: {'content-type': 'application/json'},
          );
        }
        return http.Response('Not Found', 404);
      });

      final storage = SessionStorage();
      storage.setItem('pharmalyx_active_session_id', 'sess-last-active');

      final appState = AppState(
        apiService: PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000'),
        storage: storage,
      );
      appState.setActiveSessionId('sess-last-active');

      expect(appState.latestResearchResponse, isNull);

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: InvestigationResultsScreen(),
          ),
        ),
      );

      await tester.pump();
      await tester.pumpAndSettle();

      expect(find.text('Montelukast • Pediatric Asthma'), findsOneWidget);
      expect(appState.latestResearchResponse, isNotNull);
    });

    testWidgets('ProtectedRoute displays loading indicator while auth is initializing and avoids premature redirection', (tester) async {
      setupScreenSize(tester);

      final storage = SessionStorage();
      storage.setItem('pharmalyx_auth_token', 'token-waiting');

      final mockClient = MockClient((request) async {
        await Future.delayed(const Duration(milliseconds: 50));
        return http.Response(
          jsonEncode({'user_id': 'u1', 'username': 'Dr. Slow'}),
          200,
        );
      });

      final appState = AppState(
        apiService: PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000'),
        storage: storage,
      );

      await tester.pumpWidget(
        ChangeNotifierProvider<AppState>.value(
          value: appState,
          child: const MaterialApp(
            home: ProtectedRoute(
              routeName: '/home',
              child: Scaffold(body: Text('Protected Content')),
            ),
          ),
        ),
      );

      expect(find.text('Initializing research workspace...'), findsOneWidget);
      expect(find.text('Protected Content'), findsNothing);
      expect(find.byType(LoginScreen), findsNothing);

      final initFuture = appState.initializeAuth();
      await tester.pump(const Duration(milliseconds: 60));
      await initFuture;
      await tester.pumpAndSettle();

      expect(find.text('Protected Content'), findsOneWidget);
    });

    test('openSession updates SessionStorage with active session ID', () async {
      final storage = SessionStorage();
      final testResp = createTestResponse();

      final mockClient = MockClient((request) async {
        if (request.url.path == '/api/v1/sessions/sess-active-storage') {
          return http.Response(
            jsonEncode({
              'session_id': 'sess-active-storage',
              'title': 'Sotorasib Analysis',
              'latest_result': {'response_payload': testResp.toJson()},
            }),
            200,
          );
        }
        return http.Response('Not Found', 404);
      });

      final appState = AppState(
        apiService: PharmalyxApiService(httpClient: mockClient, baseUrl: 'http://test-server:8000'),
        storage: storage,
      );

      await appState.openSession('sess-active-storage');

      expect(storage.getItem('pharmalyx_active_session_id'), equals('sess-active-storage'));
      expect(appState.lastActiveSessionId, equals('sess-active-storage'));
    });
  });
}
