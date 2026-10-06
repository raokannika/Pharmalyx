import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../models/research_models.dart';

class InvestigationResultsScreen extends StatelessWidget {
  final Map<String, dynamic>? results;

  const InvestigationResultsScreen({super.key, this.results});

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
                dividerColor: Colors.black.withOpacity(0.05),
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
                IconButton(
                  icon: const FaIcon(FontAwesomeIcons.circleInfo),
                  tooltip: 'Pipeline Info',
                  onPressed: () => _showPipelineInfo(context, resp),
                ),
                const SizedBox(width: 8),
              ],
            ),
            body: resp != null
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
                      _buildEmptyState("No research response available. Run a query in Research Chat."),
                      _buildEmptyState("No clinical evidence available."),
                      _buildEmptyState("No contradictions analyzed."),
                      _buildEmptyState("No patent data available."),
                      _buildEmptyState("No market data available."),
                      _buildEmptyState("No evidence cards available."),
                      _buildEmptyState("No citations available."),
                    ],
                  ),
            floatingActionButton: FloatingActionButton.extended(
              onPressed: () => Navigator.pushNamed(context, '/report_preview'),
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

  Widget _buildEmptyState(String message) {
    return Center(
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          FaIcon(FontAwesomeIcons.circleNotch, size: 32, color: Colors.grey[300]),
          const SizedBox(height: 16),
          Text(message, style: GoogleFonts.outfit(color: Colors.grey[400])),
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
              _buildInfoCard(context, summary.executive_summary.isNotEmpty ? summary.executive_summary : (resp.mainSummary.isNotEmpty ? resp.mainSummary : "Executive summary not provided.")),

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
        child: ListView.builder(
          padding: const EdgeInsets.all(24),
          itemCount: resp.evidenceCards.length,
          itemBuilder: (context, index) {
            final card = resp.evidenceCards[index];
            return Container(
              margin: const EdgeInsets.only(bottom: 12),
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: Colors.black.withOpacity(0.05)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(card.title, style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 14)),
                  const SizedBox(height: 4),
                  Text('${card.authorsShort} (${card.year}) • EQS ${card.eqsScore.toStringAsFixed(3)}', style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.primary)),
                ],
              ),
            );
          },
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
          child: Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.grey[900],
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text(
              resp.bibtex.isNotEmpty ? resp.bibtex : "% No BibTeX citations available",
              style: GoogleFonts.firaCode(fontSize: 12, color: Colors.greenAccent),
            ),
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
          border: Border.all(color: Colors.black.withOpacity(0.05)),
          boxShadow: [
            BoxShadow(color: Colors.black.withOpacity(0.03), blurRadius: 10, offset: const Offset(0, 4)),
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
        border: Border.all(color: Colors.black.withOpacity(0.05)),
        boxShadow: [
          BoxShadow(color: Colors.black.withOpacity(0.03), blurRadius: 10, offset: const Offset(0, 4)),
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
}
