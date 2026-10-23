import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:intl/intl.dart';

import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../models/research_models.dart';
import '../widgets/research_guidance_sheet.dart';
import 'investigation_results_screen.dart';

class CommandCenterScreen extends StatefulWidget {
  const CommandCenterScreen({super.key});

  @override
  State<CommandCenterScreen> createState() => _CommandCenterScreenState();
}

class _CommandCenterScreenState extends State<CommandCenterScreen> {
  final TextEditingController _queryController = TextEditingController();
  static const String _defaultExampleQuery =
      'Sotorasib in KRAS G12C-mutated non-small cell lung cancer: efficacy and safety';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final appState = Provider.of<AppState>(context, listen: false);
      appState.fetchHistory();
    });
  }

  @override
  void dispose() {
    _queryController.dispose();
    super.dispose();
  }

  void _submitQuery([String? queryOverride]) {
    final text = (queryOverride ?? _queryController.text).trim();
    if (text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please enter a clinical research question or tap the verified example.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }

    final appState = Provider.of<AppState>(context, listen: false);
    appState.setTabIndex(1);
    appState.submitResearchQuery(text);
  }

  void _openInvestigation(BuildContext context, Map<String, dynamic> item) async {
    final appState = Provider.of<AppState>(context, listen: false);
    PharmalyxQueryResponse? resp = item['response'] as PharmalyxQueryResponse?;
    final sessionId = item['session_id'] as String?;

    if ((resp == null || resp.evidenceCards.isEmpty) && sessionId != null && sessionId.trim().isNotEmpty) {
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (_) => const Center(child: CircularProgressIndicator()),
      );
      resp = await appState.openSession(sessionId.trim());
      if (context.mounted) Navigator.pop(context);
    } else if (sessionId != null && sessionId.trim().isNotEmpty) {
      appState.openSession(sessionId.trim());
    }

    if (resp != null && context.mounted) {
      final sid = sessionId ?? resp.sessionId;
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => InvestigationResultsScreen(sessionId: sid),
          settings: RouteSettings(
            name: '/investigation_results?sessionId=$sid',
            arguments: resp,
          ),
        ),
      );
    } else if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Could not load investigation results for this session.'),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final isDesktop = AppTheme.isDesktop(context);

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: AppTheme.primaryLight,
                borderRadius: BorderRadius.circular(AppRadius.sm),
              ),
              child: const FaIcon(FontAwesomeIcons.dna, size: 18, color: AppTheme.primary),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'PHARMALYX',
                    style: GoogleFonts.outfit(
                      fontWeight: FontWeight.w800,
                      letterSpacing: 1.5,
                      fontSize: 16,
                      color: AppTheme.textPrimary,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                  Text(
                    'Research Intelligence Workstation',
                    style: GoogleFonts.outfit(
                      fontSize: 11,
                      fontWeight: FontWeight.w500,
                      color: AppTheme.textSecondary,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.circleQuestion, size: 18, color: AppTheme.primary),
            tooltip: 'Research Methodology & Guidance',
            onPressed: () => ResearchGuidanceSheet.show(
              context,
              onTryExampleQuery: () {
                _queryController.text = _defaultExampleQuery;
                _submitQuery(_defaultExampleQuery);
              },
            ),
          ),
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.arrowsRotate, size: 16, color: AppTheme.textSecondary),
            tooltip: 'Refresh Recent Investigations',
            onPressed: () {
              Provider.of<AppState>(context, listen: false).fetchHistory();
            },
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: Container(
        decoration: const BoxDecoration(
          gradient: AppTheme.backgroundGradient,
        ),
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1200),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Section: Welcome & Purpose
                  _buildWelcomeHeader(context),
                  const SizedBox(height: 24),

                  // Action 1: New Investigation Entry Point
                  _buildNewInvestigationCard(context),
                  const SizedBox(height: 32),

                  // Actions 3, 4, 5: Quick Destination Shortcuts
                  _buildQuickDestinations(context),
                  const SizedBox(height: 36),

                  // Responsive Split: Desktop side-by-side or Mobile stacked
                  if (isDesktop)
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        // Left Column (65%): Recent Investigations (Action 2)
                        Expanded(
                          flex: 65,
                          child: _buildRecentInvestigationsSection(context),
                        ),
                        const SizedBox(width: 24),
                        // Right Column (35%): Verified Sources & Architecture
                        Expanded(
                          flex: 35,
                          child: _buildConnectedSourcesCard(context),
                        ),
                      ],
                    )
                  else ...[
                    // Mobile / Tablet stacked
                    _buildRecentInvestigationsSection(context),
                    const SizedBox(height: 32),
                    _buildConnectedSourcesCard(context),
                  ],

                  const SizedBox(height: 48),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildWelcomeHeader(BuildContext context) {
    return Consumer<AppState>(
      builder: (context, state, _) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 10,
              runSpacing: 8,
              children: [
                Text(
                  'Welcome, ${state.userName}',
                  style: GoogleFonts.outfit(
                    fontSize: 24,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: AppTheme.primaryLight,
                    borderRadius: BorderRadius.circular(AppRadius.sm),
                    border: Border.all(color: AppTheme.primary.withValues(alpha: 0.2)),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        width: 7,
                        height: 7,
                        decoration: const BoxDecoration(
                          color: AppTheme.success,
                          shape: BoxShape.circle,
                        ),
                      ),
                      const SizedBox(width: 6),
                      Text(
                        'Workstation Online',
                        style: GoogleFonts.outfit(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: AppTheme.primary,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              'Pharmalyx synthesizes clinical trials, PubMed literature, and contradiction intelligence into validated dossiers.',
              style: GoogleFonts.outfit(
                fontSize: 14,
                color: AppTheme.textSecondary,
                height: 1.4,
              ),
            ),
          ],
        );
      },
    );
  }

  /// Action 1: Start a New Investigation (Research Question Entry Point)
  Widget _buildNewInvestigationCard(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.xl),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 16,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: AppTheme.primaryLight,
                  borderRadius: BorderRadius.circular(AppRadius.md),
                ),
                child: const FaIcon(FontAwesomeIcons.flask, size: 16, color: AppTheme.primary),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'START A RESEARCH INVESTIGATION',
                      style: GoogleFonts.outfit(
                        fontSize: 13,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 1.2,
                        color: AppTheme.primary,
                      ),
                    ),
                    Text(
                      'Enter a molecule, clinical trial, or condition to retrieve and evaluate peer-reviewed evidence',
                      style: GoogleFonts.outfit(
                        fontSize: 12,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),

          // Search Field & Action Button
          AppTheme.isMobile(context)
              ? Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    TextField(
                      controller: _queryController,
                      textInputAction: TextInputAction.search,
                      onSubmitted: (val) => _submitQuery(val),
                      decoration: InputDecoration(
                        hintText: 'e.g. Sotorasib in KRAS G12C NSCLC: efficacy and safety',
                        hintStyle: GoogleFonts.outfit(color: AppTheme.textMuted, fontSize: 13),
                        prefixIcon: const Icon(Icons.search, color: AppTheme.primary),
                        suffixIcon: _queryController.text.isNotEmpty
                            ? IconButton(
                                icon: const Icon(Icons.clear, size: 18, color: AppTheme.textSecondary),
                                onPressed: () => setState(() => _queryController.clear()),
                              )
                            : null,
                        filled: true,
                        fillColor: AppTheme.background,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                      ),
                    ),
                    const SizedBox(height: 12),
                    ElevatedButton.icon(
                      onPressed: () => _submitQuery(),
                      icon: const FaIcon(FontAwesomeIcons.magnifyingGlass, size: 14),
                      label: const Text('Investigate'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.primary,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 14),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(AppRadius.md),
                        ),
                      ),
                    ),
                  ],
                )
              : Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _queryController,
                        textInputAction: TextInputAction.search,
                        onSubmitted: (val) => _submitQuery(val),
                        decoration: InputDecoration(
                          hintText: 'e.g. Sotorasib in KRAS G12C-mutated non-small cell lung cancer: efficacy and safety',
                          hintStyle: GoogleFonts.outfit(color: AppTheme.textMuted, fontSize: 14),
                          prefixIcon: const Icon(Icons.search, color: AppTheme.primary),
                          suffixIcon: _queryController.text.isNotEmpty
                              ? IconButton(
                                  icon: const Icon(Icons.clear, size: 18, color: AppTheme.textSecondary),
                                  onPressed: () => setState(() => _queryController.clear()),
                                )
                              : null,
                          filled: true,
                          fillColor: AppTheme.background,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    ElevatedButton.icon(
                      onPressed: () => _submitQuery(),
                      icon: const FaIcon(FontAwesomeIcons.magnifyingGlass, size: 14),
                      label: const Text('Investigate'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.primary,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 16),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(AppRadius.md),
                        ),
                      ),
                    ),
                  ],
                ),
          const SizedBox(height: 16),

          // Clearly Marked Example Query Pill
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: AppTheme.secondaryLight,
              borderRadius: BorderRadius.circular(AppRadius.md),
              border: Border.all(color: AppTheme.secondary.withValues(alpha: 0.2)),
            ),
            child: AppTheme.isMobile(context)
                ? Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const FaIcon(FontAwesomeIcons.lightbulb, size: 13, color: AppTheme.secondary),
                          const SizedBox(width: 8),
                          Text(
                            'EXAMPLE QUERY',
                            style: GoogleFonts.outfit(
                              fontSize: 11,
                              fontWeight: FontWeight.w700,
                              letterSpacing: 0.8,
                              color: AppTheme.secondary,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        '“$_defaultExampleQuery”',
                        style: GoogleFonts.outfit(fontSize: 12, fontStyle: FontStyle.italic, color: AppTheme.textPrimary),
                      ),
                      const SizedBox(height: 10),
                      Align(
                        alignment: Alignment.centerRight,
                        child: TextButton.icon(
                          onPressed: () {
                            setState(() {
                              _queryController.text = _defaultExampleQuery;
                            });
                            _submitQuery(_defaultExampleQuery);
                          },
                          icon: const FaIcon(FontAwesomeIcons.play, size: 11, color: AppTheme.secondary),
                          label: Text(
                            'Try Example',
                            style: GoogleFonts.outfit(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.secondary,
                            ),
                          ),
                          style: TextButton.styleFrom(
                            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                            backgroundColor: Colors.white,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(AppRadius.sm),
                              side: BorderSide(color: AppTheme.secondary.withValues(alpha: 0.3)),
                            ),
                          ),
                        ),
                      ),
                    ],
                  )
                : Row(
                    children: [
                      const FaIcon(FontAwesomeIcons.lightbulb, size: 14, color: AppTheme.secondary),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text.rich(
                          TextSpan(
                            style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.textPrimary),
                            children: const [
                              TextSpan(
                                text: 'EXAMPLE QUERY: ',
                                style: TextStyle(fontWeight: FontWeight.w700, color: AppTheme.secondary),
                              ),
                              TextSpan(
                                text: '“$_defaultExampleQuery”',
                                style: TextStyle(fontStyle: FontStyle.italic),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      TextButton.icon(
                        onPressed: () {
                          setState(() {
                            _queryController.text = _defaultExampleQuery;
                          });
                          _submitQuery(_defaultExampleQuery);
                        },
                        icon: const FaIcon(FontAwesomeIcons.play, size: 11, color: AppTheme.secondary),
                        label: Text(
                          'Try Example',
                          style: GoogleFonts.outfit(
                            fontSize: 12,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.secondary,
                          ),
                        ),
                        style: TextButton.styleFrom(
                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                          backgroundColor: Colors.white,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(AppRadius.sm),
                            side: BorderSide(color: AppTheme.secondary.withValues(alpha: 0.3)),
                          ),
                        ),
                      ),
                    ],
                  ),
          ),
        ],
      ),
    );
  }

  /// Actions 3, 4, 5: Quick Destination Shortcuts
  Widget _buildQuickDestinations(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final cardWidth = constraints.maxWidth > 700
            ? (constraints.maxWidth - 32) / 3
            : constraints.maxWidth;

        return Wrap(
          spacing: 16,
          runSpacing: 16,
          children: [
            // Action 3: Evidence Library
            SizedBox(
              width: cardWidth,
              child: _buildActionCard(
                context,
                title: 'Evidence Library',
                badgeText: 'Saved Evidence',
                badgeColor: AppTheme.secondary,
                description: 'Explore past clinical dossiers, study citations, and evidence quality rankings.',
                icon: FontAwesomeIcons.bookOpen,
                iconColor: AppTheme.secondary,
                buttonLabel: 'Open Library',
                onTap: () {
                  Provider.of<AppState>(context, listen: false).setTabIndex(2);
                },
              ),
            ),

            // Action 4: Reopen Generated Reports
            SizedBox(
              width: cardWidth,
              child: Consumer<AppState>(
                builder: (context, state, _) {
                  final hasActiveReport = state.latestResearchResponse != null;
                  return _buildActionCard(
                    context,
                    title: 'Executive Reports',
                    badgeText: hasActiveReport ? 'Report Ready' : 'Dossier Export',
                    badgeColor: hasActiveReport ? AppTheme.success : AppTheme.primary,
                    description: hasActiveReport
                        ? 'View or export the active dossier for “${state.latestResearchResponse?.primaryMolecule}”.'
                        : 'Access generated synthesis briefings, contradiction reports, and validated PDF exports.',
                    icon: FontAwesomeIcons.fileLines,
                    iconColor: AppTheme.primary,
                    buttonLabel: hasActiveReport ? 'View Active Report' : 'Browse Reports',
                    onTap: () {
                      if (hasActiveReport) {
                        Navigator.pushNamed(context, '/report_preview');
                      } else {
                        // Open library to select past report
                        state.setTabIndex(2);
                      }
                    },
                  );
                },
              ),
            ),

            // Action 5: Find Guidance on Using Pharmalyx
            SizedBox(
              width: cardWidth,
              child: _buildActionCard(
                context,
                title: 'Research Guidance',
                badgeText: 'User Guide',
                badgeColor: const Color(0xFF00897B),
                description: 'Understand Evidence Quality Scores (EQS), Pairwise NLI, and literature validation.',
                icon: FontAwesomeIcons.circleQuestion,
                iconColor: const Color(0xFF00897B),
                buttonLabel: 'Read Methodology',
                onTap: () => ResearchGuidanceSheet.show(
                  context,
                  onTryExampleQuery: () {
                    _queryController.text = _defaultExampleQuery;
                    _submitQuery(_defaultExampleQuery);
                  },
                ),
              ),
            ),
          ],
        );
      },
    );
  }

  Widget _buildActionCard(
    BuildContext context, {
    required String title,
    required String badgeText,
    required Color badgeColor,
    required String description,
    required FaIconData icon,
    required Color iconColor,
    required String buttonLabel,
    required VoidCallback onTap,
  }) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.02),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: iconColor.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(AppRadius.md),
                ),
                child: FaIcon(icon, size: 16, color: iconColor),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: badgeColor.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(AppRadius.sm),
                  border: Border.all(color: badgeColor.withValues(alpha: 0.3)),
                ),
                child: Text(
                  badgeText,
                  style: GoogleFonts.outfit(
                    fontSize: 10,
                    fontWeight: FontWeight.w700,
                    color: badgeColor,
                    letterSpacing: 0.5,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            title,
            style: GoogleFonts.outfit(
              fontSize: 16,
              fontWeight: FontWeight.w700,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            description,
            style: GoogleFonts.outfit(
              fontSize: 13,
              color: AppTheme.textSecondary,
              height: 1.4,
            ),
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
          ),
          const SizedBox(height: 16),
          InkWell(
            borderRadius: BorderRadius.circular(AppRadius.sm),
            onTap: onTap,
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  buttonLabel,
                  style: GoogleFonts.outfit(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    color: iconColor,
                  ),
                ),
                const SizedBox(width: 6),
                FaIcon(FontAwesomeIcons.arrowRight, size: 11, color: iconColor),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// Action 2: Continue a Recent Investigation (Genuine Persisted Data)
  Widget _buildRecentInvestigationsSection(BuildContext context) {
    return Consumer<AppState>(
      builder: (context, state, _) {
        final history = state.history;

        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    const FaIcon(FontAwesomeIcons.clockRotateLeft, size: 14, color: AppTheme.primary),
                    const SizedBox(width: 8),
                    Text(
                      'RECENT INVESTIGATIONS',
                      style: GoogleFonts.outfit(
                        fontSize: 13,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 1.5,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                    if (history.isNotEmpty) ...[
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppTheme.primaryLight,
                          borderRadius: BorderRadius.circular(AppRadius.full),
                        ),
                        child: Text(
                          '${history.length}',
                          style: GoogleFonts.outfit(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.primary,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
                if (history.isNotEmpty)
                  TextButton.icon(
                    onPressed: () => state.setTabIndex(2),
                    icon: const Text('View All in Library'),
                    label: const FaIcon(FontAwesomeIcons.arrowRight, size: 11),
                    style: TextButton.styleFrom(
                      foregroundColor: AppTheme.primary,
                      textStyle: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.w600),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 12),

            if (state.isLoadingHistory && history.isEmpty)
              Container(
                height: 180,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(AppRadius.lg),
                  border: Border.all(color: AppTheme.cardBorder),
                ),
                child: const Center(
                  child: CircularProgressIndicator(),
                ),
              )
            else if (history.isEmpty)
              _buildEmptyInvestigationsState(context)
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: history.length > 4 ? 4 : history.length,
                separatorBuilder: (_, __) => const SizedBox(height: 12),
                itemBuilder: (context, index) {
                  final item = history[index];
                  return _buildInvestigationItemCard(context, item);
                },
              ),
          ],
        );
      },
    );
  }

  Widget _buildEmptyInvestigationsState(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 36),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.background,
              shape: BoxShape.circle,
              border: Border.all(color: AppTheme.cardBorder),
            ),
            child: const FaIcon(FontAwesomeIcons.folderOpen, size: 32, color: AppTheme.textMuted),
          ),
          const SizedBox(height: 16),
          Text(
            'No Previous Investigations Found',
            style: GoogleFonts.outfit(
              fontSize: 16,
              fontWeight: FontWeight.w700,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Enter a research query above or test the verified example query to run your first synthesis.',
            textAlign: TextAlign.center,
            style: GoogleFonts.outfit(
              fontSize: 13,
              color: AppTheme.textSecondary,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 18),
          ElevatedButton.icon(
            onPressed: () {
              _queryController.text = _defaultExampleQuery;
              _submitQuery(_defaultExampleQuery);
            },
            icon: const FaIcon(FontAwesomeIcons.flask, size: 12),
            label: const Text('Run Example Investigation'),
            style: ElevatedButton.styleFrom(
              backgroundColor: AppTheme.primary,
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
              textStyle: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildInvestigationItemCard(BuildContext context, Map<String, dynamic> item) {
    final query = item['query'] as String? ?? 'Research Investigation';
    final molecule = item['molecule'] as String? ?? 'Unspecified';
    final timestamp = item['timestamp'] as DateTime?;
    final dateStr = timestamp != null
        ? DateFormat('MMM d, y • h:mm a').format(timestamp)
        : 'Saved Session';
    final evidenceCount = item['evidence_count'] as int? ?? 0;
    final contradictionsCount = item['contradictions_count'] as int? ?? 0;
    final strength = item['strength'] as String? ?? 'Moderate';
    final summary = item['summary'] as String? ?? '';

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.02),
            blurRadius: 6,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          onTap: () => _openInvestigation(context, item),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Header row: Molecule badge & Date
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                      decoration: BoxDecoration(
                        color: AppTheme.primaryLight,
                        borderRadius: BorderRadius.circular(AppRadius.sm),
                        border: Border.all(color: AppTheme.primary.withValues(alpha: 0.2)),
                      ),
                      child: Text(
                        molecule.toUpperCase(),
                        style: GoogleFonts.outfit(
                          fontSize: 11,
                          fontWeight: FontWeight.w800,
                          color: AppTheme.primary,
                          letterSpacing: 0.8,
                        ),
                      ),
                    ),
                    const Spacer(),
                    Text(
                      dateStr,
                      style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.textMuted),
                    ),
                  ],
                ),
                const SizedBox(height: 12),

                // Investigation Title
                Text(
                  query,
                  style: GoogleFonts.outfit(
                    fontSize: 15,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                  ),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),

                if (summary.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    summary,
                    style: GoogleFonts.outfit(
                      fontSize: 13,
                      color: AppTheme.textSecondary,
                      height: 1.4,
                    ),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                ],

                const SizedBox(height: 14),

                // Accessible Semantic Badges
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    AppTheme.buildSourceCountBadge(evidenceCount),
                    AppTheme.buildContradictionBadge(contradictionsCount),
                    AppTheme.buildEvidenceStrengthBadge(strength),
                  ],
                ),

                const SizedBox(height: 14),
                const Divider(height: 1, color: AppTheme.cardBorder),
                const SizedBox(height: 10),

                // Continue CTA
                Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [
                    Text(
                      'Continue Investigation',
                      style: GoogleFonts.outfit(
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.primary,
                      ),
                    ),
                    const SizedBox(width: 6),
                    const Icon(Icons.arrow_forward_rounded, size: 16, color: AppTheme.primary),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  /// System Status: Connected Repositories & Synthesis Architecture
  Widget _buildConnectedSourcesCard(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(22),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.lg),
        border: Border.all(color: AppTheme.cardBorder, width: 1),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.02),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.primaryLight,
                  borderRadius: BorderRadius.circular(AppRadius.sm),
                ),
                child: const FaIcon(FontAwesomeIcons.server, size: 14, color: AppTheme.primary),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'CONNECTED REPOSITORIES',
                  style: GoogleFonts.outfit(
                    fontSize: 12,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 1.2,
                    color: AppTheme.textPrimary,
                  ),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),

          _buildSourceStatusRow(
            title: 'PubMed Central',
            description: 'Biomedical peer-reviewed literature',
            status: 'Active Feed',
            icon: FontAwesomeIcons.bookMedical,
          ),
          const Divider(height: 18, color: AppTheme.cardBorder),
          _buildSourceStatusRow(
            title: 'ClinicalTrials.gov',
            description: 'Active, completed & recruiting trials',
            status: 'Active Registry',
            icon: FontAwesomeIcons.notesMedical,
          ),
          const Divider(height: 18, color: AppTheme.cardBorder),
          _buildSourceStatusRow(
            title: 'DrugBank Open Data',
            description: 'Mechanism of action & targets',
            status: 'Active Pharmacology',
            icon: FontAwesomeIcons.capsules,
          ),

          const SizedBox(height: 20),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: AppTheme.background,
              borderRadius: BorderRadius.circular(AppRadius.md),
              border: Border.all(color: AppTheme.cardBorder),
            ),
            child: Row(
              children: [
                const FaIcon(FontAwesomeIcons.microchip, size: 14, color: AppTheme.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    '6-Agent Synthesis Engine: QUA → RA → ERA → CDA → SA → RGA',
                    style: GoogleFonts.outfit(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSourceStatusRow({
    required String title,
    required String description,
    required String status,
    required FaIconData icon,
  }) {
    return Row(
      children: [
        FaIcon(icon, size: 16, color: AppTheme.secondary),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: GoogleFonts.outfit(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.textPrimary,
                ),
              ),
              Text(
                description,
                style: GoogleFonts.outfit(
                  fontSize: 11,
                  color: AppTheme.textSecondary,
                ),
              ),
            ],
          ),
        ),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
          decoration: BoxDecoration(
            color: AppTheme.successLight,
            borderRadius: BorderRadius.circular(AppRadius.sm),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 5,
                height: 5,
                decoration: const BoxDecoration(
                  color: AppTheme.success,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 4),
              Text(
                status,
                style: GoogleFonts.outfit(
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                  color: AppTheme.success,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
