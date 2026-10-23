import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import '../providers/app_state.dart';
import '../theme/app_theme.dart';
import '../widgets/research_guidance_sheet.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      appBar: AppBar(
        title: Text('Settings', style: GoogleFonts.outfit(color: AppTheme.textPrimary, fontWeight: FontWeight.w600)),
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: true,
        iconTheme: const IconThemeData(color: AppTheme.textPrimary),
      ),
      body: Consumer<AppState>(
        builder: (context, state, _) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(24.0),
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 900),
                child: Column(
                  children: [
                    // Profile Header
                    _buildProfileCard(context, state),
                    const SizedBox(height: 32),

                    // Section: Preferences
                    _buildSectionHeader("NOTIFICATIONS"),
                    const SizedBox(height: 16),
                    _buildSettingContainer([
                      _buildSwitchTile("Email Alerts", "Receive updates via email", state.emailNotifications, (v) => state.setEmailNotifications(v)),
                      _buildDivider(),
                      _buildSwitchTile("Push Notifications", "Real-time mobile alerts", state.pushNotifications, (v) => state.setPushNotifications(v)),
                      _buildDivider(),
                      _buildSwitchTile("Daily Digest", "Summary every morning", state.dailyDigest, (v) => state.setDailyDigest(v)),
                    ]),

                    const SizedBox(height: 32),

                    // Section: Intelligence Sources
                    _buildSectionHeader("DATA SOURCES"),
                    const SizedBox(height: 16),
                    _buildSettingContainer([
                      _buildSwitchTile("FDA Databases", "Drug approvals & recalls", state.sourceFDA, (v) => state.setSourceFDA(v)),
                      _buildDivider(),
                      _buildSwitchTile("EMA Regulatory", "European Medicines Agency", state.sourceEMA, (v) => state.setSourceEMA(v)),
                      _buildDivider(),
                      _buildSwitchTile("PubMed Central", "Biomedical literature", state.sourcePubMed, (v) => state.setSourcePubMed(v)),
                      _buildDivider(),
                      _buildSwitchTile("ClinicalTrials.gov", "Active study registries", state.sourceClinicalTrials, (v) => state.setSourceClinicalTrials(v)),
                    ]),

                    const SizedBox(height: 32),

                    // Section: Account
                    _buildSectionHeader("SYSTEM"),
                    const SizedBox(height: 16),
                    _buildSettingContainer([
                      _buildActionTile(
                        "Change Password",
                        FontAwesomeIcons.lock,
                        onTap: () => _showChangePasswordDialog(context),
                      ),
                      _buildDivider(),
                      _buildActionTile(
                        "Privacy Policy",
                        FontAwesomeIcons.shieldHalved,
                        onTap: () => _showPrivacyPolicyDialog(context),
                      ),
                      _buildDivider(),
                      _buildActionTile(
                        "Research Methodology & Guidance",
                        FontAwesomeIcons.circleQuestion,
                        onTap: () => ResearchGuidanceSheet.show(context),
                      ),
                      _buildDivider(),
                      _buildActionTile(
                        "Log Out",
                        FontAwesomeIcons.rightFromBracket,
                        isDestructive: true,
                        onTap: () => _showLogOutDialog(context, state),
                      ),
                    ]),

                    const SizedBox(height: 48),
                    Text(
                      "Pharmalyx v1.0.2 (Build 45)",
                      style: GoogleFonts.outfit(color: AppTheme.textSecondary, fontSize: 12),
                    ),
                    const SizedBox(height: 24),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  void _showEditProfileDialog(BuildContext context, AppState state) {
    final controller = TextEditingController(text: state.userName);
    showDialog(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          backgroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
          title: Text(
            'Edit Profile',
            style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: AppTheme.textPrimary),
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Display Name',
                style: GoogleFonts.outfit(fontSize: 13, color: AppTheme.textSecondary),
              ),
              const SizedBox(height: 8),
              TextField(
                controller: controller,
                autofocus: true,
                style: GoogleFonts.outfit(color: AppTheme.textPrimary),
                decoration: InputDecoration(
                  hintText: 'Enter your name',
                  contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: BorderSide(color: Colors.grey.withValues(alpha: 0.3)),
                  ),
                  focusedBorder: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: const BorderSide(color: AppTheme.primary, width: 1.5),
                  ),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: Text(
                'Cancel',
                style: GoogleFonts.outfit(color: AppTheme.textSecondary, fontWeight: FontWeight.w600),
              ),
            ),
            ElevatedButton(
              onPressed: () {
                final trimmed = controller.text.trim();
                if (trimmed.isNotEmpty) {
                  state.setUserName(trimmed);
                }
                Navigator.pop(dialogContext);
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.primary,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              child: Text(
                'Save',
                style: GoogleFonts.outfit(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        );
      },
    );
  }

  void _showChangePasswordDialog(BuildContext context) {
    showDialog(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          backgroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
          title: Row(
            children: [
              const FaIcon(FontAwesomeIcons.lock, size: 18, color: AppTheme.primary),
              const SizedBox(width: 10),
              Text(
                'Change Password',
                style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: AppTheme.textPrimary),
              ),
            ],
          ),
          content: Text(
            'Pharmalyx is currently operating in local single-user research mode with secure local session storage. Multi-user enterprise credential management is managed through organization SSO.',
            style: GoogleFonts.outfit(fontSize: 14, color: AppTheme.textSecondary, height: 1.4),
          ),
          actions: [
            ElevatedButton(
              onPressed: () => Navigator.pop(dialogContext),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.primary,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              child: Text('Understood', style: GoogleFonts.outfit(fontWeight: FontWeight.w600)),
            ),
          ],
        );
      },
    );
  }

  void _showPrivacyPolicyDialog(BuildContext context) {
    showDialog(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          backgroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
          title: Row(
            children: [
              const FaIcon(FontAwesomeIcons.shieldHalved, size: 18, color: AppTheme.primary),
              const SizedBox(width: 10),
              Text(
                'Privacy & Data Policy',
                style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: AppTheme.textPrimary),
              ),
            ],
          ),
          content: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'Data Sovereignty & Local Storage',
                  style: GoogleFonts.outfit(fontWeight: FontWeight.w600, fontSize: 14, color: AppTheme.textPrimary),
                ),
                const SizedBox(height: 6),
                Text(
                  'All scientific research investigations, agent queries, and evidence summaries remain strictly local on your device. Pharmalyx does not monetize or retain proprietary pharmaceutical research queries.',
                  style: GoogleFonts.outfit(fontSize: 13, color: AppTheme.textSecondary, height: 1.4),
                ),
                const SizedBox(height: 12),
                Text(
                  'Intelligence Data Sources',
                  style: GoogleFonts.outfit(fontWeight: FontWeight.w600, fontSize: 14, color: AppTheme.textPrimary),
                ),
                const SizedBox(height: 6),
                Text(
                  'Retrieval queries communicate directly with public scientific APIs (PubMed Central, ClinicalTrials.gov, FDA) or your configured private local engine instance.',
                  style: GoogleFonts.outfit(fontSize: 13, color: AppTheme.textSecondary, height: 1.4),
                ),
              ],
            ),
          ),
          actions: [
            ElevatedButton(
              onPressed: () => Navigator.pop(dialogContext),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.primary,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              child: Text('Close', style: GoogleFonts.outfit(fontWeight: FontWeight.w600)),
            ),
          ],
        );
      },
    );
  }

  void _showLogOutDialog(BuildContext context, AppState state) {
    showDialog(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          backgroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
          title: Text(
            'Log Out',
            style: GoogleFonts.outfit(fontWeight: FontWeight.bold, color: Colors.red),
          ),
          content: Text(
            'Are you sure you want to end your current research session and log out?',
            style: GoogleFonts.outfit(fontSize: 14, color: AppTheme.textSecondary),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: Text(
                'Cancel',
                style: GoogleFonts.outfit(color: AppTheme.textSecondary, fontWeight: FontWeight.w600),
              ),
            ),
            ElevatedButton(
              onPressed: () {
                Navigator.pop(dialogContext);
                state.clearResearchChat();
                Navigator.pushNamedAndRemoveUntil(context, '/login', (route) => false);
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: Colors.red,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
              child: Text(
                'Log Out',
                style: GoogleFonts.outfit(fontWeight: FontWeight.w600),
              ),
            ),
          ],
        );
      },
    );
  }

  Widget _buildProfileCard(BuildContext context, AppState state) {
    final initials = state.userName.trim().isNotEmpty
        ? state.userName.trim().split(' ').map((e) => e.isNotEmpty ? e[0] : '').take(2).join().toUpperCase()
        : "TC";

    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
        boxShadow: [
          BoxShadow(color: Colors.black.withValues(alpha: 0.04), blurRadius: 15, offset: const Offset(0, 5)),
        ],
      ),
      child: Row(
        children: [
          CircleAvatar(
            radius: 32,
            backgroundColor: AppTheme.primary.withValues(alpha: 0.1),
            child: Text(
              initials.isNotEmpty ? initials : "TC",
              style: GoogleFonts.outfit(fontSize: 24, fontWeight: FontWeight.bold, color: AppTheme.primary),
            ),
          ),
          const SizedBox(width: 20),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  state.userName,
                  style: GoogleFonts.outfit(fontSize: 18, fontWeight: FontWeight.bold, color: AppTheme.textPrimary),
                ),
                Text(
                  "Senior Research Analyst",
                  style: GoogleFonts.outfit(fontSize: 14, color: AppTheme.textSecondary),
                ),
              ],
            ),
          ),
          IconButton(
            onPressed: () => _showEditProfileDialog(context, state),
            icon: const FaIcon(FontAwesomeIcons.penToSquare, size: 18, color: AppTheme.textSecondary),
          )
        ],
      ),
    );
  }

  Widget _buildSectionHeader(String title) {
    return Padding(
      padding: const EdgeInsets.only(left: 8.0),
      child: Row(
        children: [
          Text(
            title,
            style: GoogleFonts.outfit(
              fontSize: 12, 
              fontWeight: FontWeight.w800, 
              letterSpacing: 1.5,
              color: AppTheme.textSecondary
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSettingContainer(List<Widget> children) {
    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(color: Colors.black.withValues(alpha: 0.02), blurRadius: 10, offset: const Offset(0, 2)),
        ],
        border: Border.all(color: Colors.black.withValues(alpha: 0.03)),
      ),
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        clipBehavior: Clip.antiAlias,
        child: Column(children: children),
      ),
    );
  }

  Widget _buildSwitchTile(String title, String subtitle, bool value, Function(bool) onChanged) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: GoogleFonts.outfit(fontSize: 16, fontWeight: FontWeight.w500, color: AppTheme.textPrimary)),
                const SizedBox(height: 2),
                Text(subtitle, style: GoogleFonts.outfit(fontSize: 12, color: AppTheme.textSecondary)),
              ],
            ),
          ),
          Switch.adaptive(
            value: value, 
            onChanged: onChanged,
            activeThumbColor: AppTheme.primary,
            activeTrackColor: AppTheme.primary.withValues(alpha: 0.2),
          ),
        ],
      ),
    );
  }

  Widget _buildActionTile(String title, FaIconData icon, {bool isDestructive = false, VoidCallback? onTap}) {
    return ListTile(
      contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
      leading: FaIcon(icon, size: 18, color: isDestructive ? Colors.red : AppTheme.textSecondary),
      title: Text(
        title, 
        style: GoogleFonts.outfit(
          fontSize: 16, 
          fontWeight: FontWeight.w500, 
          color: isDestructive ? Colors.red : AppTheme.textPrimary
        )
      ),
      trailing: const Icon(Icons.chevron_right, size: 20, color: Colors.grey),
      onTap: onTap ?? () {},
    );
  }

  Widget _buildDivider() {
    return Divider(height: 1, thickness: 1, color: Colors.grey.withValues(alpha: 0.1));
  }
}
