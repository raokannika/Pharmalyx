import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:flutter_dotenv/flutter_dotenv.dart';

import '../models/research_models.dart';

/// HTTP Client service for the Pharmalyx FastAPI backend.
class PharmalyxApiService {
  late final String baseUrl;

  PharmalyxApiService({String? baseUrl}) {
    final envUrl = dotenv.env['BACKEND_URL'];
    this.baseUrl = baseUrl ?? (envUrl != null && envUrl.isNotEmpty ? envUrl : 'http://localhost:8000');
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
      final response = await http
          .post(
            url,
            headers: {'Content-Type': 'application/json'},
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
      final response = await http.get(url).timeout(const Duration(seconds: 10));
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
      final response = await http.get(url).timeout(const Duration(seconds: 10));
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
      final response = await http.delete(url).timeout(const Duration(seconds: 10));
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
      final response = await http.get(url).timeout(const Duration(seconds: 10));
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as List;
        return data.cast<Map<String, dynamic>>();
      }
    } catch (e) {
      debugPrint("Failed to fetch investigations for session $sessionId: $e");
    }
    return [];
  }

  /// Health check
  Future<bool> checkHealth() async {
    try {
      final url = Uri.parse('$baseUrl/api/v1/health');
      final response = await http.get(url).timeout(const Duration(seconds: 5));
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
