import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:google_fonts/google_fonts.dart';

import 'providers/app_state.dart';
import 'theme/app_theme.dart';
import 'screens/onboarding_screen.dart';
import 'screens/login_screen.dart';
import 'screens/main_shell_screen.dart';
import 'screens/insights_library_screen.dart';
import 'screens/report_preview_screen.dart';
import 'screens/settings_screen.dart';
import 'screens/new_investigation_screen.dart';
import 'screens/analysis_progress_screen.dart';
import 'screens/investigation_results_screen.dart';
import 'screens/research_chat_screen.dart';
import 'screens/evidence_results_screen.dart';
import 'screens/contradiction_detail_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await dotenv.load(fileName: ".env");
  } catch (e) {
    debugPrint("dotenv load warning: $e");
  }

  final appState = AppState();
  appState.initializeAuth();

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider.value(value: appState),
      ],
      child: const PharmalyxApp(),
    ),
  );
}

class PharmalyxApp extends StatelessWidget {
  final AppState? appState;

  const PharmalyxApp({super.key, this.appState});

  @override
  Widget build(BuildContext context) {
    final materialApp = MaterialApp(
      title: 'Pharmalyx Intelligence',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      builder: (context, child) {
        return ScrollConfiguration(
          behavior: NoGlowScrollBehavior(),
          child: child!,
        );
      },
      initialRoute: '/',
      onGenerateRoute: (settings) {
        final uri = Uri.parse(settings.name ?? '/');
        final path = uri.path;

        Widget page;
        switch (path) {
          case '/':
            page = const AuthGate();
            break;
          case '/login':
            page = const LoginScreen();
            break;
          case '/home':
            page = const ProtectedRoute(routeName: '/home', child: MainShellScreen());
            break;
          case '/research':
            page = const ProtectedRoute(routeName: '/research', child: ResearchChatScreen());
            break;
          case '/evidence_results':
            page = ProtectedRoute(routeName: settings.name, child: const EvidenceResultsScreen());
            break;
          case '/contradiction_detail':
            page = ProtectedRoute(routeName: settings.name, child: const ContradictionDetailScreen());
            break;
          case '/new_investigation':
            page = const ProtectedRoute(routeName: '/new_investigation', child: NewInvestigationScreen());
            break;
          case '/analysis_progress':
            page = const ProtectedRoute(routeName: '/analysis_progress', child: AnalysisProgressScreen());
            break;
          case '/investigation_results':
            final sid = uri.queryParameters['sessionId'] ??
                uri.queryParameters['session_id'] ??
                uri.queryParameters['id'];
            page = ProtectedRoute(
              routeName: settings.name,
              child: InvestigationResultsScreen(sessionId: sid),
            );
            break;
          case '/insights_library':
            page = const ProtectedRoute(routeName: '/insights_library', child: InsightsLibraryScreen());
            break;
          case '/report_preview':
            page = ProtectedRoute(routeName: settings.name, child: const ReportPreviewScreen());
            break;
          case '/settings':
            page = const ProtectedRoute(routeName: '/settings', child: SettingsScreen());
            break;
          default:
            page = const AuthGate();
        }

        return MaterialPageRoute(
          builder: (_) => page,
          settings: settings,
        );
      },
    );

    try {
      Provider.of<AppState>(context, listen: false);
      return materialApp;
    } catch (_) {
      return ChangeNotifierProvider<AppState>(
        create: (_) {
          final state = appState ?? AppState();
          state.initializeAuth();
          return state;
        },
        child: materialApp,
      );
    }
  }
}

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});

  @override
  Widget build(BuildContext context) {
    return Consumer<AppState>(
      builder: (context, state, _) {
        if (!state.isInitialized) {
          return const _WorkspaceLoadingScaffold();
        }
        if (state.isAuthenticated) {
          return const MainShellScreen();
        }
        if (state.sessionExpired) {
          return const LoginScreen();
        }
        return const OnboardingScreen();
      },
    );
  }
}

class ProtectedRoute extends StatelessWidget {
  final Widget child;
  final String? routeName;

  const ProtectedRoute({super.key, required this.child, this.routeName});

  @override
  Widget build(BuildContext context) {
    return Consumer<AppState>(
      builder: (context, state, _) {
        if (!state.isInitialized) {
          return const _WorkspaceLoadingScaffold();
        }
        if (!state.isAuthenticated) {
          final target = routeName ?? ModalRoute.of(context)?.settings.name;
          if (target != null && target != '/login' && target != '/') {
            WidgetsBinding.instance.addPostFrameCallback((_) {
              state.setPendingRedirect(target);
            });
          }
          return const LoginScreen();
        }
        return child;
      },
    );
  }
}

class _WorkspaceLoadingScaffold extends StatelessWidget {
  const _WorkspaceLoadingScaffold();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const SizedBox(
              width: 44,
              height: 44,
              child: CircularProgressIndicator(
                strokeWidth: 3,
                color: AppTheme.primary,
              ),
            ),
            const SizedBox(height: 24),
            Text(
              'Initializing research workspace...',
              style: GoogleFonts.outfit(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: AppTheme.textPrimary,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Verifying session credentials and workspace environment.',
              style: GoogleFonts.outfit(
                fontSize: 12,
                color: AppTheme.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class NoGlowScrollBehavior extends ScrollBehavior {
  @override
  Widget buildOverscrollIndicator(BuildContext context, Widget child, ScrollableDetails details) {
    return child;
  }
}
