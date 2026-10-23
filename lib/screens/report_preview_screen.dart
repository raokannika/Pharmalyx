import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'dart:io';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:path_provider/path_provider.dart';
import 'package:open_filex/open_filex.dart';

import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../models/research_models.dart';
import '../utils/pdf_download_helper.dart';
import '../utils/text_download_helper.dart';
import '../utils/markdown_report_generator.dart';

class ReportPreviewScreen extends StatelessWidget {
  const ReportPreviewScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF0F4F8),
      appBar: AppBar(
        leading: IconButton(
          icon: const FaIcon(FontAwesomeIcons.arrowLeft, size: 18),
          onPressed: () {
            if (Navigator.canPop(context)) {
              Navigator.pop(context);
            } else {
              Navigator.pushReplacementNamed(context, '/home');
            }
          },
        ),
        title: Text('Executive Research Report', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 18)),
        actions: [
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.fileLines, size: 18),
            tooltip: 'Download Markdown Report',
            onPressed: () => _downloadMarkdown(context),
          ),
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.filePdf, size: 18),
            tooltip: 'Export Validated PDF',
            onPressed: () => _generatePdf(context),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: Consumer<AppState>(
        builder: (context, state, _) {
          final passedResp = ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?;
          final resp = passedResp ?? state.latestResearchResponse;

          if (resp == null) {
            // Check legacy report_generator
            final legacyData = state.agentResults['report_generator'];
            if (legacyData == null) {
              return Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const FaIcon(FontAwesomeIcons.folderOpen, size: 48, color: Colors.grey),
                    const SizedBox(height: 16),
                    Text("No research report available.", style: GoogleFonts.outfit(color: Colors.grey[400])),
                  ],
                ),
              );
            }
            return _buildLegacyReportView(context, legacyData);
          }

          return _buildPharmalyxReportView(context, resp);
        },
      ),
    );
  }

  String _getReportTitle(PharmalyxQueryResponse resp) {
    final intent = resp.intentLabel.toLowerCase();
    if (intent.contains('comparison')) {
      return 'Comparative Evidence Analysis';
    } else if (intent.contains('interaction')) {
      return 'Mechanism & Pharmacology Briefing';
    } else if (intent.contains('contradiction') || intent.contains('safety')) {
      return 'Safety & Evidence Assessment';
    } else if (intent.contains('trial')) {
      return 'Clinical Trial Evidence Briefing';
    } else if (resp.targetIndication.isEmpty || resp.targetIndication == 'Unspecified Indication' || intent.contains('general') || intent.contains('evidence')) {
      return 'Drug Intelligence & Evidence Briefing';
    }
    return 'Drug Repurposing Executive Briefing';
  }

  String _getReportSubtitle(PharmalyxQueryResponse resp) {
    final mol = resp.primaryMolecule.isNotEmpty ? resp.primaryMolecule : 'Unspecified Molecule';
    final ind = resp.targetIndication;
    final hasInd = ind.isNotEmpty && ind != 'Unspecified Indication';

    if (hasInd) {
      return 'Molecule: $mol • Indication: $ind';
    }
    return 'Molecule: $mol';
  }

  Widget _buildPharmalyxReportView(BuildContext context, PharmalyxQueryResponse resp) {
    final title = _getReportTitle(resp);
    final subtitle = _getReportSubtitle(resp);

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        children: [
          // Validation Warning Banner if report is invalid
          if (!resp.isValidForPdf) ...[
            Container(
              padding: const EdgeInsets.all(16),
              margin: const EdgeInsets.only(bottom: 20),
              decoration: BoxDecoration(
                color: Colors.red[50],
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: Colors.red[300]!),
              ),
              child: Row(
                children: [
                  const FaIcon(FontAwesomeIcons.circleExclamation, color: Colors.red, size: 24),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('PDF Export Validation Warning', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: Colors.red[900])),
                        const SizedBox(height: 4),
                        Text(
                          resp.validationWarnings.join('\n'),
                          style: GoogleFonts.outfit(fontSize: 12, color: Colors.red[800]),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],

          // Report Paper Container
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(36),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              boxShadow: [
                BoxShadow(color: Colors.black.withValues(alpha: 0.08), blurRadius: 20, offset: const Offset(0, 10)),
              ],
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Header
                Center(
                  child: Column(
                    children: [
                      const FaIcon(FontAwesomeIcons.dna, size: 36, color: AppTheme.primary),
                      const SizedBox(height: 12),
                      Text(
                        'PHARMALYX RESEARCH INTELLIGENCE',
                        style: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.bold, letterSpacing: 2.0, color: AppTheme.secondary),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        title,
                        style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: AppTheme.textPrimary),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        subtitle,
                        style: GoogleFonts.outfit(fontSize: 14, fontWeight: FontWeight.w600, color: AppTheme.primary),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Generated on ${DateTime.now().toString().split(' ')[0]} • ${resp.evidenceStrength} Evidence Strength',
                        style: GoogleFonts.outfit(color: Colors.grey[500], fontSize: 12),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 24),
                const Divider(thickness: 2, color: AppTheme.primary),
                const SizedBox(height: 24),

                // Source Health Status Indicators
                if (resp.sourceStatuses.isNotEmpty) ...[
                  Text('DATA SOURCE PROVENANCE STATUS:', style: _headingStyle()),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: resp.sourceStatuses.entries.map((entry) {
                      final isOk = entry.value == 'success';
                      return Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(
                          color: isOk ? Colors.green[50] : Colors.amber[50],
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: isOk ? Colors.green[300]! : Colors.amber[300]!),
                        ),
                        child: Text(
                          '${entry.key.toUpperCase()}: ${entry.value.toUpperCase()}',
                          style: GoogleFonts.outfit(fontSize: 10, fontWeight: FontWeight.bold, color: isOk ? Colors.green[900] : Colors.amber[900]),
                        ),
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 24),
                ],

                // Executive Summary
                Text('1. EXECUTIVE SUMMARY', style: _headingStyle()),
                const SizedBox(height: 8),
                Text(
                  MarkdownReportGenerator.sanitizeSummaryText(
                    resp.mainSummary.isNotEmpty ? resp.mainSummary : resp.responseText,
                    resp.sourceStatuses,
                    resp.evidenceCards,
                  ),
                  style: GoogleFonts.outfit(fontSize: 14, height: 1.6, color: AppTheme.textPrimary),
                ),
                const SizedBox(height: 24),

                // Key Findings
                if (resp.keyFindings.isNotEmpty) ...[
                  Text('2. KEY CLINICAL FINDINGS', style: _headingStyle()),
                  const SizedBox(height: 8),
                  ...resp.keyFindings.map((kf) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text('• ', style: TextStyle(fontWeight: FontWeight.bold)),
                            Expanded(
                              child: Text(
                                '${kf.finding} (${kf.citation})',
                                style: GoogleFonts.outfit(fontSize: 13, height: 1.5, color: AppTheme.textPrimary),
                              ),
                            ),
                          ],
                        ),
                      )),
                  const SizedBox(height: 24),
                ],

                // Contradiction Analysis
                if (resp.contradictionAlerts.isNotEmpty) ...[
                  Text('3. CONFLICTING EVIDENCE & CONTRADICTIONS', style: _headingStyle()),
                  const SizedBox(height: 8),
                  ...resp.contradictionAlerts.map((ca) => Container(
                        padding: const EdgeInsets.all(12),
                        margin: const EdgeInsets.only(bottom: 8),
                        decoration: BoxDecoration(
                          color: Colors.amber[50],
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: Colors.amber[300]!),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              '${ca.headline} (ContraScore: ${ca.contraScore.toStringAsFixed(3)})',
                              style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 13, color: Colors.amber[900]),
                            ),
                            const SizedBox(height: 4),
                            Text(ca.explanation, style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.textPrimary)),
                          ],
                        ),
                      )),
                  const SizedBox(height: 24),
                ],

                // Evidence Strength & Rationale
                Text('4. EVIDENCE STRENGTH & RATIONALE', style: _headingStyle()),
                const SizedBox(height: 8),
                Text(
                  '${resp.evidenceStrength}: ${resp.evidenceStrengthRationale}',
                  style: GoogleFonts.outfit(fontSize: 13, height: 1.5, color: AppTheme.textPrimary),
                ),
                const SizedBox(height: 32),

                Center(
                  child: Text(
                    "CONFIDENTIAL — PHARMALYX SCIENTIFIC RESEARCH INTELLIGENCE",
                    style: GoogleFonts.outfit(fontSize: 10, color: Colors.grey[400], letterSpacing: 1.0),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 28),

          // Action Buttons: PDF and Markdown
          Wrap(
            spacing: 16,
            runSpacing: 12,
            alignment: WrapAlignment.center,
            children: [
              ElevatedButton.icon(
                onPressed: () => _generatePdf(context),
                icon: const FaIcon(FontAwesomeIcons.filePdf, size: 16),
                label: Text(
                  resp.isValidForPdf ? "Download Full PDF Report" : "PDF Export Blocked (Validation Required)",
                  style: GoogleFonts.outfit(fontSize: 14, fontWeight: FontWeight.bold),
                ),
                style: ElevatedButton.styleFrom(
                  backgroundColor: resp.isValidForPdf ? AppTheme.primary : Colors.grey,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
              ),
              OutlinedButton.icon(
                onPressed: () => _downloadMarkdown(context),
                icon: const FaIcon(FontAwesomeIcons.fileLines, size: 16),
                label: Text(
                  "Download Markdown Report",
                  style: GoogleFonts.outfit(fontSize: 14, fontWeight: FontWeight.bold),
                ),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppTheme.primary,
                  side: const BorderSide(color: AppTheme.primary),
                  padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
              ),
            ],
          ),
          const SizedBox(height: 40),
        ],
      ),
    );
  }

  Widget _buildLegacyReportView(BuildContext context, dynamic data) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Container(
        padding: const EdgeInsets.all(24),
        color: Colors.white,
        child: Text(data['summary'] ?? '', style: GoogleFonts.outfit()),
      ),
    );
  }

  TextStyle _headingStyle() {
    return GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.w800, color: AppTheme.primary, letterSpacing: 1.2);
  }

  Future<void> _generatePdf(BuildContext context) async {
    final passedResp = ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?;
    final state = Provider.of<AppState>(context, listen: false);
    final resp = passedResp ?? state.latestResearchResponse;

    if (resp == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('No research response available to export')));
      return;
    }

    if (!resp.isValidForPdf) {
      showDialog(
        context: context,
        builder: (context) => AlertDialog(
          title: Text('PDF Export Blocked', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: Colors.red)),
          content: Text(
            'This report failed pre-export validation:\n\n${resp.validationWarnings.join("\n")}',
            style: GoogleFonts.outfit(fontSize: 14),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('OK'),
            ),
          ],
        ),
      );
      return;
    }

    final pdf = pw.Document();

    pdf.addPage(
      pw.MultiPage(
        pageFormat: PdfPageFormat.a4,
        margin: const pw.EdgeInsets.all(32),
        build: (pw.Context context) {
          return [
            pw.Header(
              level: 0,
              child: pw.Row(
                mainAxisAlignment: pw.MainAxisAlignment.spaceBetween,
                children: [
                  pw.Text('Pharmalyx Research Intelligence', style: pw.TextStyle(fontSize: 16, fontWeight: pw.FontWeight.bold, color: PdfColors.blue900)),
                  pw.Text('CONFIDENTIAL', style: const pw.TextStyle(fontSize: 10, color: PdfColors.grey700)),
                ],
              ),
            ),
            pw.SizedBox(height: 16),
            pw.Text(_getReportTitle(resp), style: pw.TextStyle(fontSize: 20, fontWeight: pw.FontWeight.bold)),
            pw.SizedBox(height: 4),
            pw.Text(_getReportSubtitle(resp), style: pw.TextStyle(fontSize: 12, fontWeight: pw.FontWeight.bold, color: PdfColors.blue800)),
            pw.SizedBox(height: 16),
            pw.Divider(),

            if (resp.sourceStatuses.isNotEmpty) ...[
              pw.Text('Data Source Provenance Status:', style: pw.TextStyle(fontSize: 10, fontWeight: pw.FontWeight.bold, color: PdfColors.blue900)),
              pw.SizedBox(height: 4),
              pw.Text(
                resp.sourceStatuses.entries.map((e) => '${e.key.toUpperCase()}: ${e.value.toUpperCase()}').join('  |  '),
                style: const pw.TextStyle(fontSize: 9, color: PdfColors.grey800),
              ),
              pw.SizedBox(height: 12),
            ],

            pw.Text('Executive Summary', style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold, color: PdfColors.blue900)),
            pw.SizedBox(height: 8),
            pw.Text(
              MarkdownReportGenerator.sanitizeSummaryText(
                resp.mainSummary.isNotEmpty ? resp.mainSummary : resp.responseText,
                resp.sourceStatuses,
                resp.evidenceCards,
              ),
            ),
            pw.SizedBox(height: 16),

            if (resp.keyFindings.isNotEmpty) ...[
              pw.Text('Key Clinical Findings', style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold, color: PdfColors.blue900)),
              pw.SizedBox(height: 8),
              ...resp.keyFindings.map((kf) => pw.Bullet(text: '${kf.finding} (${kf.citation})')),
              pw.SizedBox(height: 16),
            ],

            if (resp.evidenceCards.isNotEmpty) ...[
              pw.Text('Ranked Evidence Summary (${resp.evidenceCards.length} Sources)', style: pw.TextStyle(fontSize: 14, fontWeight: pw.FontWeight.bold, color: PdfColors.blue900)),
              pw.SizedBox(height: 8),
              ...resp.evidenceCards.take(5).map((card) => pw.Container(
                    margin: const pw.EdgeInsets.only(bottom: 6),
                    child: pw.Text('• ${card.title} - ${card.authorsShort} (${card.year}) [EQS: ${card.eqsScore.toStringAsFixed(3)}]'),
                  )),
              pw.SizedBox(height: 16),
            ],

            pw.Footer(
              title: pw.Text('Generated by Pharmalyx AI • ${resp.evidenceStrength} Evidence', style: const pw.TextStyle(fontSize: 10, color: PdfColors.grey)),
            ),
          ];
        },
      ),
    );

    try {
      final bytes = await pdf.save();
      final filename = 'pharmalyx_report_${DateTime.now().millisecondsSinceEpoch}.pdf';

      if (kIsWeb) {
        await downloadPdfForWeb(bytes, filename);
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Validated PDF report downloaded successfully.')));
        }
      } else {
        final dir = await getApplicationDocumentsDirectory();
        final file = File('${dir.path}/$filename');
        await file.writeAsBytes(bytes);

        await OpenFilex.open(file.path);
        if (context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Validated PDF report saved to ${file.path}')));
        }
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Error generating PDF: $e')));
      }
    }
  }

  Future<void> _downloadMarkdown(BuildContext context) async {
    final passedResp = ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?;
    final state = Provider.of<AppState>(context, listen: false);
    final resp = passedResp ?? state.latestResearchResponse;

    if (resp == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('No research response available to export')),
      );
      return;
    }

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
          SnackBar(content: Text('Failed to export Markdown: $e'), backgroundColor: Colors.red[800]),
        );
      }
    }
  }
}
