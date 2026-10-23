import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../theme/app_theme.dart';
import '../models/research_models.dart';

class EvidenceResultsScreen extends StatefulWidget {
  final PharmalyxQueryResponse? response;

  const EvidenceResultsScreen({super.key, this.response});

  @override
  State<EvidenceResultsScreen> createState() => _EvidenceResultsScreenState();
}

class _EvidenceResultsScreenState extends State<EvidenceResultsScreen> {
  String _selectedSort = 'eqs'; // 'eqs' | 'recency' | 'source'
  String _filterSource = 'all'; // 'all' | 'pubmed' | 'clinicaltrials' | 'drugbank'

  @override
  Widget build(BuildContext context) {
    final resp = widget.response ??
        (ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?);

    if (resp == null || resp.evidenceCards.isEmpty) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Evidence Cards'),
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
        ),
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const FaIcon(FontAwesomeIcons.boxOpen, size: 48, color: Colors.grey),
              const SizedBox(height: 16),
              Text('No evidence cards available.', style: GoogleFonts.outfit(color: Colors.grey[400])),
            ],
          ),
        ),
      );
    }

    var cards = List<PharmalyxEvidenceCard>.from(resp.evidenceCards);

    // Apply source filter
    if (_filterSource != 'all') {
      cards = cards.where((c) => c.source == _filterSource).toList();
    }

    // Apply sort
    if (_selectedSort == 'eqs') {
      cards.sort((a, b) => b.eqsScore.compareTo(a.eqsScore));
    } else if (_selectedSort == 'recency') {
      cards.sort((a, b) => b.year.compareTo(a.year));
    }

    return Scaffold(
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
        title: Text(
          'Evidence Cards (${cards.length})',
          style: GoogleFonts.outfit(fontWeight: FontWeight.w700, fontSize: 18, color: AppTheme.textPrimary),
        ),
        backgroundColor: Colors.white,
        elevation: 1,
        iconTheme: const IconThemeData(color: AppTheme.textPrimary),
      ),
      body: Column(
        children: [
          // Filter & Sort Bar
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            color: Colors.white,
            child: Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 12,
              runSpacing: 8,
              children: [
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      'SORT BY:',
                      style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.textSecondary),
                    ),
                    const SizedBox(width: 8),
                    DropdownButton<String>(
                      value: _selectedSort,
                      underline: const SizedBox(),
                      style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600, color: AppTheme.primary),
                      onChanged: (val) {
                        if (val != null) setState(() => _selectedSort = val);
                      },
                      items: const [
                        DropdownMenuItem(value: 'eqs', child: Text('EQS Score (High to Low)')),
                        DropdownMenuItem(value: 'recency', child: Text('Publication Recency')),
                      ],
                    ),
                  ],
                ),
                // Filter dropdown
                DropdownButton<String>(
                  value: _filterSource,
                  underline: const SizedBox(),
                  style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600, color: AppTheme.secondary),
                  onChanged: (val) {
                    if (val != null) setState(() => _filterSource = val);
                  },
                  items: const [
                    DropdownMenuItem(value: 'all', child: Text('All Sources')),
                    DropdownMenuItem(value: 'pubmed', child: Text('PubMed 🔬')),
                    DropdownMenuItem(value: 'clinicaltrials', child: Text('ClinicalTrials 🏥')),
                    DropdownMenuItem(value: 'drugbank', child: Text('DrugBank 💊')),
                  ],
                ),
              ],
            ),
          ),

          // Cards List
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: cards.length,
              itemBuilder: (context, index) {
                final card = cards[index];
                return _buildEvidenceCard(card, index + 1);
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEvidenceCard(PharmalyxEvidenceCard card, int rank) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: card.hasContradiction
            ? Border.all(color: Colors.amber[700]!, width: 1.5)
            : Border.all(color: Colors.black.withValues(alpha: 0.05)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.03),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Top row: Source badge, Rank, EQS Score badge
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 6,
            children: [
              Wrap(
                spacing: 8,
                runSpacing: 4,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  _buildSourceBadge(card.source),
                  _buildStudyTypeBadge(card.studyType),
                ],
              ),
              _buildEQSBadge(card.eqsScore),
            ],
          ),

          if (card.hasContradiction && card.contradictionBadge != null) ...[
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: Colors.amber[50],
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.amber[300]!),
              ),
              child: Row(
                children: [
                  const FaIcon(FontAwesomeIcons.triangleExclamation, size: 12, color: Colors.amber),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      card.contradictionBadge!,
                      style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.amber[900]),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
            ),
          ],

          const SizedBox(height: 12),

          // Title
          Text(
            card.title,
            style: GoogleFonts.outfit(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: AppTheme.textPrimary,
              height: 1.3,
            ),
          ),

          const SizedBox(height: 8),

          // Citation line
          Text(
            '${card.authorsShort} (${card.year > 0 ? card.year : 'N/A'}) • ${card.journal}',
            style: GoogleFonts.outfit(
              fontSize: 13,
              fontWeight: FontWeight.w500,
              color: AppTheme.textSecondary,
            ),
          ),

          const SizedBox(height: 12),

          // Abstract excerpt
          Text(
            card.abstractExcerpt,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: GoogleFonts.outfit(
              fontSize: 13,
              height: 1.5,
              color: AppTheme.textPrimary.withValues(alpha: 0.8),
            ),
          ),

          const SizedBox(height: 16),

          // EQS breakdown & Action buttons
          Row(
            children: [
              if (card.pmid != null)
                Text(
                  'PMID: ${card.pmid}',
                  style: GoogleFonts.outfit(fontSize: 11, color: AppTheme.textSecondary, fontWeight: FontWeight.bold),
                ),
              const Spacer(),
              if (card.url.isNotEmpty)
                TextButton.icon(
                  onPressed: () async {
                    final uri = Uri.parse(card.url);
                    if (await canLaunchUrl(uri)) {
                      await launchUrl(uri, mode: LaunchMode.externalApplication);
                    }
                  },
                  icon: const FaIcon(FontAwesomeIcons.arrowUpRightFromSquare, size: 12),
                  label: Text('Open Source', style: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.bold)),
                ),
              IconButton(
                icon: const FaIcon(FontAwesomeIcons.circleInfo, size: 16, color: AppTheme.primary),
                tooltip: 'EQS Component Breakdown',
                onPressed: () => _showEQSBreakdownModal(context, card),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildSourceBadge(String source) {
    String label;
    FaIconData icon;
    Color color;

    switch (source.toLowerCase()) {
      case 'pubmed':
        label = 'PubMed';
        icon = FontAwesomeIcons.microscope;
        color = const Color(0xFF0056D2);
        break;
      case 'clinicaltrials':
        label = 'ClinicalTrials';
        icon = FontAwesomeIcons.hospital;
        color = const Color(0xFF00C4B4);
        break;
      case 'drugbank':
        label = 'DrugBank';
        icon = FontAwesomeIcons.pills;
        color = Colors.purple;
        break;
      default:
        label = source;
        icon = FontAwesomeIcons.bookMedical;
        color = AppTheme.secondary;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          FaIcon(icon, size: 12, color: color),
          const SizedBox(width: 4),
          Text(label, style: GoogleFonts.outfit(fontSize: 10, fontWeight: FontWeight.bold, color: color)),
        ],
      ),
    );
  }

  Widget _buildStudyTypeBadge(String studyType) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: Colors.grey[100],
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(
        studyType.replaceAll('_', ' ').toUpperCase(),
        style: GoogleFonts.outfit(fontSize: 10, fontWeight: FontWeight.w600, color: AppTheme.textSecondary),
      ),
    );
  }

  Widget _buildEQSBadge(double score) {
    Color color;
    if (score >= 0.75) {
      color = Colors.green[700]!;
    } else if (score >= 0.50) {
      color = Colors.blue[700]!;
    } else {
      color = Colors.amber[800]!;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.3)),
      ),
      child: Text(
        'EQS ${score.toStringAsFixed(3)}',
        style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.w800, color: color),
      ),
    );
  }

  void _showEQSBreakdownModal(BuildContext context, PharmalyxEvidenceCard card) {
    final comps = card.eqsComponents;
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
            Text('Evidence Quality Score (EQS)', style: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold)),
            const SizedBox(height: 4),
            Text('Composite formula weights: 35% Similarity, 20% Journal IF, 15% Recency, 15% Citations, 15% Study Quality', style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.textSecondary)),
            const SizedBox(height: 20),
            _buildComponentRow("Semantic Similarity (α=0.35)", comps.semanticSimilarity),
            _buildComponentRow("Journal Impact Factor (β=0.20)", comps.journalImpact),
            _buildComponentRow("Publication Recency (γ=0.15)", comps.recency),
            _buildComponentRow("Citation Count (δ=0.15)", comps.citationImpact),
            _buildComponentRow("Study Methodology (ε=0.15)", comps.studyQuality),
            const Divider(height: 24),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('TOTAL COMPOSITE EQS', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 14)),
                Text(card.eqsScore.toStringAsFixed(4), style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 16, color: AppTheme.primary)),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildComponentRow(String label, double val) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label, style: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.w500)),
              Text(val.toStringAsFixed(3), style: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.bold)),
            ],
          ),
          const SizedBox(height: 4),
          LinearProgressIndicator(
            value: val,
            backgroundColor: Colors.grey[200],
            color: AppTheme.primary,
            minHeight: 4,
            borderRadius: BorderRadius.circular(4),
          ),
        ],
      ),
    );
  }
}
