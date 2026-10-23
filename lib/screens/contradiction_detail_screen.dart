import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';

import '../theme/app_theme.dart';
import '../models/research_models.dart';

class ContradictionDetailScreen extends StatelessWidget {
  final PharmalyxQueryResponse? response;

  const ContradictionDetailScreen({super.key, this.response});

  @override
  Widget build(BuildContext context) {
    final resp = response ??
        (ModalRoute.of(context)?.settings.arguments as PharmalyxQueryResponse?);

    if (resp == null || resp.contradictionAlerts.isEmpty) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Contradiction Analysis'),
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
              const FaIcon(FontAwesomeIcons.circleCheck, size: 48, color: Colors.green),
              const SizedBox(height: 16),
              Text('No evidence contradictions detected.', style: GoogleFonts.outfit(color: Colors.grey[400])),
            ],
          ),
        ),
      );
    }

    final alerts = resp.contradictionAlerts;

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        leading: IconButton(
          icon: FaIcon(FontAwesomeIcons.arrowLeft, size: 20, color: Colors.amber[900]),
          onPressed: () {
            if (Navigator.canPop(context)) {
              Navigator.pop(context);
            } else {
              Navigator.pushReplacementNamed(context, '/home');
            }
          },
        ),
        title: Text(
          '⚠ Contradiction Alerts (${alerts.length})',
          style: GoogleFonts.outfit(fontWeight: FontWeight.w700, fontSize: 18, color: Colors.amber[900]),
        ),
        backgroundColor: Colors.amber[50],
        elevation: 1,
        iconTheme: IconThemeData(color: Colors.amber[900]),
      ),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: alerts.length,
        itemBuilder: (context, index) {
          final alert = alerts[index];
          return _buildContradictionCard(context, alert, index + 1);
        },
      ),
    );
  }

  Widget _buildContradictionCard(BuildContext context, PharmalyxContradictionAlert alert, int index) {
    Color severityColor;
    if (alert.severity == 'high') {
      severityColor = Colors.red[700]!;
    } else if (alert.severity == 'medium') {
      severityColor = Colors.amber[800]!;
    } else {
      severityColor = Colors.blue[700]!;
    }

    return Container(
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: severityColor.withValues(alpha: 0.4), width: 1.5),
        boxShadow: [
          BoxShadow(
            color: severityColor.withValues(alpha: 0.05),
            blurRadius: 12,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header: Entity, ContraScore gauge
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
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: severityColor.withValues(alpha: 0.1),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  '${alert.severity.toUpperCase()} SEVERITY',
                  style: GoogleFonts.outfit(fontSize: 10, fontWeight: FontWeight.bold, color: severityColor),
                ),
              ),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: Colors.purple[50],
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  'Entity: ${alert.entity}',
                  style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.purple[800]),
                ),
              ),
            ],
          ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: Colors.red[50],
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.red[200]!),
                ),
                child: Text(
                  'ContraScore ${alert.contraScore.toStringAsFixed(3)}',
                  style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.w800, color: Colors.red[800]),
                ),
              ),
            ],
          ),

          const SizedBox(height: 16),

          // Side-by-Side Claim Comparison
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: Colors.grey[50],
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
            ),
            child: Column(
              children: [
                // Claim 1
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: Colors.blue[100],
                        shape: BoxShape.circle,
                      ),
                      child: Text('1', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 12, color: Colors.blue[900])),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '"${alert.claim1Excerpt}"',
                            style: GoogleFonts.outfit(fontSize: 13, height: 1.4, fontWeight: FontWeight.w500, color: AppTheme.textPrimary),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            '— ${alert.claim1Source}',
                            style: GoogleFonts.outfit(fontSize: 11, color: AppTheme.textSecondary, fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),

                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 12),
                  child: Divider(),
                ),

                // Claim 2
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(6),
                      decoration: BoxDecoration(
                        color: Colors.orange[100],
                        shape: BoxShape.circle,
                      ),
                      child: Text('2', style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 12, color: Colors.orange[900])),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            '"${alert.claim2Excerpt}"',
                            style: GoogleFonts.outfit(fontSize: 13, height: 1.4, fontWeight: FontWeight.w500, color: AppTheme.textPrimary),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            '— ${alert.claim2Source}',
                            style: GoogleFonts.outfit(fontSize: 11, color: AppTheme.textSecondary, fontWeight: FontWeight.bold),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),

          const SizedBox(height: 16),

          // AI Explanation Section
          if (alert.explanation.isNotEmpty) ...[
            Text(
              'AI ANALYST EXPLANATION',
              style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: AppTheme.textSecondary),
            ),
            const SizedBox(height: 6),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: AppTheme.primary.withValues(alpha: 0.05),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppTheme.primary.withValues(alpha: 0.2)),
              ),
              child: Text(
                alert.explanation,
                style: GoogleFonts.outfit(fontSize: 13, height: 1.5, color: AppTheme.textPrimary),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
