import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:provider/provider.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';

class ResearchGuidanceSheet extends StatefulWidget {
  final VoidCallback? onTryExampleQuery;

  const ResearchGuidanceSheet({
    super.key,
    this.onTryExampleQuery,
  });

  static Future<void> show(BuildContext context, {VoidCallback? onTryExampleQuery}) {
    return showDialog(
      context: context,
      barrierDismissible: true,
      builder: (ctx) => Dialog(
        backgroundColor: Colors.transparent,
        insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 720, maxHeight: 780),
          child: ResearchGuidanceSheet(onTryExampleQuery: onTryExampleQuery),
        ),
      ),
    );
  }

  @override
  State<ResearchGuidanceSheet> createState() => _ResearchGuidanceSheetState();
}

class _ResearchGuidanceSheetState extends State<ResearchGuidanceSheet> {
  int _selectedSection = 0;

  final List<Map<String, dynamic>> _sections = [
    {
      'title': 'Platform Overview',
      'icon': FontAwesomeIcons.dna,
      'heading': 'Autonomous Pharmaceutical Intelligence',
      'body':
          'Pharmalyx is an AI-powered pharmaceutical research platform designed to assist researchers, clinicians, and regulatory analysts. It automatically retrieves, validates, ranks, and synthesizes biomedical literature from PubMed, clinical registries from ClinicalTrials.gov, and pharmacology from DrugBank.',
      'tip': 'Every factual claim is directly grounded in retrieved biomedical records with verifiable PMID and NCT identifiers.',
    },
    {
      'title': 'Submitting Queries',
      'icon': FontAwesomeIcons.magnifyingGlass,
      'heading': 'Formulating Effective Clinical Questions',
      'body':
          'For best results, include:\n• Primary Molecule (e.g. Sotorasib, Montelukast)\n• Target Indication or Condition (e.g. KRAS G12C NSCLC, Pediatric Asthma)\n• Clinical Endpoint or Question (e.g. Efficacy and safety, Phase 3 comparator, Adverse events)',
      'tip': 'The Query Understanding Agent (QUA) automatically performs biomedical Named Entity Recognition (NER) to detect drug molecules and indications.',
    },
    {
      'title': 'Evidence Strength (EQS)',
      'icon': FontAwesomeIcons.shield,
      'heading': 'Understanding Evidence Quality Scoring',
      'body':
          'Pharmalyx scores every study using a normalized Evidence Quality Score (EQS):\n• Phase 3/4 RCTs and Systematic Reviews receive highest weight.\n• Observational and retrospective cohorts receive moderate weight.\n• In vitro and preclinical records receive lower weighting for clinical claims.',
      'tip': 'Overall synthesis is labeled High, Moderate, or Emerging based on trial phase consensus and sample sizes.',
    },
    {
      'title': 'Contradiction Detection',
      'icon': FontAwesomeIcons.scaleBalanced,
      'heading': 'Evaluating Conflicting Clinical Findings',
      'body':
          'The Contradiction Detection Agent (CDA) uses Pairwise Natural Language Inference (NLI) to flag opposing outcome claims across published literature and trial registries.\nWhen flagged, Pharmalyx distinguishes between:\n1. Genuine outcome disagreement\n2. Population, dosage, or follow-up duration differences.',
      'tip': 'Check the Contradiction alerts tab on any investigation to inspect opposing quotes and source PMIDs side-by-side.',
    },
    {
      'title': 'Citations & Reports',
      'icon': FontAwesomeIcons.filePdf,
      'heading': 'Traceable Citations & Dossier Export',
      'body':
          'Every synthesized summary links to active PubMed and ClinicalTrials.gov records. From the Investigation Results or Reports tab, you can export:\n• Validated Markdown reports with formatted tables and citation appendices.\n• Formal PDF executive briefings for clinical committees.',
      'tip': 'Reports can be re-opened and exported anytime from your Insights Library.',
    },
  ];

  static const String exampleQueryText =
      'Sotorasib in KRAS G12C-mutated non-small cell lung cancer: efficacy and safety';

  @override
  Widget build(BuildContext context) {
    final current = _sections[_selectedSection];

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppRadius.xl),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.15),
            blurRadius: 30,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Header
          Container(
            padding: const EdgeInsets.fromLTRB(24, 20, 20, 16),
            decoration: const BoxDecoration(
              border: Border(bottom: BorderSide(color: AppTheme.cardBorder, width: 1)),
            ),
            child: Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: AppTheme.primaryLight,
                    borderRadius: BorderRadius.circular(AppRadius.md),
                  ),
                  child: const FaIcon(FontAwesomeIcons.circleQuestion, size: 20, color: AppTheme.primary),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Pharmalyx Research Guidance',
                        style: GoogleFonts.outfit(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.textPrimary,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        'Methodology, evidence interpretation, and investigation best practices',
                        style: GoogleFonts.outfit(
                          fontSize: 12,
                          color: AppTheme.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.close, color: AppTheme.textSecondary),
                  tooltip: 'Close Guide',
                  onPressed: () {
                    Provider.of<AppState>(context, listen: false).setOnboardingCompleted(true);
                    Navigator.of(context).pop();
                  },
                ),
              ],
            ),
          ),

          // Horizontal section tabs
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            child: Row(
              children: List.generate(_sections.length, (index) {
                final sec = _sections[index];
                final isSelected = index == _selectedSection;
                return Padding(
                  padding: const EdgeInsets.only(right: 8),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(AppRadius.full),
                    onTap: () => setState(() => _selectedSection = index),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                      decoration: BoxDecoration(
                        color: isSelected ? AppTheme.primary : AppTheme.background,
                        borderRadius: BorderRadius.circular(AppRadius.full),
                        border: Border.all(
                          color: isSelected ? AppTheme.primary : AppTheme.cardBorder,
                          width: 1,
                        ),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          FaIcon(
                            sec['icon'] as FaIconData,
                            size: 13,
                            color: isSelected ? Colors.white : AppTheme.textSecondary,
                          ),
                          const SizedBox(width: 8),
                          Text(
                            sec['title'] as String,
                            style: GoogleFonts.outfit(
                              fontSize: 12,
                              fontWeight: isSelected ? FontWeight.w600 : FontWeight.w500,
                              color: isSelected ? Colors.white : AppTheme.textPrimary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              }),
            ),
          ),

          const Divider(height: 1, color: AppTheme.cardBorder),

          // Main body content
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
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
                        child: FaIcon(
                          current['icon'] as FaIconData,
                          size: 16,
                          color: AppTheme.primary,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          current['heading'] as String,
                          style: GoogleFonts.outfit(
                            fontSize: 17,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Text(
                    current['body'] as String,
                    style: GoogleFonts.outfit(
                      fontSize: 14,
                      height: 1.6,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 20),

                  // Pro Tip Box
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: AppTheme.secondaryLight,
                      borderRadius: BorderRadius.circular(AppRadius.md),
                      border: Border.all(color: AppTheme.secondary.withValues(alpha: 0.2)),
                    ),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const FaIcon(FontAwesomeIcons.lightbulb, size: 16, color: AppTheme.secondary),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'RESEARCH TIP',
                                style: GoogleFonts.outfit(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 1.0,
                                  color: AppTheme.secondary,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                current['tip'] as String,
                                style: GoogleFonts.outfit(
                                  fontSize: 13,
                                  color: AppTheme.textPrimary,
                                  height: 1.4,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 24),

                  // Interactive Example Query Box
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: AppTheme.background,
                      borderRadius: BorderRadius.circular(AppRadius.md),
                      border: Border.all(color: AppTheme.cardBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.flask, size: 14, color: AppTheme.primary),
                            const SizedBox(width: 8),
                            Text(
                              'VERIFIED EXAMPLE QUERY',
                              style: GoogleFonts.outfit(
                                fontSize: 11,
                                fontWeight: FontWeight.w700,
                                letterSpacing: 1.0,
                                color: AppTheme.primary,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          '“$exampleQueryText”',
                          style: GoogleFonts.outfit(
                            fontSize: 13,
                            fontStyle: FontStyle.italic,
                            fontWeight: FontWeight.w500,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 12),
                        ElevatedButton.icon(
                          onPressed: () {
                            Provider.of<AppState>(context, listen: false).setOnboardingCompleted(true);
                            Navigator.of(context).pop();
                            if (widget.onTryExampleQuery != null) {
                              widget.onTryExampleQuery!();
                            } else {
                              final appState = Provider.of<AppState>(context, listen: false);
                              appState.setTabIndex(1);
                              appState.submitResearchQuery(exampleQueryText);
                            }
                          },
                          icon: const FaIcon(FontAwesomeIcons.play, size: 12),
                          label: const Text('Try This Example Investigation'),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: AppTheme.primary,
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                            textStyle: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),

          // Footer
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
            decoration: const BoxDecoration(
              border: Border(top: BorderSide(color: AppTheme.cardBorder, width: 1)),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                if (_selectedSection > 0)
                  TextButton.icon(
                    onPressed: () => setState(() => _selectedSection--),
                    icon: const Icon(Icons.arrow_back, size: 16),
                    label: const Text('Previous'),
                  )
                else
                  const SizedBox.shrink(),
                Row(
                  children: [
                    if (_selectedSection < _sections.length - 1)
                      ElevatedButton.icon(
                        onPressed: () => setState(() => _selectedSection++),
                        icon: const Icon(Icons.arrow_forward, size: 16),
                        label: const Text('Next Step'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.secondary,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                        ),
                      )
                    else
                      ElevatedButton(
                        onPressed: () {
                          Provider.of<AppState>(context, listen: false).setOnboardingCompleted(true);
                          Navigator.of(context).pop();
                        },
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.primary,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                        ),
                        child: const Text('Got It, Return to Dashboard'),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
