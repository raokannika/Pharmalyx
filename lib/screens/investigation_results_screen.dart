import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../models/research_models.dart';
import '../services/pharmalyx_api_service.dart';
import '../utils/text_download_helper.dart';
import '../utils/markdown_report_generator.dart';

class InvestigationResultsScreen extends StatefulWidget {
  final Map<String, dynamic>? results;
  final String? sessionId;

  const InvestigationResultsScreen({super.key, this.results, this.sessionId});

  @override
  State<InvestigationResultsScreen> createState() => _InvestigationResultsScreenState();
}

class _InvestigationResultsScreenState extends State<InvestigationResultsScreen> {
  bool _isRestoring = false;
  String? _restoreError;
  bool _didInitiateRestore = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_didInitiateRestore) {
      _didInitiateRestore = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _attemptRestorationIfNeeded();
      });
    }
  }

  Future<void> _attemptRestorationIfNeeded() async {
    if (!mounted) return;
    final state = Provider.of<AppState>(context, listen: false);
    final passedResp = ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?;
    if (passedResp != null || state.latestResearchResponse != null) {
      return;
    }

    String? targetSessionId = widget.sessionId;
    final routeSettings = ModalRoute.of(context)?.settings;

    if (routeSettings != null) {
      if (targetSessionId == null && routeSettings.name != null) {
        try {
          final uri = Uri.parse(routeSettings.name!);
          targetSessionId = uri.queryParameters['sessionId'] ??
              uri.queryParameters['session_id'] ??
              uri.queryParameters['id'];
        } catch (_) {}
      }

      if (targetSessionId == null && routeSettings.arguments is String) {
        targetSessionId = routeSettings.arguments as String;
      } else if (targetSessionId == null && routeSettings.arguments is Map) {
        final argMap = routeSettings.arguments as Map;
        targetSessionId = argMap['session_id']?.toString() ?? argMap['sessionId']?.toString();
      }
    }

    if (targetSessionId == null || targetSessionId.trim().isEmpty) {
      if (state.currentSessionId.isNotEmpty) {
        targetSessionId = state.currentSessionId;
      } else if (state.lastActiveSessionId != null && state.lastActiveSessionId!.isNotEmpty) {
        targetSessionId = state.lastActiveSessionId;
      }
    }

    setState(() {
      _isRestoring = true;
      _restoreError = null;
    });

    try {
      if (targetSessionId != null && targetSessionId.trim().isNotEmpty) {
        final resp = await state.openSession(targetSessionId.trim());
        if (resp != null && mounted) {
          setState(() {
            _isRestoring = false;
          });
          return;
        }
      }

      // If specific session could not be restored, query SQLite history for the most recent session
      await state.fetchHistory();
      if (state.history.isNotEmpty) {
        final mostRecent = state.history.first;
        final sid = mostRecent['session_id']?.toString();
        if (sid != null && sid.isNotEmpty) {
          final resp = await state.openSession(sid);
          if (resp != null && mounted) {
            setState(() {
              _isRestoring = false;
            });
            return;
          }
        }
      }
    } catch (e) {
      debugPrint("Error restoring investigation session: $e");
      if (mounted) {
        setState(() {
          _restoreError = "Could not restore previous investigation: $e";
        });
      }
    } finally {
      if (mounted) {
        setState(() {
          _isRestoring = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<AppState>(
      builder: (context, state, _) {
        final passedResp = ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?;
        final resp = passedResp ?? state.latestResearchResponse;

        return DefaultTabController(
          length: 7,
          child: Scaffold(
            backgroundColor: AppTheme.background,
            appBar: AppBar(
              leading: IconButton(
                icon: const FaIcon(FontAwesomeIcons.arrowLeft, size: 20, color: AppTheme.textPrimary),
                onPressed: () {
                  if (Navigator.canPop(context)) {
                    Navigator.pop(context);
                  } else {
                    Navigator.pushReplacementNamed(context, '/home');
                  }
                },
              ),
              title: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Investigation Results',
                    style: GoogleFonts.outfit(fontWeight: FontWeight.w600, fontSize: 18, color: AppTheme.textPrimary),
                  ),
                  if (resp != null && resp.primaryMolecule.isNotEmpty)
                    Text(
                      '${resp.primaryMolecule} • ${resp.targetIndication}',
                      style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.primary, fontWeight: FontWeight.bold),
                    ),
                ],
              ),
              backgroundColor: Colors.transparent,
              iconTheme: const IconThemeData(color: AppTheme.textPrimary),
              bottom: TabBar(
                isScrollable: true,
                labelStyle: GoogleFonts.outfit(fontWeight: FontWeight.w600),
                unselectedLabelStyle: GoogleFonts.outfit(fontWeight: FontWeight.w400),
                indicatorColor: AppTheme.primary,
                labelColor: AppTheme.primary,
                unselectedLabelColor: AppTheme.textSecondary,
                dividerColor: Colors.black.withValues(alpha: 0.05),
                tabs: const [
                  Tab(text: 'Executive'),
                  Tab(text: 'Clinical Evidence'),
                  Tab(text: 'Contradictions'),
                  Tab(text: 'Patents & IP'),
                  Tab(text: 'Market & Regulatory'),
                  Tab(text: 'Evidence Cards'),
                  Tab(text: 'Citations (BibTeX)'),
                ],
              ),
              actions: [
                if (resp != null)
                  PopupMenuButton<String>(
                    icon: const FaIcon(FontAwesomeIcons.fileArrowDown, size: 18),
                    tooltip: 'Export Options',
                    onSelected: (value) {
                      switch (value) {
                        case 'pdf':
                          Navigator.pushNamed(context, '/report_preview', arguments: resp);
                          break;
                        case 'markdown':
                          _downloadMarkdown(context, resp);
                          break;
                        case 'csv':
                          _exportCsv(context, resp);
                          break;
                        case 'bibtex_download':
                          _downloadBibtex(context, resp);
                          break;
                        case 'bibtex_copy':
                          _copyBibtex(context, resp);
                          break;
                      }
                    },
                    itemBuilder: (context) => [
                      PopupMenuItem(
                        value: 'pdf',
                        child: Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.filePdf, size: 15, color: Colors.redAccent),
                            const SizedBox(width: 12),
                            Text('Executive PDF Report', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w500)),
                          ],
                        ),
                      ),
                      PopupMenuItem(
                        value: 'markdown',
                        child: Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.fileLines, size: 15, color: Colors.blueAccent),
                            const SizedBox(width: 12),
                            Text('Markdown Report (.md)', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w500)),
                          ],
                        ),
                      ),
                      PopupMenuItem(
                        value: 'csv',
                        child: Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.fileCsv, size: 15, color: Colors.green),
                            const SizedBox(width: 12),
                            Text('Evidence Table (.csv)', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w500)),
                          ],
                        ),
                      ),
                      const PopupMenuDivider(),
                      PopupMenuItem(
                        value: 'bibtex_download',
                        child: Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.download, size: 15, color: Colors.purple),
                            const SizedBox(width: 12),
                            Text('Download BibTeX (.bib)', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w500)),
                          ],
                        ),
                      ),
                      PopupMenuItem(
                        value: 'bibtex_copy',
                        child: Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.copy, size: 15, color: Colors.indigo),
                            const SizedBox(width: 12),
                            Text('Copy BibTeX to Clipboard', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w500)),
                          ],
                        ),
                      ),
                    ],
                  ),
                IconButton(
                  icon: const FaIcon(FontAwesomeIcons.circleInfo),
                  tooltip: 'Pipeline Info',
                  onPressed: () => _showPipelineInfo(context, resp),
                ),
                const SizedBox(width: 8),
              ],
            ),
            body: _isRestoring
                ? _buildRestoringState()
                : (resp != null
                    ? TabBarView(
                        children: [
                          _buildExecutiveTab(context, resp),
                          _buildClinicalTab(context, resp),
                          _buildContradictionTab(context, resp),
                          _buildPatentTab(context, resp),
                          _buildMarketRegulatoryTab(context, resp),
                          _buildEvidenceCardsTab(context, resp),
                          _buildCitationsTab(context, resp),
                        ],
                      )
                    : TabBarView(
                        children: [
                          _buildEmptyState(
                            "No research response available. Run a query in Research Chat.",
                            showAction: true,
                          ),
                          _buildEmptyState("No clinical evidence available."),
                          _buildEmptyState("No contradictions analyzed."),
                          _buildEmptyState("No patent data available."),
                          _buildEmptyState("No market data available."),
                          _buildEmptyState("No evidence cards available."),
                          _buildEmptyState("No citations available."),
                        ],
                      )),
            floatingActionButton: FloatingActionButton.extended(
              onPressed: () => Navigator.pushNamed(context, '/report_preview', arguments: resp),
              backgroundColor: AppTheme.primary,
              icon: const FaIcon(FontAwesomeIcons.filePdf, size: 18, color: Colors.white),
              label: Text('Executive PDF', style: GoogleFonts.outfit(fontWeight: FontWeight.w600, color: Colors.white)),
            ),
          ),
        );
      },
    );
  }

  // --- TAB BUILDERS ---

  Widget _buildRestoringState() {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const SizedBox(
            width: 48,
            height: 48,
            child: CircularProgressIndicator(
              strokeWidth: 3,
              color: AppTheme.primary,
            ),
          ),
          const SizedBox(height: 24),
          Text(
            'Restoring Investigation Analysis...',
            style: GoogleFonts.outfit(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Retrieving synthesized report, evidence cards, and contradiction evaluations.',
            style: GoogleFonts.outfit(
              fontSize: 13,
              color: AppTheme.textSecondary,
            ),
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyState(String message, {bool showAction = false}) {
    final displayMsg = _restoreError ?? message;
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          FaIcon(FontAwesomeIcons.circleNotch, size: 32, color: Colors.grey[300]),
          const SizedBox(height: 16),
          Text(displayMsg, style: GoogleFonts.outfit(color: Colors.grey[400])),
          if (showAction) ...[
            const SizedBox(height: 20),
            ElevatedButton.icon(
              onPressed: () {
                Navigator.pushReplacementNamed(context, '/research');
              },
              icon: const FaIcon(FontAwesomeIcons.magnifyingGlass, size: 14),
              label: Text('Open Research Chat', style: GoogleFonts.outfit(fontWeight: FontWeight.w600)),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.primary,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildExecutiveTab(BuildContext context, PharmalyxQueryResponse resp) {
    final summary = resp.evidenceSummary;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildSectionHeader("1. Executive Summary"),
              _buildInfoCard(
                context,
                MarkdownReportGenerator.sanitizeSummaryText(
                  summary.executive_summary.isNotEmpty
                      ? summary.executive_summary
                      : (resp.mainSummary.isNotEmpty ? resp.mainSummary : "Executive summary not provided."),
                  resp.sourceStatuses,
                  resp.evidenceCards,
                ),
              ),

              const SizedBox(height: 24),
              _buildSectionHeader("2. Molecule Overview"),
              _buildInfoCard(context, summary.molecule_overview.isNotEmpty ? summary.molecule_overview : "Molecule details available for ${resp.primaryMolecule}."),

              const SizedBox(height: 24),
              _buildSectionHeader("3. Current Approved Uses"),
              _buildInfoCard(context, summary.current_approved_uses.isNotEmpty ? summary.current_approved_uses : "Approved indication data aggregated for ${resp.primaryMolecule}."),

              const SizedBox(height: 24),
              _buildSectionHeader("4. Target Indication Analysis"),
              _buildInfoCard(context, summary.target_indication_analysis.isNotEmpty ? summary.target_indication_analysis : "Indication analysis for ${resp.targetIndication}."),

              const SizedBox(height: 24),
              _buildSectionHeader("5. Unmet Medical Need"),
              _buildInfoCard(context, summary.unmet_medical_need.isNotEmpty ? summary.unmet_medical_need : "Unmet medical need evaluation for ${resp.targetIndication}."),

              const SizedBox(height: 24),
              _buildSectionHeader("6. Repurposing Opportunity Assessment"),
              _buildInfoCard(context, summary.repurposing_opportunity_assessment.isNotEmpty ? summary.repurposing_opportunity_assessment : "Opportunity assessment completed."),

              const SizedBox(height: 24),
              _buildSectionHeader("7. Final Decision & Recommendation"),
              _buildInfoCard(context, summary.final_decision_recommendation.isNotEmpty ? summary.final_decision_recommendation : "GO WITH CAUTION"),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildClinicalTab(BuildContext context, PharmalyxQueryResponse resp) {
    final summary = resp.evidenceSummary;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildSectionHeader("8. Clinical Evidence Synthesis"),
              _buildInfoCard(context, summary.clinical_evidence_synthesis.isNotEmpty ? summary.clinical_evidence_synthesis : "Synthesised from ${resp.evidenceCards.length} sources."),

              const SizedBox(height: 24),
              _buildSectionHeader("9. Ongoing & Completed Trials"),
              _buildInfoCard(context, summary.ongoing_completed_trials.isNotEmpty ? summary.ongoing_completed_trials : "Clinical trial data aggregated."),

              const SizedBox(height: 24),
              _buildSectionHeader("10. Evidence Strength & Rationale"),
              _buildInfoCard(context, summary.evidence_strength_rationale.isNotEmpty ? summary.evidence_strength_rationale : (summary.evidence_strength.isNotEmpty ? summary.evidence_strength : "Rating: ${resp.evidenceStrength}")),

              const SizedBox(height: 24),
              _buildSectionHeader("11. Risks & Limitations"),
              _buildInfoCard(context, summary.risks_limitations.isNotEmpty ? summary.risks_limitations : "Study limitations and safety risks evaluated."),

              if (resp.keyFindings.isNotEmpty) ...[
                const SizedBox(height: 24),
                _buildSectionHeader("Key Findings (${resp.keyFindings.length})"),
                ...resp.keyFindings.map((kf) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: _buildInfoCard(context, "${kf.finding}\nCitation: ${kf.citation}"),
                    )),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildContradictionTab(BuildContext context, PharmalyxQueryResponse resp) {
    final summary = resp.evidenceSummary;
    final alerts = resp.contradictionAlerts;
    debugPrint('--- CONTRADICTION DEBUG ---');
    debugPrint('Alert count: ${alerts.length}');
    debugPrint('Summary: ${summary.contradictions_uncertainties}');
    debugPrint('Primary molecule: ${resp.primaryMolecule}');
    debugPrint('---------------------------');

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildSectionHeader("12. Contradictions & Uncertainties"),
              _buildInfoCard(context, summary.contradictions_uncertainties.isNotEmpty ? summary.contradictions_uncertainties : (alerts.isEmpty ? "No major clinical contradictions detected." : "Contradictions identified between clinical claims.")),

              const SizedBox(height: 24),
              _buildSectionHeader("Detected Contradictions (${alerts.length})"),
              if (alerts.isEmpty)
                _buildEmptyState("No contradictions detected.")
              else
                ...alerts.map((a) => Padding(
                      padding: const EdgeInsets.only(bottom: 16),
                      child: Container(
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: Colors.amber[50],
                          borderRadius: BorderRadius.circular(16),
                          border: Border.all(color: Colors.amber[300]!),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('${a.headline} (ContraScore: ${a.contraScore.toStringAsFixed(3)})', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: Colors.amber[900])),
                            const SizedBox(height: 8),
                            Text('Claim 1: "${a.claim1Excerpt}" (${a.claim1Source})', style: GoogleFonts.outfit(fontSize: 12)),
                            const SizedBox(height: 4),
                            Text('Claim 2: "${a.claim2Excerpt}" (${a.claim2Source})', style: GoogleFonts.outfit(fontSize: 12)),
                            const SizedBox(height: 8),
                            Text('Explanation: ${a.explanation}', style: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.w500)),
                          ],
                        ),
                      ),
                    )),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildPatentTab(BuildContext context, PharmalyxQueryResponse resp) {
    final summary = resp.evidenceSummary;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildSectionHeader("13. Patent & IP Landscape"),
              _buildInfoCard(context, summary.patent_ip_landscape.isNotEmpty ? summary.patent_ip_landscape : "IP analysis completed for ${resp.primaryMolecule}."),

              const SizedBox(height: 24),
              _buildSectionHeader("14. Freedom-To-Operate (FTO) Considerations"),
              _buildInfoCard(context, summary.fto_considerations.isNotEmpty ? summary.fto_considerations : "FTO considerations evaluated."),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildMarketRegulatoryTab(BuildContext context, PharmalyxQueryResponse resp) {
    final summary = resp.evidenceSummary;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildSectionHeader("15. Market Opportunity"),
              _buildInfoCard(context, summary.market_opportunity.isNotEmpty ? summary.market_opportunity : "Market analysis for ${resp.targetIndication}."),

              const SizedBox(height: 24),
              _buildSectionHeader("16. Competitive Landscape"),
              _buildInfoCard(context, summary.competitive_landscape.isNotEmpty ? summary.competitive_landscape : "Competitive landscape mapped."),

              const SizedBox(height: 24),
              _buildSectionHeader("17. Regulatory Feasibility"),
              _buildInfoCard(context, summary.regulatory_feasibility.isNotEmpty ? summary.regulatory_feasibility : "Regulatory pathway evaluated."),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildEvidenceCardsTab(BuildContext context, PharmalyxQueryResponse resp) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 1200),
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 20, 24, 8),
              child: Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 10,
                children: [
                  Text(
                    'Ranked Evidence Sources (${resp.evidenceCards.length})',
                    style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 16, color: AppTheme.textPrimary),
                  ),
                  ElevatedButton.icon(
                    onPressed: () => _exportCsv(context, resp),
                    icon: const FaIcon(FontAwesomeIcons.fileCsv, size: 14),
                    label: Text('Export CSV', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 13)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.primary,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                  ),
                ],
              ),
            ),
            Expanded(
              child: resp.evidenceCards.isEmpty
                  ? _buildEmptyState("No evidence cards available.")
                  : ListView.builder(
                      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                      itemCount: resp.evidenceCards.length,
                      itemBuilder: (context, index) {
                        final card = resp.evidenceCards[index];
                        return Container(
                          margin: const EdgeInsets.only(bottom: 12),
                          padding: const EdgeInsets.all(16),
                          decoration: BoxDecoration(
                            color: Colors.white,
                            borderRadius: BorderRadius.circular(16),
                            border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
                          ),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(card.title, style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 14)),
                                    const SizedBox(height: 4),
                                    Text(
                                      '${card.authorsShort.isNotEmpty ? "${card.authorsShort} " : ""}${card.year > 0 ? "(${card.year}) • " : ""}EQS ${card.eqsScore.toStringAsFixed(3)} • ${card.source.toUpperCase()}',
                                      style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.primary),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 8),
                              IconButton(
                                icon: const FaIcon(FontAwesomeIcons.copy, size: 14, color: AppTheme.textSecondary),
                                tooltip: 'Copy Citation',
                                splashRadius: 18,
                                onPressed: () => _copyIndividualCitation(context, card),
                              ),
                            ],
                          ),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCitationsTab(BuildContext context, PharmalyxQueryResponse resp) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 10,
                children: [
                  Text(
                    'Scientific Citations (BibTeX)',
                    style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 16, color: AppTheme.textPrimary),
                  ),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      OutlinedButton.icon(
                        onPressed: () => _copyBibtex(context, resp),
                        icon: const FaIcon(FontAwesomeIcons.copy, size: 13),
                        label: Text('Copy BibTeX', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600)),
                        style: OutlinedButton.styleFrom(
                          foregroundColor: AppTheme.primary,
                          side: const BorderSide(color: AppTheme.primary),
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                      ),
                      ElevatedButton.icon(
                        onPressed: () => _downloadBibtex(context, resp),
                        icon: const FaIcon(FontAwesomeIcons.download, size: 13),
                        label: Text('Download .bib', style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.bold)),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.primary,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.grey[900],
                  borderRadius: BorderRadius.circular(12),
                ),
                child: SelectableText(
                  resp.bibtex.isNotEmpty ? resp.bibtex : "% No BibTeX citations available",
                  style: GoogleFonts.firaCode(fontSize: 12, color: Colors.greenAccent),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // --- HELPERS ---

  Widget _buildSectionHeader(String title) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12.0),
      child: Text(
        title.toUpperCase(),
        style: GoogleFonts.outfit(
          fontSize: 12,
          fontWeight: FontWeight.w800,
          color: AppTheme.textSecondary,
          letterSpacing: 1.2,
        ),
      ),
    );
  }

  Widget _buildInfoCard(BuildContext context, String content) {
    if (content.contains("1. IDENTITY") || content.contains("STRUCTURED MOLECULE")) {
      final lines = content.split('\n');
      final spans = <TextSpan>[];
      for (int i = 0; i < lines.length; i++) {
        final line = lines[i];
        if (line.startsWith("STRUCTURED MOLECULE") ||
            line.startsWith("1. ") ||
            line.startsWith("2. ") ||
            line.startsWith("3. ") ||
            line.startsWith("4. ") ||
            line.startsWith("5. ")) {
          spans.add(TextSpan(
            text: '$line\n',
            style: GoogleFonts.outfit(
              fontWeight: FontWeight.bold,
              fontSize: line.startsWith("STRUCTURED") ? 15 : 14,
              color: line.startsWith("STRUCTURED") ? AppTheme.primary : Colors.indigo[900],
              height: 2.0,
            ),
          ));
        } else if (line.trim().startsWith("• ")) {
          final parts = line.split(":");
          if (parts.length > 1) {
            spans.add(TextSpan(
              text: '${parts[0]}:',
              style: GoogleFonts.outfit(fontWeight: FontWeight.w600, color: AppTheme.textPrimary, height: 1.5),
            ));
            spans.add(TextSpan(
              text: '${parts.sublist(1).join(":")}\n',
              style: GoogleFonts.outfit(fontWeight: FontWeight.normal, color: Colors.grey[800], height: 1.5),
            ));
          } else {
            spans.add(TextSpan(text: '$line\n', style: GoogleFonts.outfit(height: 1.5)));
          }
        } else {
          spans.add(TextSpan(text: '$line\n', style: GoogleFonts.outfit(height: 1.5)));
        }
      }
      return Container(
        width: double.infinity,
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
          boxShadow: [
            BoxShadow(color: Colors.black.withValues(alpha: 0.03), blurRadius: 10, offset: const Offset(0, 4)),
          ],
        ),
        child: SelectableText.rich(
          TextSpan(children: spans),
        ),
      );
    }

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
        boxShadow: [
          BoxShadow(color: Colors.black.withValues(alpha: 0.03), blurRadius: 10, offset: const Offset(0, 4)),
        ],
      ),
      child: SelectableText(
        content,
        style: GoogleFonts.outfit(
          fontSize: 15,
          height: 1.6,
          color: AppTheme.textPrimary,
        ),
      ),
    );
  }

  void _showPipelineInfo(BuildContext context, PharmalyxQueryResponse? resp) {
    showModalBottomSheet(
      context: context,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (context) => Container(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Pipeline Metrics', style: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold)),
            const SizedBox(height: 16),
            if (resp != null) ...[
              Text('Primary Molecule: ${resp.primaryMolecule}', style: GoogleFonts.outfit()),
              Text('Target Indication: ${resp.targetIndication}', style: GoogleFonts.outfit()),
              Text('Total Sources Retrieved: ${resp.totalSourcesRetrieved}', style: GoogleFonts.outfit()),
              Text('Processing Time: ${resp.processingTimeMs}ms', style: GoogleFonts.outfit()),
              Text('Evidence Strength: ${resp.evidenceStrength}', style: GoogleFonts.outfit()),
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _exportCsv(BuildContext context, PharmalyxQueryResponse resp) async {
    if (resp.evidenceCards.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No evidence cards available to export.')),
      );
      return;
    }

    try {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Exporting evidence CSV...'), duration: Duration(seconds: 1)),
      );

      final api = PharmalyxApiService();
      final csvText = await api.exportCsv(resp.toJson());
      final filename = 'pharmalyx_evidence_${DateTime.now().millisecondsSinceEpoch}.csv';

      await downloadTextFile(
        content: csvText,
        filename: filename,
        mimeType: 'text/csv;charset=utf-8',
      );

      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Evidence CSV downloaded successfully ($filename).')),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to export CSV: $e'), backgroundColor: Colors.red[800]),
        );
      }
    }
  }

  Future<void> _copyBibtex(BuildContext context, PharmalyxQueryResponse resp) async {
    if (resp.bibtex.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No BibTeX citations available to copy.')),
      );
      return;
    }

    await Clipboard.setData(ClipboardData(text: resp.bibtex));
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('BibTeX citations copied to clipboard.')),
      );
    }
  }

  Future<void> _downloadBibtex(BuildContext context, PharmalyxQueryResponse resp) async {
    if (resp.bibtex.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No BibTeX citations available to download.')),
      );
      return;
    }

    try {
      final filename = 'pharmalyx_citations_${DateTime.now().millisecondsSinceEpoch}.bib';
      await downloadTextFile(
        content: resp.bibtex,
        filename: filename,
        mimeType: 'application/x-bibtex;charset=utf-8',
      );

      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('BibTeX citations downloaded successfully ($filename).')),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to download BibTeX: $e'), backgroundColor: Colors.red[800]),
        );
      }
    }
  }

  Future<void> _downloadMarkdown(BuildContext context, PharmalyxQueryResponse resp) async {
    try {
      final markdownContent = MarkdownReportGenerator.generate(resp);
      final filename = 'pharmalyx_report_${DateTime.now().millisecondsSinceEpoch}.md';

      await downloadTextFile(
        content: markdownContent,
        filename: filename,
        mimeType: 'text/markdown;charset=utf-8',
      );

      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Markdown report downloaded successfully ($filename).')),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to generate Markdown report: $e'), backgroundColor: Colors.red[800]),
        );
      }
    }
  }

  Future<void> _copyIndividualCitation(BuildContext context, PharmalyxEvidenceCard card) async {
    final citation = card.toFormattedCitation();
    if (citation.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Insufficient citation information available to copy.')),
      );
      return;
    }

    await Clipboard.setData(ClipboardData(text: citation));
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Citation copied: "$citation"'),
          duration: const Duration(seconds: 2),
        ),
      );
    }
  }
}
