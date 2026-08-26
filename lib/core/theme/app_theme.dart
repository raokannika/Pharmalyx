import 'package:flutter/material.dart';

class AppTheme {
  static ThemeData get lightTheme {
    return ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: const Color(0xFF0A0E1A),
        primary: const Color(0xFF0A0E1A),
        secondary: const Color(0xFF00D4FF),
      ),
    );
  }
}
