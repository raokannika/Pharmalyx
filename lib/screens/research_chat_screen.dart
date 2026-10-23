import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:flutter_markdown/flutter_markdown.dart';

import '../providers/app_state.dart';
import '../theme/app_theme.dart';

class ResearchChatScreen extends StatefulWidget {
  const ResearchChatScreen({super.key});

  @override
  State<ResearchChatScreen> createState() => _ResearchChatScreenState();
}

class _ResearchChatScreenState extends State<ResearchChatScreen> {
  final TextEditingController _queryController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  final List<String> _exampleQueries = [
    "What is the evidence for Metformin in Non-Alcoholic Fatty Liver Disease (NAFLD)?",
    "Compare Semaglutide vs Tirzepatide in cardiovascular risk reduction.",
    "Are there contradictory clinical trials for Montelukast in pediatric asthma?",
    "What are the drug interactions and mechanism of action for Pembrolizumab?",
  ];

  @override
  void dispose() {
    _queryController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  void _submitQuery(String text) {
    if (text.trim().isEmpty) return;
    _queryController.clear();
    Provider.of<AppState>(context, listen: false).submitResearchQuery(text);
    _scrollToBottom();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final showBackButton = Navigator.canPop(context) || ModalRoute.of(context)?.settings.name == '/research';

    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        leading: showBackButton
            ? IconButton(
                icon: const FaIcon(FontAwesomeIcons.arrowLeft, size: 18, color: AppTheme.textPrimary),
                onPressed: () {
                  if (Navigator.canPop(context)) {
                    Navigator.pop(context);
                  } else {
                    Navigator.pushReplacementNamed(context, '/home');
                  }
                },
              )
            : null,
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: AppTheme.primary.withValues(alpha: 0.1),
                borderRadius: BorderRadius.circular(10),
              ),
              child: const FaIcon(FontAwesomeIcons.dna, size: 18, color: AppTheme.primary),
            ),
            const SizedBox(width: 12),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'PHARMALYX RESEARCH',
                  style: GoogleFonts.outfit(
                    fontWeight: FontWeight.w800,
                    fontSize: 16,
                    letterSpacing: 1.5,
                    color: AppTheme.textPrimary,
                  ),
                ),
                Text(
                  '6-Agent Intelligence Pipeline',
                  style: GoogleFonts.outfit(
                    fontSize: 11,
                    color: AppTheme.textSecondary,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const FaIcon(FontAwesomeIcons.trashCan, size: 16),
            tooltip: 'Clear Session',
            onPressed: () {
              Provider.of<AppState>(context, listen: false).clearResearchChat();
            },
          ),
          const SizedBox(width: 8),
        ],
        backgroundColor: Colors.white,
        elevation: 1,
      ),
      body: Consumer<AppState>(
        builder: (context, state, _) {
          final messages = state.researchChatMessages;

          if (messages.isEmpty && !state.isResearching) {
            return _buildEmptyWelcomeState();
          }

          return Column(
            children: [
              Expanded(
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1100),
                    child: ListView.builder(
                      controller: _scrollController,
                      padding: const EdgeInsets.all(16),
                      itemCount: messages.length + (state.isResearching ? 1 : 0),
                      itemBuilder: (context, index) {
                        if (index == messages.length && state.isResearching) {
                          return _buildPipelineProgressCard();
                        }

                        final message = messages[index];
                        return _buildChatMessage(message);
                      },
                    ),
                  ),
                ),
              ),
              _buildInputBar(state.isResearching),
            ],
          );
        },
      ),
    );
  }

  Widget _buildEmptyWelcomeState() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1100),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFF00C4B4), Color(0xFF0056D2)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(24),
                  boxShadow: [
                    BoxShadow(
                      color: AppTheme.primary.withValues(alpha: 0.25),
                      blurRadius: 20,
                      offset: const Offset(0, 8),
                    ),
                  ],
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const FaIcon(FontAwesomeIcons.microscope, color: Colors.white, size: 24),
                        const SizedBox(width: 12),
                        Text(
                          'Pharmalyx Research Engine',
                          style: GoogleFonts.outfit(
                            fontSize: 20,
                            fontWeight: FontWeight.bold,
                            color: Colors.white,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'Ask any natural language research question. The 6-agent pipeline will retrieve multi-source evidence (PubMed, ClinicalTrials.gov, DrugBank), calculate Evidence Quality Scores (EQS), detect contradictory findings, and generate a citation-backed synthesis.',
                      style: GoogleFonts.outfit(
                        fontSize: 14,
                        color: Colors.white.withValues(alpha: 0.9),
                        height: 1.5,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 28),
              Text(
                'SUGGESTED RESEARCH QUERIES',
                style: GoogleFonts.outfit(
                  fontSize: 12,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 1.5,
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(height: 12),
              ..._exampleQueries.map((query) => Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: InkWell(
                      onTap: () => _submitQuery(query),
                      borderRadius: BorderRadius.circular(16),
                      child: Container(
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(16),
                          border: Border.all(color: Colors.black.withValues(alpha: 0.06)),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.02),
                              blurRadius: 8,
                              offset: const Offset(0, 2),
                            ),
                          ],
                        ),
                        child: Row(
                          children: [
                            const FaIcon(FontAwesomeIcons.magnifyingGlass, size: 14, color: AppTheme.primary),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Text(
                                query,
                                style: GoogleFonts.outfit(
                                  fontSize: 14,
                                  fontWeight: FontWeight.w500,
                                  color: AppTheme.textPrimary,
                                ),
                              ),
                            ),
                            const Icon(Icons.arrow_forward_ios_rounded, size: 14, color: AppTheme.textSecondary),
                          ],
                        ),
                      ),
                    ),
                  )),
              const SizedBox(height: 24),
              _buildInputBar(false),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildPipelineProgressCard() {
    return Container(
      margin: const EdgeInsets.symmetric(vertical: 12),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: AppTheme.primary.withValues(alpha: 0.3)),
        boxShadow: [
          BoxShadow(
            color: AppTheme.primary.withValues(alpha: 0.08),
            blurRadius: 16,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const SizedBox(
                width: 20,
                height: 20,
                child: CircularProgressIndicator(strokeWidth: 2.5, color: AppTheme.primary),
              ),
              const SizedBox(width: 12),
              Text(
                'Executing 6-Agent Pipeline...',
                style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 15, color: AppTheme.primary),
              ),
            ],
          ),
          const SizedBox(height: 16),
          _buildAgentStep("1. QUA", "Biomedical NER & Intent Classification", true),
          _buildAgentStep("2. Retrieval", "Multi-Source Fetch (PubMed, CT.gov, DrugBank)", true),
          _buildAgentStep("3. Ranking", "Computing Evidence Quality Scores (EQS)", true),
          _buildAgentStep("4. Contradictions", "NLI Pairwise Inference & ContraScore", true),
          _buildAgentStep("5. Summarisation", "Abstractive Synthesis & Inline Citations", true),
          _buildAgentStep("6. Response Gen", "Assembling Research Output Cards", true),
        ],
      ),
    );
  }

  Widget _buildAgentStep(String name, String desc, bool active) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          FaIcon(FontAwesomeIcons.circleDot, size: 10, color: active ? AppTheme.primary : Colors.grey[300]),
          const SizedBox(width: 10),
          Text(name, style: GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.bold, color: AppTheme.textPrimary)),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              desc,
              style: GoogleFonts.outfit(fontSize: 11, color: AppTheme.textSecondary),
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildChatMessage(ResearchChatMessage msg) {
    final isUser = msg.role == 'user';

    if (isUser) {
      return Align(
        alignment: Alignment.centerRight,
        child: Container(
          margin: const EdgeInsets.only(bottom: 16, left: 48),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          decoration: BoxDecoration(
            gradient: const LinearGradient(
              colors: [Color(0xFF00C4B4), Color(0xFF0056D2)],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            borderRadius: const BorderRadius.only(
              topLeft: Radius.circular(20),
              topRight: Radius.circular(20),
              bottomLeft: Radius.circular(20),
            ),
          ),
          child: Text(
            msg.content,
            style: GoogleFonts.outfit(color: Colors.white, fontSize: 15, fontWeight: FontWeight.w500),
          ),
        ),
      );
    }

    final resp = msg.response;

    return Container(
      margin: const EdgeInsets.only(bottom: 24, right: 16),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.04),
            blurRadius: 12,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header badges
          if (resp != null) ...[
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 8,
              runSpacing: 6,
              children: [
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    _buildBadge(resp.intentLabel.replaceAll('_', ' ').toUpperCase(), AppTheme.secondary),
                    _buildStrengthBadge(resp.evidenceStrength),
                  ],
                ),
                Text(
                  '${resp.processingTimeMs}ms',
                  style: GoogleFonts.outfit(fontSize: 11, color: AppTheme.textSecondary),
                ),
              ],
            ),
            const SizedBox(height: 16),
          ],

          // Markdown Content
          MarkdownBody(
            data: msg.content,
            styleSheet: MarkdownStyleSheet(
              p: GoogleFonts.outfit(fontSize: 15, height: 1.6, color: AppTheme.textPrimary),
              h2: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold, color: AppTheme.primary),
              h3: GoogleFonts.outfit(fontSize: 16, fontWeight: FontWeight.w600, color: AppTheme.secondary),
            ),
          ),

          if (resp != null) ...[
            const SizedBox(height: 20),

            // Quick Action Buttons
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                ElevatedButton.icon(
                  onPressed: () {
                    final sid = resp.sessionId;
                    final routeName = sid.isNotEmpty
                        ? '/investigation_results?sessionId=$sid'
                        : '/investigation_results';
                    Navigator.pushNamed(context, routeName, arguments: resp);
                  },
                  icon: const FaIcon(FontAwesomeIcons.fileContract, size: 14),
                  label: const Text('17-Section Intelligence Report'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.primary,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                    textStyle: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.bold),
                  ),
                ),
                OutlinedButton.icon(
                  onPressed: () {
                    Navigator.pushNamed(context, '/evidence_results', arguments: resp);
                  },
                  icon: const FaIcon(FontAwesomeIcons.layerGroup, size: 14),
                  label: Text('Evidence Cards (${resp.evidenceCards.length})'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                    textStyle: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600),
                  ),
                ),
                if (resp.contradictionAlerts.isNotEmpty)
                  OutlinedButton.icon(
                    onPressed: () {
                      Navigator.pushNamed(context, '/contradiction_detail', arguments: resp);
                    },
                    icon: const FaIcon(FontAwesomeIcons.triangleExclamation, size: 14, color: Colors.orange),
                    label: Text(
                      'Conflicts (${resp.contradictionAlerts.length})',
                      style: GoogleFonts.outfit(fontSize: 13, color: Colors.orange[800], fontWeight: FontWeight.bold),
                    ),
                    style: OutlinedButton.styleFrom(
                      side: const BorderSide(color: Colors.orange),
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                    ),
                  ),
              ],
            ),

            // Follow-up suggestions
            if (resp.followUpSuggestions.isNotEmpty) ...[
              const SizedBox(height: 20),
              Text(
                'SUGGESTED NEXT QUERIES:',
                style: GoogleFonts.outfit(
                  fontSize: 11,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 1.2,
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(height: 8),
              ...resp.followUpSuggestions.map((sug) => Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: InkWell(
                      onTap: () => _submitQuery(sug),
                      child: Row(
                        children: [
                          const Icon(Icons.subdirectory_arrow_right, size: 16, color: AppTheme.primary),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              sug,
                              style: GoogleFonts.outfit(
                                fontSize: 13,
                                color: AppTheme.secondary,
                                fontWeight: FontWeight.w500,
                                decoration: TextDecoration.underline,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  )),
            ],
          ],
        ],
      ),
    );
  }

  Widget _buildBadge(String label, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        label,
        style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.bold, color: color),
      ),
    );
  }

  Widget _buildStrengthBadge(String strength) {
    Color color;
    switch (strength.toLowerCase()) {
      case 'strong':
        color = Colors.green[700]!;
        break;
      case 'moderate':
        color = Colors.blue[700]!;
        break;
      case 'weak':
        color = Colors.amber[800]!;
        break;
      default:
        color = Colors.grey[700]!;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          FaIcon(FontAwesomeIcons.shieldHalved, size: 10, color: color),
          const SizedBox(width: 4),
          Text(
            '$strength Evidence',
            style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.bold, color: color),
          ),
        ],
      ),
    );
  }

  Widget _buildInputBar(bool isBusy) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.05),
            blurRadius: 10,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1100),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _queryController,
                    enabled: !isBusy,
                    onSubmitted: _submitQuery,
                    style: GoogleFonts.outfit(fontSize: 15, color: AppTheme.textPrimary),
                    decoration: InputDecoration(
                      hintText: isBusy ? 'Analyzing evidence...' : 'Ask a research question...',
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(24),
                        borderSide: BorderSide(color: Colors.grey[300]!),
                      ),
                      contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                IconButton.filled(
                  onPressed: isBusy ? null : () => _submitQuery(_queryController.text),
                  icon: const FaIcon(FontAwesomeIcons.arrowUp, size: 16),
                  style: IconButton.styleFrom(
                    backgroundColor: AppTheme.primary,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.all(16),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
