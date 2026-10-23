import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:intl/intl.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../models/research_models.dart';
import 'investigation_results_screen.dart';

class InsightsLibraryScreen extends StatefulWidget {
  const InsightsLibraryScreen({super.key});

  @override
  State<InsightsLibraryScreen> createState() => _InsightsLibraryScreenState();
}

class _InsightsLibraryScreenState extends State<InsightsLibraryScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      Provider.of<AppState>(context, listen: false).fetchHistory();
    });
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
      if (context.mounted) Navigator.pop(context); // dismiss loading
    } else if (sessionId != null && sessionId.trim().isNotEmpty) {
      // Sync active session in appState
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
        const SnackBar(content: Text('Could not load investigation results for this session.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      extendBodyBehindAppBar: true,
      appBar: AppBar(
        title: Text(
          'Insights Library',
          style: GoogleFonts.outfit(fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
        ),
        backgroundColor: Colors.transparent,
        actions: [
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.arrowsRotate, size: 16),
            tooltip: 'Refresh',
            onPressed: () {
              Provider.of<AppState>(context, listen: false).fetchHistory();
            },
          ),
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.trash, size: 16),
            tooltip: 'Clear History',
            onPressed: () {
              showDialog(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('Clear All History?'),
                  content: const Text('This will delete all saved sessions and investigation results from local storage.'),
                  actions: [
                    TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
                    TextButton(
                      onPressed: () {
                        Navigator.pop(ctx);
                        Provider.of<AppState>(context, listen: false).clearHistory();
                      },
                      child: const Text('Clear', style: TextStyle(color: Colors.red)),
                    ),
                  ],
                ),
              );
            },
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: Container(
        decoration: const BoxDecoration(
          gradient: AppTheme.backgroundGradient,
        ),
        child: Consumer<AppState>(
          builder: (context, state, _) {
            if (state.isLoadingHistory && state.history.isEmpty) {
              return const Center(child: CircularProgressIndicator());
            }

            if (state.history.isEmpty) {
              return Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const FaIcon(FontAwesomeIcons.folderOpen, size: 64, color: Colors.grey),
                    const SizedBox(height: 24),
                    Text('No past investigations found.', style: GoogleFonts.outfit(color: Colors.grey[400], fontSize: 16)),
                    const SizedBox(height: 16),
                    ElevatedButton.icon(
                      onPressed: () => Navigator.pushNamed(context, '/new_investigation'),
                      icon: const Icon(Icons.add),
                      label: const Text('New Analysis'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.white,
                        foregroundColor: AppTheme.primary,
                        elevation: 2,
                      ),
                    )
                  ],
                ),
              );
            }

            return RefreshIndicator(
              onRefresh: () => state.fetchHistory(),
              child: ListView.separated(
                padding: const EdgeInsets.fromLTRB(24, 120, 24, 100),
                itemCount: state.history.length,
                separatorBuilder: (_, __) => const SizedBox(height: 16),
                itemBuilder: (context, index) {
                  final item = state.history[index];
                  final query = item['query'] ?? 'Unknown Query';
                  final molecule = item['molecule'] ?? 'Unspecified';
                  final timestamp = item['timestamp'] as DateTime?;
                  final dateStr = timestamp != null ? DateFormat('MMM d, y • h:mm a').format(timestamp) : 'Unknown Date';
                  final sessionId = item['session_id'] as String?;

                  return InkWell(
                    borderRadius: BorderRadius.circular(20),
                    onTap: () => _openInvestigation(context, item),
                    child: Container(
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
                        boxShadow: [
                          BoxShadow(color: Colors.black.withValues(alpha: 0.03), blurRadius: 10, offset: const Offset(0, 4)),
                        ],
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                decoration: BoxDecoration(
                                  color: AppTheme.primary.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(6),
                                  border: Border.all(color: AppTheme.primary.withValues(alpha: 0.2)),
                                ),
                                child: Text(
                                  molecule.toUpperCase(),
                                  style: GoogleFonts.outfit(
                                    fontSize: 10,
                                    fontWeight: FontWeight.w800,
                                    color: AppTheme.primary,
                                    letterSpacing: 1,
                                  ),
                                ),
                              ),
                              const Spacer(),
                              Text(dateStr, style: GoogleFonts.outfit(fontSize: 12, color: Colors.grey[400])),
                              if (sessionId != null) ...[
                                const SizedBox(width: 8),
                                IconButton(
                                  icon: const Icon(Icons.delete_outline, size: 18, color: Colors.grey),
                                  padding: EdgeInsets.zero,
                                  constraints: const BoxConstraints(),
                                  onPressed: () {
                                    state.deleteSession(sessionId);
                                  },
                                ),
                              ],
                            ],
                          ),
                          const SizedBox(height: 14),
                          Text(
                            query,
                            style: GoogleFonts.outfit(
                              fontSize: 16,
                              fontWeight: FontWeight.w600,
                              color: AppTheme.textPrimary,
                            ),
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                          if ((item['summary'] as String? ?? '').isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Text(
                              item['summary'] as String,
                              style: GoogleFonts.outfit(fontSize: 13, color: AppTheme.textSecondary),
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ],
                          const SizedBox(height: 14),
                          Divider(color: Colors.black.withValues(alpha: 0.05)),
                          const SizedBox(height: 8),
                          Row(
                            children: [
                              FaIcon(FontAwesomeIcons.eye, size: 14, color: Colors.grey[400]),
                              const SizedBox(width: 8),
                              Text('View Analysis Report', style: GoogleFonts.outfit(fontSize: 13, color: Colors.grey[500])),
                              const Spacer(),
                              const Icon(Icons.arrow_forward_ios, size: 14, color: AppTheme.primary),
                            ],
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
            );
          },
        ),
      ),
    );
  }
}
