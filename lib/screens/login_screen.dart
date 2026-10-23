import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:google_fonts/google_fonts.dart';
import 'dart:ui'; // For ColorFilter, ImageFilter

import '../providers/app_state.dart';
import '../theme/app_theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _nameController = TextEditingController();
  final _passwordController = TextEditingController(); 
  final _formKey = GlobalKey<FormState>();
  bool _obscurePassword = true;
  String? _errorMessage;

  bool _isLoading = false;

  @override
  void dispose() {
    _nameController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _login() async {
    setState(() {
      _errorMessage = null;
    });

    if (!_formKey.currentState!.validate()) {
      setState(() {
        _errorMessage = 'Please enter valid credentials to initialize session.';
      });
      return;
    }

    final agentId = _nameController.text.trim();
    final passkey = _passwordController.text;

    if (passkey.trim().length < 6) {
      setState(() {
        _errorMessage = 'Invalid passkey. Passkey must be at least 6 characters.';
      });
      return;
    }

    setState(() {
      _isLoading = true;
    });

    try {
      final appState = Provider.of<AppState>(context, listen: false);
      final success = await appState.login(agentId, passkey);
      if (!mounted) return;

      if (success) {
        final pending = appState.pendingRedirectRoute;
        if (pending != null && pending.isNotEmpty) {
          appState.clearPendingRedirect();
          Navigator.pushReplacementNamed(context, pending);
        } else {
          Navigator.pushReplacementNamed(context, '/home');
        }
      } else {
        setState(() {
          _errorMessage = appState.authError ?? 'Invalid username or password.';
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMessage = 'Authentication error: ${e.toString().replaceFirst("Exception: ", "")}';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  void _showRegistrationDialog() {
    final regFormKey = GlobalKey<FormState>();
    final regUsernameController = TextEditingController();
    final regPasswordController = TextEditingController();
    final regConfirmPasswordController = TextEditingController();
    final regEmailController = TextEditingController();
    String? regError;
    bool regLoading = false;
    bool obscureRegPass = true;

    showDialog(
      context: context,
      barrierDismissible: !regLoading,
      builder: (dialogCtx) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              backgroundColor: Colors.white,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
              title: Row(
                children: [
                  const FaIcon(FontAwesomeIcons.userPlus, size: 20, color: AppTheme.primary),
                  const SizedBox(width: 10),
                  Text(
                    'Create Researcher Account',
                    style: GoogleFonts.outfit(fontWeight: FontWeight.bold, fontSize: 18, color: AppTheme.textPrimary),
                  ),
                ],
              ),
              content: SingleChildScrollView(
                child: SizedBox(
                  width: 360,
                  child: Form(
                    key: regFormKey,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Register persistent research credentials on the local Pharmalyx backend.',
                          style: GoogleFonts.outfit(fontSize: 13, color: AppTheme.textSecondary),
                        ),
                        const SizedBox(height: 16),
                        if (regError != null) ...[
                          Container(
                            key: const Key('reg_error_banner'),
                            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                            decoration: BoxDecoration(
                              color: Colors.red[50],
                              borderRadius: BorderRadius.circular(10),
                              border: Border.all(color: Colors.red[300]!),
                            ),
                            child: Row(
                              children: [
                                Icon(Icons.error_outline_rounded, color: Colors.red[700], size: 18),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(
                                    regError!,
                                    style: TextStyle(color: Colors.red[900], fontSize: 12, fontWeight: FontWeight.w500),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 12),
                        ],
                        TextFormField(
                          key: const Key('reg_username_field'),
                          controller: regUsernameController,
                          decoration: const InputDecoration(
                            prefixIcon: Icon(Icons.person_rounded),
                            hintText: 'Username (min 3 chars)',
                            labelText: 'Username',
                          ),
                          validator: (val) {
                            if (val == null || val.trim().isEmpty) return 'Username is required';
                            if (val.trim().length < 3) return 'Username must be at least 3 characters';
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          key: const Key('reg_email_field'),
                          controller: regEmailController,
                          decoration: const InputDecoration(
                            prefixIcon: Icon(Icons.email_outlined),
                            hintText: 'Optional contact email',
                            labelText: 'Email (Optional)',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          key: const Key('reg_password_field'),
                          controller: regPasswordController,
                          obscureText: obscureRegPass,
                          decoration: InputDecoration(
                            prefixIcon: const Icon(Icons.lock_outline_rounded),
                            hintText: 'Passkey (min 6 chars)',
                            labelText: 'Passkey',
                            suffixIcon: IconButton(
                              icon: Icon(
                                obscureRegPass ? Icons.visibility_off_rounded : Icons.visibility_rounded,
                                size: 18,
                              ),
                              onPressed: () {
                                setDialogState(() {
                                  obscureRegPass = !obscureRegPass;
                                });
                              },
                            ),
                          ),
                          validator: (val) {
                            if (val == null || val.isEmpty) return 'Passkey is required';
                            if (val.length < 6) return 'Passkey must be at least 6 characters';
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          key: const Key('reg_confirm_password_field'),
                          controller: regConfirmPasswordController,
                          obscureText: obscureRegPass,
                          decoration: const InputDecoration(
                            prefixIcon: Icon(Icons.lock_rounded),
                            hintText: 'Confirm Passkey',
                            labelText: 'Confirm Passkey',
                          ),
                          validator: (val) {
                            if (val != regPasswordController.text) return 'Passkeys do not match';
                            return null;
                          },
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed: regLoading ? null : () => Navigator.pop(dialogCtx),
                  child: const Text('Cancel'),
                ),
                ElevatedButton(
                  key: const Key('reg_submit_button'),
                  onPressed: regLoading
                      ? null
                      : () async {
                          setDialogState(() {
                            regError = null;
                          });
                          if (!regFormKey.currentState!.validate()) return;

                          setDialogState(() {
                            regLoading = true;
                          });

                          try {
                            final appState = Provider.of<AppState>(context, listen: false);
                            final success = await appState.register(
                              username: regUsernameController.text.trim(),
                              password: regPasswordController.text,
                              email: regEmailController.text.trim().isNotEmpty
                                  ? regEmailController.text.trim()
                                  : null,
                            );

                            if (!mounted) return;

                            if (success) {
                              final pending = appState.pendingRedirectRoute;
                              if (dialogCtx.mounted) {
                                Navigator.pop(dialogCtx);
                              }
                              if (!context.mounted) return;
                              if (pending != null && pending.isNotEmpty) {
                                appState.clearPendingRedirect();
                                Navigator.pushReplacementNamed(context, pending);
                              } else {
                                Navigator.pushReplacementNamed(context, '/home');
                              }
                            } else {
                              setDialogState(() {
                                regError = appState.authError ?? 'Registration failed';
                                regLoading = false;
                              });
                            }
                          } catch (e) {
                            setDialogState(() {
                              regError = e.toString().replaceFirst("Exception: ", "");
                              regLoading = false;
                            });
                          }
                        },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.primary,
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  child: regLoading
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                        )
                      : const Text('Register & Sign In'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: AppTheme.backgroundGradient,
        ),
        child: Stack(
          children: [
            // Ambient BackgroundGlows (Light)
            Positioned(
              top: -100,
              right: -100,
              child: Container(
                width: 300,
                height: 300,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AppTheme.primary.withValues(alpha: 0.05),
                ),
              ),
            ),
             Positioned(
              bottom: -50,
              left: -50,
              child: Container(
                width: 250,
                height: 250,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AppTheme.secondary.withValues(alpha: 0.05),
                ),
              ),
            ),

            SafeArea(
              child: Center(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.symmetric(horizontal: 24.0),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      // Animated Logo Container
                      Center(
                        child: Container(
                          width: 100,
                          height: 100,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            gradient: const LinearGradient(
                              colors: [Color(0xFF00C4B4), Color(0xFF0056D2)],
                              begin: Alignment.topLeft,
                              end: Alignment.bottomRight,
                            ),
                            boxShadow: [
                              BoxShadow(
                                color: AppTheme.primary.withValues(alpha: 0.2),
                                blurRadius: 30,
                                spreadRadius: -5,
                                offset: const Offset(0, 10),
                              ),
                            ],
                          ),
                          child: const Center(
                            child: FaIcon(FontAwesomeIcons.dna, size: 40, color: Colors.white),
                          ),
                        ),
                      ),
                      const SizedBox(height: 40),
                      
                      // Welcome Text
                      Text(
                        'PHARMALYX',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                          letterSpacing: 2.0,
                          color: AppTheme.textPrimary,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Future of Pharma Intelligence',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          color: AppTheme.secondary,
                          letterSpacing: 0.5,
                        ),
                      ),
                      const SizedBox(height: 50),
                
                      // Glass Login Card (White Frosted)
                      ClipRRect(
                        borderRadius: BorderRadius.circular(24),
                        child: BackdropFilter(
                          filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
                          child: Container(
                            padding: const EdgeInsets.all(32),
                            decoration: BoxDecoration(
                              color: Colors.white.withValues(alpha: 0.8),
                              borderRadius: BorderRadius.circular(24),
                              border: Border.all(color: Colors.white),
                              boxShadow: [
                                BoxShadow(
                                  color: Colors.black.withValues(alpha: 0.05),
                                  blurRadius: 20,
                                  offset: const Offset(0, 10),
                                ),
                              ]
                            ),
                            child: Form(
                              key: _formKey,
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    'ACCESS PORTAL',
                                    style: Theme.of(context).textTheme.labelSmall?.copyWith(
                                      color: AppTheme.textSecondary,
                                      fontWeight: FontWeight.bold,
                                      letterSpacing: 1.5,
                                    ),
                                  ),
                                  const SizedBox(height: 16),

                                  Consumer<AppState>(
                                    builder: (context, state, _) {
                                      if (state.sessionExpired && _errorMessage == null) {
                                        return Container(
                                          key: const Key('session_expired_banner'),
                                          margin: const EdgeInsets.only(bottom: 16),
                                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                                          decoration: BoxDecoration(
                                            color: Colors.amber[50],
                                            borderRadius: BorderRadius.circular(12),
                                            border: Border.all(color: Colors.amber[400]!),
                                          ),
                                          child: Row(
                                            children: [
                                              Icon(Icons.info_outline_rounded, color: Colors.amber[800], size: 20),
                                              const SizedBox(width: 10),
                                              Expanded(
                                                child: Text(
                                                  'Your research session has expired. Please sign in to resume your investigation.',
                                                  style: TextStyle(
                                                    color: Colors.amber[900],
                                                    fontSize: 13,
                                                    fontWeight: FontWeight.w500,
                                                  ),
                                                ),
                                              ),
                                            ],
                                          ),
                                        );
                                      }
                                      return const SizedBox.shrink();
                                    },
                                  ),

                                  if (_errorMessage != null) ...[
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                                      decoration: BoxDecoration(
                                        color: Colors.red[50],
                                        borderRadius: BorderRadius.circular(12),
                                        border: Border.all(color: Colors.red[300]!),
                                      ),
                                      child: Row(
                                        children: [
                                          Icon(Icons.error_outline_rounded, color: Colors.red[700], size: 20),
                                          const SizedBox(width: 10),
                                          Expanded(
                                            child: Text(
                                              _errorMessage!,
                                              style: TextStyle(color: Colors.red[900], fontSize: 13, fontWeight: FontWeight.w500),
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                    const SizedBox(height: 16),
                                  ],
                                  
                                  // Name Input
                                  TextFormField(
                                    controller: _nameController,
                                    style: const TextStyle(color: AppTheme.textPrimary),
                                    decoration: const InputDecoration(
                                      prefixIcon: Icon(Icons.person_rounded),
                                      hintText: 'Agent ID',
                                    ),
                                    validator: (value) => (value == null || value.trim().isEmpty) ? 'Agent ID is required' : null,
                                  ),
                                  const SizedBox(height: 16),
                                  
                                  // Password Input
                                  TextFormField(
                                    controller: _passwordController,
                                    obscureText: _obscurePassword,
                                    style: const TextStyle(color: AppTheme.textPrimary),
                                    decoration: InputDecoration(
                                      prefixIcon: const Icon(Icons.lock_rounded),
                                      hintText: 'Passkey',
                                      suffixIcon: IconButton(
                                        icon: Icon(
                                          _obscurePassword ? Icons.visibility_off_rounded : Icons.visibility_rounded,
                                          size: 20,
                                        ),
                                        onPressed: () {
                                          setState(() {
                                            _obscurePassword = !_obscurePassword;
                                          });
                                        },
                                      ),
                                    ),
                                    validator: (value) {
                                      if (value == null || value.isEmpty) {
                                        return 'Passkey is required';
                                      }
                                      if (value.trim().length < 6) {
                                        return 'Passkey must be at least 6 characters';
                                      }
                                      return null;
                                    },
                                  ),
                                  
                                  const SizedBox(height: 28),
                                  
                                  SizedBox(
                                    width: double.infinity,
                                    child: ElevatedButton(
                                      key: const Key('login_submit_button'),
                                      onPressed: _isLoading ? null : _login,
                                      child: _isLoading
                                          ? const SizedBox(
                                              width: 20,
                                              height: 20,
                                              child: CircularProgressIndicator(
                                                strokeWidth: 2,
                                                color: Colors.white,
                                              ),
                                            )
                                          : const Text('INITIALIZE SESSION'),
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  Center(
                                    child: TextButton.icon(
                                      key: const Key('open_registration_button'),
                                      onPressed: _showRegistrationDialog,
                                      icon: const Icon(Icons.person_add_outlined, size: 16),
                                      label: const Text('Create New User / Register'),
                                      style: TextButton.styleFrom(
                                        foregroundColor: AppTheme.primary,
                                        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ),
                      
                      const SizedBox(height: 48),
                      Text(
                        'SECURE CONNECTION // ENCRYPTED',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.labelSmall?.copyWith(
                          color: AppTheme.textSecondary.withValues(alpha: 0.5),
                          fontSize: 10,
                          letterSpacing: 2,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
