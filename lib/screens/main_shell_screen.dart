import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/research_guidance_sheet.dart';
import 'command_center_screen.dart';
import 'research_chat_screen.dart';
import 'insights_library_screen.dart';
import 'settings_screen.dart';
import 'activity_screen.dart';

class MainShellScreen extends StatefulWidget {
  const MainShellScreen({super.key});

  @override
  State<MainShellScreen> createState() => _MainShellScreenState();
}

class _MainShellScreenState extends State<MainShellScreen> {
  final List<Widget> _screens = const [
    CommandCenterScreen(),
    ResearchChatScreen(),
    InsightsLibraryScreen(),
    ActivityScreen(),
    SettingsScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final isDesktop = MediaQuery.sizeOf(context).width >= 1024;

    return Consumer<AppState>(
      builder: (context, state, _) {
        return PopScope(
          canPop: state.selectedTabIndex == 0,
          onPopInvokedWithResult: (didPop, _) {
            if (!didPop) {
              state.setTabIndex(0);
            }
          },
          child: Scaffold(
            backgroundColor: AppTheme.background,
            body: isDesktop
                ? Row(
                    children: [
                      // Desktop Navigation Rail
                      _buildDesktopRail(context, state),
                      const VerticalDivider(width: 1, thickness: 1, color: AppTheme.cardBorder),
                      // Main Content Area
                      Expanded(
                        child: IndexedStack(
                          index: state.selectedTabIndex,
                          children: _screens,
                        ),
                      ),
                    ],
                  )
                : IndexedStack(
                    index: state.selectedTabIndex,
                    children: _screens,
                  ),
            bottomNavigationBar: isDesktop
                ? null
                : NavigationBar(
                    backgroundColor: Colors.white,
                    elevation: 8,
                    height: 68,
                    selectedIndex: state.selectedTabIndex,
                    onDestinationSelected: (index) => state.setTabIndex(index),
                    destinations: const [
                      NavigationDestination(
                        icon: FaIcon(FontAwesomeIcons.house, size: 19),
                        selectedIcon: FaIcon(FontAwesomeIcons.house, size: 19, color: AppTheme.primary),
                        label: 'Dashboard',
                        tooltip: 'Research Dashboard & Start',
                      ),
                      NavigationDestination(
                        icon: FaIcon(FontAwesomeIcons.flask, size: 19),
                        selectedIcon: FaIcon(FontAwesomeIcons.flask, size: 19, color: AppTheme.primary),
                        label: 'Research',
                        tooltip: 'Interactive Research Pipeline',
                      ),
                      NavigationDestination(
                        icon: FaIcon(FontAwesomeIcons.bookOpen, size: 19),
                        selectedIcon: FaIcon(FontAwesomeIcons.bookOpen, size: 19, color: AppTheme.primary),
                        label: 'Library',
                        tooltip: 'Saved Evidence & Past Sessions',
                      ),
                      NavigationDestination(
                        icon: FaIcon(FontAwesomeIcons.chartLine, size: 19),
                        selectedIcon: FaIcon(FontAwesomeIcons.chartLine, size: 19, color: AppTheme.primary),
                        label: 'Activity',
                        tooltip: 'System Pipeline Activity',
                      ),
                      NavigationDestination(
                        icon: FaIcon(FontAwesomeIcons.gear, size: 19),
                        selectedIcon: FaIcon(FontAwesomeIcons.gear, size: 19, color: AppTheme.primary),
                        label: 'Settings',
                        tooltip: 'Source & User Settings',
                      ),
                    ],
                  ),
          ),
        );
      },
    );
  }

  Widget _buildDesktopRail(BuildContext context, AppState state) {
    return NavigationRail(
      selectedIndex: state.selectedTabIndex,
      onDestinationSelected: (index) => state.setTabIndex(index),
      labelType: NavigationRailLabelType.all,
      minWidth: 84,
      useIndicator: true,
      indicatorColor: AppTheme.primaryLight,
      backgroundColor: Colors.white,
      leading: Padding(
        padding: const EdgeInsets.only(top: 16.0, bottom: 20.0),
        child: Column(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: AppTheme.primaryLight,
                borderRadius: BorderRadius.circular(AppRadius.md),
              ),
              child: const FaIcon(FontAwesomeIcons.dna, size: 20, color: AppTheme.primary),
            ),
            const SizedBox(height: 6),
            Text(
              'PHARMALYX',
              style: GoogleFonts.outfit(
                fontSize: 10,
                fontWeight: FontWeight.w800,
                letterSpacing: 1.2,
                color: AppTheme.textPrimary,
              ),
            ),
          ],
        ),
      ),
      trailing: Expanded(
        child: Align(
          alignment: Alignment.bottomCenter,
          child: Padding(
            padding: const EdgeInsets.only(bottom: 20.0),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  icon: const FaIcon(FontAwesomeIcons.circleQuestion, size: 18, color: AppTheme.textSecondary),
                  tooltip: 'Research Methodology & Guidance',
                  onPressed: () => ResearchGuidanceSheet.show(context),
                ),
                const SizedBox(height: 8),
                Tooltip(
                  message: 'Logged in as ${state.userName}',
                  child: CircleAvatar(
                    radius: 16,
                    backgroundColor: AppTheme.primaryLight,
                    child: Text(
                      state.userName.isNotEmpty ? state.userName[0].toUpperCase() : 'U',
                      style: GoogleFonts.outfit(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.primary,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      destinations: const [
        NavigationRailDestination(
          icon: FaIcon(FontAwesomeIcons.house, size: 18),
          selectedIcon: FaIcon(FontAwesomeIcons.house, size: 18, color: AppTheme.primary),
          label: Text('Dashboard'),
        ),
        NavigationRailDestination(
          icon: FaIcon(FontAwesomeIcons.flask, size: 18),
          selectedIcon: FaIcon(FontAwesomeIcons.flask, size: 18, color: AppTheme.primary),
          label: Text('Research'),
        ),
        NavigationRailDestination(
          icon: FaIcon(FontAwesomeIcons.bookOpen, size: 18),
          selectedIcon: FaIcon(FontAwesomeIcons.bookOpen, size: 18, color: AppTheme.primary),
          label: Text('Library'),
        ),
        NavigationRailDestination(
          icon: FaIcon(FontAwesomeIcons.chartLine, size: 18),
          selectedIcon: FaIcon(FontAwesomeIcons.chartLine, size: 18, color: AppTheme.primary),
          label: Text('Activity'),
        ),
        NavigationRailDestination(
          icon: FaIcon(FontAwesomeIcons.gear, size: 18),
          selectedIcon: FaIcon(FontAwesomeIcons.gear, size: 18, color: AppTheme.primary),
          label: Text('Settings'),
        ),
      ],
    );
  }
}
