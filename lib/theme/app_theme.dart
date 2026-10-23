import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';

class AppSpacing {
  static const double xs = 4.0;
  static const double sm = 8.0;
  static const double md = 16.0;
  static const double lg = 24.0;
  static const double xl = 32.0;
  static const double xxl = 48.0;
}

class AppRadius {
  static const double sm = 8.0;
  static const double md = 12.0;
  static const double lg = 16.0;
  static const double xl = 20.0;
  static const double full = 999.0;
}

class AppTheme {
  // Brand Colors - Clean Medical Clinical Palette
  static const Color background = Color(0xFFF8FAFC); // Very light grey-blue
  static const Color surface = Colors.white;
  static const Color primary = Color(0xFF00897B); // Deep Medical Teal
  static const Color primaryLight = Color(0xFFE0F2F1); // Teal Tint
  static const Color primaryDark = Color(0xFF004D40); // Dark Teal
  static const Color secondary = Color(0xFF0056D2); // Royal Blue
  static const Color secondaryLight = Color(0xFFEFF6FF); // Blue Tint
  static const Color accent = Color(0xFFFF299C); 
  
  // Semantic Status Colors
  static const Color success = Color(0xFF059669); // Emerald
  static const Color successLight = Color(0xFFECFDF5);
  static const Color warning = Color(0xFFD97706); // Amber
  static const Color warningLight = Color(0xFFFFFBEB);
  static const Color error = Color(0xFFDC2626); // Crimson
  static const Color errorLight = Color(0xFFFEF2F2);
  static const Color info = Color(0xFF2563EB); // Info Blue
  static const Color infoLight = Color(0xFFEFF6FF);
  
  // Text Colors
  static const Color textPrimary = Color(0xFF0F172A); // Deep Slate Navy
  static const Color textSecondary = Color(0xFF475569); // Slate Grey
  static const Color textMuted = Color(0xFF94A3B8); // Muted Slate
  static const Color cardBorder = Color(0xFFE2E8F0); // Subtle Slate Border

  // Responsive Breakpoints
  static bool isMobile(BuildContext context) => MediaQuery.sizeOf(context).width < 768;
  static bool isTablet(BuildContext context) =>
      MediaQuery.sizeOf(context).width >= 768 && MediaQuery.sizeOf(context).width < 1100;
  static bool isDesktop(BuildContext context) => MediaQuery.sizeOf(context).width >= 1100;

  // Gradients
  static const LinearGradient primaryGradient = LinearGradient(
    colors: [Color(0xFF00897B), Color(0xFF0056D2)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient heroCardGradient = LinearGradient(
    colors: [Color(0xFF004D40), Color(0xFF0A2540)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient backgroundGradient = LinearGradient(
    colors: [Color(0xFFF8FAFC), Color(0xFFF1F5F9)],
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
  );

  // Accessible Status Indicator Badges (combines color + icon + text)
  static Widget buildEvidenceStrengthBadge(String strength) {
    Color bg;
    Color fg;
    FaIconData icon;
    String label;

    final norm = strength.toLowerCase().trim();
    if (norm.contains('high') || norm.contains('robust')) {
      bg = successLight;
      fg = success;
      icon = FontAwesomeIcons.shield;
      label = 'High Evidence Strength';
    } else if (norm.contains('mod')) {
      bg = warningLight;
      fg = warning;
      icon = FontAwesomeIcons.shieldHalved;
      label = 'Moderate Evidence Strength';
    } else {
      bg = const Color(0xFFF1F5F9);
      fg = textSecondary;
      icon = FontAwesomeIcons.circleExclamation;
      label = 'Emerging Evidence';
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(AppRadius.sm),
        border: Border.all(color: fg.withValues(alpha: 0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          FaIcon(icon, size: 12, color: fg),
          const SizedBox(width: 6),
          Text(
            label,
            style: GoogleFonts.outfit(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: fg,
            ),
          ),
        ],
      ),
    );
  }

  static Widget buildContradictionBadge(int alertCount) {
    if (alertCount > 0) {
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: warningLight,
          borderRadius: BorderRadius.circular(AppRadius.sm),
          border: Border.all(color: warning.withValues(alpha: 0.4)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const FaIcon(FontAwesomeIcons.triangleExclamation, size: 12, color: warning),
            const SizedBox(width: 6),
            Text(
              '$alertCount Contradiction${alertCount > 1 ? 's' : ''} Flagged',
              style: GoogleFonts.outfit(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: warning,
              ),
            ),
          ],
        ),
      );
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: successLight,
        borderRadius: BorderRadius.circular(AppRadius.sm),
        border: Border.all(color: success.withValues(alpha: 0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const FaIcon(FontAwesomeIcons.circleCheck, size: 12, color: success),
          const SizedBox(width: 6),
          Text(
            'No Contradictions Detected',
            style: GoogleFonts.outfit(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: success,
            ),
          ),
        ],
      ),
    );
  }

  static Widget buildSourceCountBadge(int count) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: primaryLight,
        borderRadius: BorderRadius.circular(AppRadius.sm),
        border: Border.all(color: primary.withValues(alpha: 0.3)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          const FaIcon(FontAwesomeIcons.bookOpen, size: 12, color: primary),
          const SizedBox(width: 6),
          Text(
            '$count Verified Source${count == 1 ? '' : 's'}',
            style: GoogleFonts.outfit(
              fontSize: 12,
              fontWeight: FontWeight.w600,
              color: primary,
            ),
          ),
        ],
      ),
    );
  }

  static ThemeData get lightTheme {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      scaffoldBackgroundColor: background,
      primaryColor: primary,
      colorScheme: const ColorScheme.light(
        primary: primary,
        secondary: secondary,
        surface: surface,
        error: error,
      ),
      
      // Text Theme
      textTheme: GoogleFonts.outfitTextTheme(ThemeData.light().textTheme).apply(
        bodyColor: textPrimary,
        displayColor: textPrimary,
      ),

      // AppBar Theme
      appBarTheme: AppBarTheme(
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: false,
        iconTheme: const IconThemeData(color: textPrimary),
        titleTextStyle: GoogleFonts.outfit(
          color: textPrimary,
          fontSize: 20,
          fontWeight: FontWeight.w600,
          letterSpacing: 0.5,
        ),
      ),

      // Card Theme
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppRadius.lg),
          side: const BorderSide(color: cardBorder, width: 1),
        ),
      ),

      // Input Decoration
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadius.md),
          borderSide: const BorderSide(color: cardBorder, width: 1),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadius.md),
          borderSide: const BorderSide(color: cardBorder, width: 1),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppRadius.md),
          borderSide: const BorderSide(color: primary, width: 2),
        ),
        labelStyle: const TextStyle(color: textSecondary),
        hintStyle: const TextStyle(color: textMuted),
        prefixIconColor: textSecondary,
      ),

      // Elevated Button
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: primary,
          foregroundColor: Colors.white,
          elevation: 0,
          padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 24),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(AppRadius.md),
          ),
          textStyle: GoogleFonts.outfit(
            fontSize: 15,
            fontWeight: FontWeight.w600,
            letterSpacing: 0.5,
          ),
        ),
      ),

      // Navigation Bar (Material 3)
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: Colors.white,
        elevation: 8,
        indicatorColor: primaryLight,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) {
            return GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.w600, color: primary);
          }
          return GoogleFonts.outfit(fontSize: 12, fontWeight: FontWeight.w500, color: textSecondary);
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.selected)) {
            return const IconThemeData(color: primary, size: 22);
          }
          return const IconThemeData(color: textSecondary, size: 20);
        }),
      ),

      // Navigation Rail (Desktop)
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: Colors.white,
        elevation: 2,
        indicatorColor: primaryLight,
        selectedIconTheme: const IconThemeData(color: primary, size: 22),
        unselectedIconTheme: const IconThemeData(color: textSecondary, size: 20),
        selectedLabelTextStyle: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w600, color: primary),
        unselectedLabelTextStyle: GoogleFonts.outfit(fontSize: 13, fontWeight: FontWeight.w500, color: textSecondary),
      ),
    );
  }
}
