import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';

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
  try {
    await dotenv.load(fileName: ".env");
  } catch (e) {
    debugPrint("dotenv load warning: $e");
  }

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AppState()),
      ],
      child: const PharmalyxApp(),
    ),
  );
}

class PharmalyxApp extends StatelessWidget {
  const PharmalyxApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Pharmalyx Intelligence',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      builder: (context, child) {
        return ScrollConfiguration(
          behavior: NoGlowScrollBehavior(),
          child: child!,
        );
      },
      home: const OnboardingScreen(),
      routes: {
        '/login': (context) => const LoginScreen(),
        '/home': (context) => const MainShellScreen(),
        '/research': (context) => const ResearchChatScreen(),
        '/evidence_results': (context) => const EvidenceResultsScreen(),
        '/contradiction_detail': (context) => const ContradictionDetailScreen(),
        '/new_investigation': (context) => const NewInvestigationScreen(),
        '/analysis_progress': (context) => const AnalysisProgressScreen(),
        '/investigation_results': (context) => const InvestigationResultsScreen(),
        '/insights_library': (context) => const InsightsLibraryScreen(),
        '/report_preview': (context) => const ReportPreviewScreen(),
        '/settings': (context) => const SettingsScreen(),
      },
    );
  }
}

class NoGlowScrollBehavior extends ScrollBehavior {
  @override
  Widget buildOverscrollIndicator(BuildContext context, Widget child, ScrollableDetails details) {
    return child;
  }
}
