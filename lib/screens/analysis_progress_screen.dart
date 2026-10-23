import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';

class AnalysisProgressScreen extends StatefulWidget {
  const AnalysisProgressScreen({super.key});

  @override
  State<AnalysisProgressScreen> createState() => _AnalysisProgressScreenState();
}

class _AnalysisProgressScreenState extends State<AnalysisProgressScreen> {

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _checkCompletion();
    });
  }

  void _checkCompletion() {
    final state = Provider.of<AppState>(context, listen: false);
    if (!state.isResearching && state.latestResearchResponse != null) {
      final sid = state.currentSessionId;
      if (sid.isNotEmpty) {
        Navigator.pushReplacementNamed(
          context,
          '/investigation_results?sessionId=$sid',
          arguments: state.latestResearchResponse,
        );
      } else {
        Navigator.pushReplacementNamed(
          context,
          '/investigation_results',
          arguments: state.latestResearchResponse,
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          key: const Key('analysisProgressBackButton'),
          icon: const FaIcon(FontAwesomeIcons.arrowLeft, size: 20, color: AppTheme.textPrimary),
          onPressed: () {
            if (Navigator.canPop(context)) {
              Navigator.pop(context);
            } else {
              Navigator.pushReplacementNamed(context, '/home');
            }
          },
        ),
      ),
      body: Consumer<AppState>(
        builder: (context, state, _) {
          if (!state.isResearching && state.latestResearchResponse != null) {
            WidgetsBinding.instance.addPostFrameCallback((_) {
              Navigator.pushReplacementNamed(context, '/investigation_results');
            });
          }

          if (!state.isResearching && state.researchError != null) {
            return SafeArea(
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 600),
                  child: Padding(
                    padding: const EdgeInsets.all(24.0),
                    child: Container(
                      padding: const EdgeInsets.all(32),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(color: AppTheme.error.withValues(alpha: 0.3)),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.05),
                            blurRadius: 15,
                            offset: const Offset(0, 5),
                          ),
                        ],
                      ),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Container(
                            padding: const EdgeInsets.all(16),
                            decoration: BoxDecoration(
                              color: AppTheme.error.withValues(alpha: 0.1),
                              shape: BoxShape.circle,
                            ),
                            child: const FaIcon(
                              FontAwesomeIcons.triangleExclamation,
                              color: AppTheme.error,
                              size: 36,
                            ),
                          ),
                          const SizedBox(height: 20),
                          Text(
                            'Pipeline Execution Error',
                            style: GoogleFonts.outfit(
                              fontSize: 22,
                              fontWeight: FontWeight.bold,
                              color: AppTheme.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            state.researchError ?? 'An unexpected error occurred during research execution.',
                            textAlign: TextAlign.center,
                            style: GoogleFonts.outfit(
                              fontSize: 14,
                              color: AppTheme.textSecondary,
                              height: 1.5,
                            ),
                          ),
                          const SizedBox(height: 28),
                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  key: const Key('pipelineErrorBackButton'),
                                  onPressed: () {
                                    if (Navigator.canPop(context)) {
                                      Navigator.pop(context);
                                    } else {
                                      Navigator.pushReplacementNamed(context, '/home');
                                    }
                                  },
                                  style: OutlinedButton.styleFrom(
                                    padding: const EdgeInsets.symmetric(vertical: 14),
                                    shape: RoundedRectangleBorder(
                                      borderRadius: BorderRadius.circular(12),
                                    ),
                                  ),
                                  child: Text('Dashboard', style: GoogleFonts.outfit(fontWeight: FontWeight.w600)),
                                ),
                              ),
                              if (state.currentQuery.isNotEmpty) ...[
                                const SizedBox(width: 16),
                                Expanded(
                                  child: ElevatedButton(
                                    key: const Key('pipelineErrorRetryButton'),
                                    onPressed: () {
                                      state.submitResearchQuery(state.currentQuery);
                                    },
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: AppTheme.primary,
                                      foregroundColor: Colors.white,
                                      padding: const EdgeInsets.symmetric(vertical: 14),
                                      shape: RoundedRectangleBorder(
                                        borderRadius: BorderRadius.circular(12),
                                      ),
                                    ),
                                    child: Text('Retry Query', style: GoogleFonts.outfit(fontWeight: FontWeight.w600)),
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            );
          }

          return SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(32.0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: 16),
                  Text(
                    'Pharmalyx Pipeline Executing',
                    style: Theme.of(context).textTheme.displaySmall?.copyWith(
                      fontSize: 24,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    '6-agent intelligence pipeline is processing your query...',
                    style: GoogleFonts.outfit(fontSize: 14, color: AppTheme.textSecondary),
                  ),
                  const SizedBox(height: 36),

                  Expanded(
                    child: ListView(
                      children: [
                        _buildTimelineItem(context, '1. Query Understanding Agent (QUA)', 'Extracting Molecule Grounding & intent classification', true),
                        _buildTimelineItem(context, '2. Retrieval Agent (RA)', 'Fetching PubMed, ClinicalTrials.gov & DrugBank', true),
                        _buildTimelineItem(context, '3. Evidence Ranking Agent (ERA)', 'Calculating Evidence Quality Scores (EQS)', true),
                        _buildTimelineItem(context, '4. Contradiction Detection Agent (CDA)', 'Pairwise NLI inference & ContraScore computation', true),
                        _buildTimelineItem(context, '5. Summarisation Agent (SA)', 'Abstractive synthesis across 17 repurposing sections', true),
                        _buildTimelineItem(context, '6. Response Generation Agent (RGA)', 'Assembling validated report & export cards', true),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildTimelineItem(BuildContext context, String title, String subtitle, bool isRunning) {
    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Column(
            children: [
              Container(
                padding: const EdgeInsets.all(8),
                decoration: BoxDecoration(
                  color: AppTheme.primary.withValues(alpha: 0.1),
                  shape: BoxShape.circle,
                  border: Border.all(color: AppTheme.primary.withValues(alpha: 0.5), width: 2),
                ),
                child: const FaIcon(FontAwesomeIcons.spinner, size: 14, color: AppTheme.primary),
              ),
              Expanded(child: Container(width: 2, color: AppTheme.primary.withValues(alpha: 0.2))),
            ],
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(bottom: 32.0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 15, color: AppTheme.textPrimary)),
                  const SizedBox(height: 4),
                  Text(subtitle, style: GoogleFonts.outfit(color: AppTheme.textSecondary, fontSize: 13)),
                  Padding(
                    padding: const EdgeInsets.only(top: 8.0),
                    child: LinearProgressIndicator(backgroundColor: Colors.grey[200], color: AppTheme.primary, minHeight: 2),
                  )
                ],
              ),
            ),
          )
        ],
      ),
    );
  }
}
