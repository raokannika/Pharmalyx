import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:flutter_dotenv/flutter_dotenv.dart';

import '../models/research_models.dart';

/// HTTP Client service for the Pharmalyx FastAPI backend.
class PharmalyxApiService {
  late final String baseUrl;
  final http.Client _client;

  PharmalyxApiService({String? baseUrl, http.Client? httpClient})
      : _client = httpClient ?? http.Client() {
    // 1. Check dart-define compile-time environment variable (--dart-define=API_BASE_URL=... or BACKEND_URL=...)
    const compileTimeUrl = String.fromEnvironment('API_BASE_URL', defaultValue: String.fromEnvironment('BACKEND_URL', defaultValue: ''));
    
    // 2. Check runtime dotenv configuration
    String? envUrl;
    try {
      if (dotenv.isInitialized) {
        envUrl = dotenv.env['API_BASE_URL'] ?? dotenv.env['BACKEND_URL'] ?? dotenv.env['PHARMALYX_API_URL'];
      }
    } catch (_) {}

    // 3. Fallback priority: constructor argument > compile-time dart-define > dotenv > localhost
    if (baseUrl != null && baseUrl.isNotEmpty) {
      this.baseUrl = baseUrl;
    } else if (compileTimeUrl.isNotEmpty) {
      this.baseUrl = compileTimeUrl;
    } else if (envUrl != null && envUrl.isNotEmpty) {
      this.baseUrl = envUrl;
    } else {
      this.baseUrl = 'http://localhost:8000';
    }
  }

  String? _authToken;

  String? get authToken => _authToken;

  void setAuthToken(String? token) {
    _authToken = token;
  }

  Map<String, String> _buildHeaders() {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (_authToken != null && _authToken!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $_authToken';
      headers['X-Auth-Token'] = _authToken!;
    }
    return headers;
  }

  /// Register a new user account with backend.
  Future<Map<String, dynamic>> register({
    required String username,
    required String password,
    String? email,
  }) async {
    final url = Uri.parse('$baseUrl/api/v1/auth/register');
    final response = await _client
        .post(
          url,
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'username': username.trim(),
            'password': password,
            if (email != null && email.trim().isNotEmpty) 'email': email.trim(),
          }),
        )
        .timeout(const Duration(seconds: 15));

    final Map<String, dynamic> data = jsonDecode(response.body);
    if (response.statusCode == 201) {
      final token = data['token'] as String?;
      if (token != null) _authToken = token;
      return data;
    } else {
      throw Exception(data['detail'] ?? 'Registration failed with status ${response.statusCode}');
    }
  }

  /// Authenticate an existing user with username and password.
  Future<Map<String, dynamic>> login({
    required String username,
    required String password,
  }) async {
    final url = Uri.parse('$baseUrl/api/v1/auth/login');
    final response = await _client
        .post(
          url,
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'username': username.trim(),
            'password': password,
          }),
        )
        .timeout(const Duration(seconds: 15));

    final Map<String, dynamic> data = jsonDecode(response.body);
    if (response.statusCode == 200) {
      final token = data['token'] as String?;
      if (token != null) _authToken = token;
      return data;
    } else {
      throw Exception(data['detail'] ?? 'Login failed with status ${response.statusCode}');
    }
  }

  /// Retrieve profile of current authenticated user.
  Future<Map<String, dynamic>> getMe() async {
    final url = Uri.parse('$baseUrl/api/v1/auth/me');
    final response = await _client
        .get(url, headers: _buildHeaders())
        .timeout(const Duration(seconds: 10));

    final Map<String, dynamic> data = jsonDecode(response.body);
    if (response.statusCode == 200) {
      return data;
    } else {
      throw Exception(data['detail'] ?? 'Failed to retrieve profile: ${response.statusCode}');
    }
  }

  /// Log out and invalidate backend session token.
  Future<bool> logout() async {
    final url = Uri.parse('$baseUrl/api/v1/auth/logout');
    try {
      final response = await _client
          .post(url, headers: _buildHeaders())
          .timeout(const Duration(seconds: 10));
      _authToken = null;
      return response.statusCode == 200;
    } catch (_) {
      _authToken = null;
      return false;
    }
  }

  /// Submit a research query to the 6-agent pipeline.
  Future<PharmalyxQueryResponse> submitQuery({
    required String rawQuery,
    String? sessionId,
    List<Map<String, String>>? conversationHistory,
    Map<String, dynamic>? userPreferences,
    String verbosity = 'standard',
  }) async {
    final url = Uri.parse('$baseUrl/api/v1/query');

    final payload = <String, dynamic>{
      'raw_query': rawQuery,
      if (sessionId != null && sessionId.trim().isNotEmpty)
        'session_id': sessionId.trim(),
      'conversation_history': conversationHistory ?? [],
      'user_preferences': userPreferences ?? {
        'verbosity': verbosity,
        'temporal_preference': 'recent',
        'study_type_preference': ['all'],
      },
    };

    debugPrint("Sending query to Pharmalyx Backend: $url");

    try {
      final response = await _client
          .post(
            url,
            headers: _buildHeaders(),
            body: jsonEncode(payload),
          )
          .timeout(const Duration(seconds: 180));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        return PharmalyxQueryResponse.fromJson(data);
      } else {
        final errorData = jsonDecode(response.body);
        throw Exception(errorData['detail'] ?? 'Server error ${response.statusCode}');
      }
    } catch (e) {
      debugPrint("Pharmalyx API Error: $e");
      rethrow;
    }
  }

  /// List saved research sessions from SQLite database.
  Future<List<Map<String, dynamic>>> listSessions({int limit = 50, int offset = 0}) async {
    final url = Uri.parse('$baseUrl/api/v1/sessions?limit=$limit&offset=$offset');
    try {
      final response = await _client.get(url).timeout(const Duration(seconds: 10));
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as List;
        return data.cast<Map<String, dynamic>>();
      }
    } catch (e) {
      debugPrint("Failed to fetch sessions from backend: $e");
    }
    return [];
  }

  /// Get specific session detail with queries and latest result.
  Future<Map<String, dynamic>?> getSession(String sessionId) async {
    final url = Uri.parse('$baseUrl/api/v1/sessions/$sessionId');
    try {
      final response = await _client.get(url).timeout(const Duration(seconds: 10));
      if (response.statusCode == 200) {
        return jsonDecode(response.body) as Map<String, dynamic>;
      }
    } catch (e) {
      debugPrint("Failed to fetch session $sessionId: $e");
    }
    return null;
  }

  /// Delete a research session.
  Future<bool> deleteSession(String sessionId) async {
    final url = Uri.parse('$baseUrl/api/v1/sessions/$sessionId');
    try {
      final response = await _client.delete(url).timeout(const Duration(seconds: 10));
      return response.statusCode == 200;
    } catch (e) {
      debugPrint("Failed to delete session $sessionId: $e");
      return false;
    }
  }

  /// Get investigation results for a session.
  Future<List<Map<String, dynamic>>> getSessionInvestigations(String sessionId) async {
    final url = Uri.parse('$baseUrl/api/v1/sessions/$sessionId/investigations');
    try {
      final response = await _client.get(url).timeout(const Duration(seconds: 10));
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as List;
        return data.cast<Map<String, dynamic>>();
      }
    } catch (e) {
      debugPrint("Failed to fetch investigations for session $sessionId: $e");
    }
    return [];
  }

  /// Export evidence cards as CSV string from the backend endpoint.
  Future<String> exportCsv(Map<String, dynamic> responsePayload) async {
    final url = Uri.parse('$baseUrl/api/v1/export/csv');
    try {
      final response = await _client
          .post(
            url,
            headers: _buildHeaders(),
            body: jsonEncode(responsePayload),
          )
          .timeout(const Duration(seconds: 30));

      if (response.statusCode == 200) {
        return utf8.decode(response.bodyBytes);
      } else {
        try {
          final errorData = jsonDecode(response.body);
          throw Exception(errorData['detail'] ?? 'CSV export failed with status ${response.statusCode}');
        } catch (e) {
          if (e is Exception && e.toString().contains('CSV export')) rethrow;
          throw Exception('CSV export failed with status ${response.statusCode}');
        }
      }
    } catch (e) {
      debugPrint("Pharmalyx CSV Export API Error: $e");
      rethrow;
    }
  }

  /// Export citations as BibTeX from the backend endpoint.
  Future<String> exportBibtex(Map<String, dynamic> responsePayload) async {
    final url = Uri.parse('$baseUrl/api/v1/export/bibtex');
    try {
      final response = await _client
          .post(
            url,
            headers: _buildHeaders(),
            body: jsonEncode(responsePayload),
          )
          .timeout(const Duration(seconds: 30));

      if (response.statusCode == 200) {
        return utf8.decode(response.bodyBytes);
      } else {
        throw Exception('BibTeX export failed with status ${response.statusCode}');
      }
    } catch (e) {
      debugPrint("Pharmalyx BibTeX Export API Error: $e");
      rethrow;
    }
  }

  /// Health check
  Future<bool> checkHealth() async {
    try {
      final url = Uri.parse('$baseUrl/api/v1/health');
      final response = await _client.get(url).timeout(const Duration(seconds: 5));
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        return data['status'] == 'healthy';
      }
    } catch (e) {
      debugPrint("Backend health check failed: $e");
    }
    return false;
  }
}

