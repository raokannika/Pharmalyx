import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';

class NewInvestigationScreen extends StatefulWidget {
  const NewInvestigationScreen({super.key});

  @override
  State<NewInvestigationScreen> createState() => _NewInvestigationScreenState();
}

class _NewInvestigationScreenState extends State<NewInvestigationScreen> {
  final TextEditingController _queryController = TextEditingController();
  
  // Context Controllers
  final TextEditingController _therapyAreaController = TextEditingController(text: 'Respiratory');
  final TextEditingController _geographyController = TextEditingController(text: 'Global');
  final TextEditingController _timeHorizonController = TextEditingController(text: '5 Years');
  
  bool _isContextExpanded = true;

  @override
  void dispose() {
    _queryController.dispose();
    _therapyAreaController.dispose();
    _geographyController.dispose();
    _timeHorizonController.dispose();
    super.dispose();
  }

  void _runAnalysis() {
    if (_queryController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter a research question.')),
      );
      return;
    }

    final appState = Provider.of<AppState>(context, listen: false);
    appState.setTabIndex(1);
    appState.submitResearchQuery(_queryController.text);

    if (Navigator.canPop(context)) {
      Navigator.pop(context);
    } else {
      Navigator.pushReplacementNamed(context, '/home');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: Text('New Investigation', style: GoogleFonts.outfit(fontWeight: FontWeight.w600, color: AppTheme.textPrimary)),
        leading: IconButton(
          key: const Key('newInvestigationBackButton'),
          icon: const FaIcon(FontAwesomeIcons.arrowLeft, size: 20, color: AppTheme.textPrimary),
          onPressed: () {
            if (Navigator.canPop(context)) {
              Navigator.pop(context);
            } else {
              Navigator.pushReplacementNamed(context, '/home');
            }
          },
        ),
        backgroundColor: Colors.transparent,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 900),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // STEP 1: RESEARCH QUESTION
                Text(
                  'Research Question',
                  style: GoogleFonts.outfit(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                    letterSpacing: 0.5,
                  ),
                ),
                const SizedBox(height: 12),
                Container(
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
                    boxShadow: [
                      BoxShadow(color: Colors.black.withValues(alpha: 0.03), blurRadius: 10, offset: const Offset(0, 4)),
                    ],
                  ),
                  child: TextField(
                    controller: _queryController,
                    maxLines: 4,
                    style: const TextStyle(color: AppTheme.textPrimary),
                    decoration: InputDecoration(
                      hintText: 'e.g. Identify unmet needs in pediatric asthma treatment with Montelukast...',
                      border: InputBorder.none,
                      contentPadding: const EdgeInsets.all(16),
                      hintStyle: TextStyle(color: Colors.grey[400]),
                      enabledBorder: InputBorder.none,
                      focusedBorder: InputBorder.none,
                    ),
                  ),
                ),
                
                const SizedBox(height: 32),

                // STEP 2: CONTEXT
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Context & Parameters',
                      style: GoogleFonts.outfit(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textPrimary,
                        letterSpacing: 0.5,
                      ),
                    ),
                    IconButton(
                      icon: Icon(_isContextExpanded ? Icons.keyboard_arrow_up : Icons.keyboard_arrow_down, color: Colors.grey[400]),
                      onPressed: () => setState(() => _isContextExpanded = !_isContextExpanded),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(),
                    )
                  ],
                ),
                const SizedBox(height: 12),
                if (_isContextExpanded)
                  Container(
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
                      boxShadow: [BoxShadow(color: Colors.black.withValues(alpha: 0.02), blurRadius: 5)],
                    ),
                    child: Column(
                      children: [
                        _buildInputField('Therapy Area', _therapyAreaController, FontAwesomeIcons.heartPulse),
                        const SizedBox(height: 16),
                        _buildInputField('Geography', _geographyController, FontAwesomeIcons.earthAmericas),
                        const SizedBox(height: 16),
                        _buildInputField('Time Horizon', _timeHorizonController, FontAwesomeIcons.clock),
                      ],
                    ),
                  ),

                const SizedBox(height: 32),

                // STEP 3: ACTIVE INTELLIGENCE PIPELINE
                Text(
                  'Active Intelligence Pipeline (6 Agents)',
                  style: GoogleFonts.outfit(
                    fontSize: 14,
                    fontWeight: FontWeight.w700,
                    color: AppTheme.textPrimary,
                    letterSpacing: 0.5,
                  ),
                ),
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: Colors.black.withValues(alpha: 0.05)),
                    boxShadow: [BoxShadow(color: Colors.black.withValues(alpha: 0.02), blurRadius: 5)],
                  ),
                  child: Column(
                    children: [
                      _buildPipelineAgentRow('1. QUA', 'Query Understanding Agent', 'Biomedical NER & Intent Classification'),
                      const Divider(height: 16),
                      _buildPipelineAgentRow('2. RA', 'Retrieval Agent', 'Multi-Source Fetch (PubMed, ClinicalTrials.gov, DrugBank)'),
                      const Divider(height: 16),
                      _buildPipelineAgentRow('3. ERA', 'Evidence Ranking Agent', 'Evidence Quality Score (EQS) Computation'),
                      const Divider(height: 16),
                      _buildPipelineAgentRow('4. CDA', 'Contradiction Detection Agent', 'Pairwise NLI & ContraScore Analysis'),
                      const Divider(height: 16),
                      _buildPipelineAgentRow('5. SA', 'Summarisation Agent', '17-Section Abstractive Synthesis'),
                      const Divider(height: 16),
                      _buildPipelineAgentRow('6. RGA', 'Response Generation Agent', 'Validation & Structured Intelligence Report'),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Container(
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: Colors.white,
            border: Border(top: BorderSide(color: Colors.black.withValues(alpha: 0.05))),
          ),
          child: Center(
            heightFactor: 1.0,
            child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 900),
            child: ElevatedButton(
              onPressed: _runAnalysis,
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.primary,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 16),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const FaIcon(FontAwesomeIcons.bolt, size: 18),
                  const SizedBox(width: 8),
                  Text('Launch Investigation', style: GoogleFonts.outfit(fontWeight: FontWeight.w700, fontSize: 16)),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

  Widget _buildPipelineAgentRow(String code, String name, String description) {
    return Row(
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          decoration: BoxDecoration(
            color: AppTheme.primary.withValues(alpha: 0.1),
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: AppTheme.primary.withValues(alpha: 0.3)),
          ),
          child: Text(
            code,
            style: GoogleFonts.outfit(fontSize: 11, fontWeight: FontWeight.bold, color: AppTheme.primary),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(name, style: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600, color: AppTheme.textPrimary)),
              Text(description, style: GoogleFonts.outfit(fontSize: 11, color: AppTheme.textSecondary)),
            ],
          ),
        ),
        const Icon(Icons.check_circle, size: 16, color: AppTheme.primary),
      ],
    );
  }

  Widget _buildInputField(String label, TextEditingController controller, FaIconData icon) {
    return Row(
      children: [
        FaIcon(icon, size: 16, color: Colors.grey[400]),
        const SizedBox(width: 16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: GoogleFonts.outfit(fontSize: 12, color: Colors.grey[500], fontWeight: FontWeight.w500)),
              TextField(
                controller: controller,
                style: GoogleFonts.outfit(fontWeight: FontWeight.w600, fontSize: 14, color: AppTheme.textPrimary),
                decoration: const InputDecoration(
                  isDense: true,
                  contentPadding: EdgeInsets.symmetric(vertical: 4),
                  border: InputBorder.none,
                  enabledBorder: InputBorder.none,
                  focusedBorder: InputBorder.none,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
