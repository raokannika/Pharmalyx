import 'dart:convert';
import 'package:flutter/material.dart';
import '../models/agent_config.dart';
import '../config/agents.dart';
import '../services/gemini_service.dart';
import '../services/pharmalyx_api_service.dart';
import '../services/session_storage.dart';
import '../models/research_models.dart';

class ResearchChatMessage {
  final String role; // 'user' | 'assistant'
  final String content;
  final PharmalyxQueryResponse? response;
  final DateTime timestamp;

  ResearchChatMessage({
    required this.role,
    required this.content,
    this.response,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();
}

class AppState with ChangeNotifier {
  String _apiKey = '';
  String _modelId = 'gemini-2.5-flash';
  String _userName = 'Dr. Analyst';
  int _selectedTabIndex = 0;

  // Historical data (persistent from SQLite backend)
  final List<Map<String, dynamic>> _history = [];
  bool _isLoadingHistory = false;

  // Active Investigation State (Pharmalyx mode)
  bool _isAnalyzing = false;
  String _currentQuery = '';
  Map<String, dynamic> _investigationContext = {};
  List<String> _selectedAgentIds = [];

  final Map<String, String> _agentStatuses = {};
  final Map<String, dynamic> _agentResults = {};

  // Pharmalyx Research Engine State
  final PharmalyxApiService _apiService;
  final SessionStorage _storage;
  String? _authToken;
  Map<String, dynamic>? _currentUser;
  bool _isAuthenticating = false;
  String? _authError;
  bool _isInitialized = false;
  bool _sessionExpired = false;
  String? _pendingRedirectRoute;
  String? _lastActiveSessionId;

  AppState({
    PharmalyxApiService? apiService,
    SessionStorage? storage,
  })  : _apiService = apiService ?? PharmalyxApiService(),
        _storage = storage ?? SessionStorage() {
    final token = _storage.getItem('pharmalyx_auth_token');
    if (token == null || token.trim().isEmpty) {
      _isInitialized = true;
    }
  }

  bool _isResearching = false;
  String? _researchError;
  PharmalyxQueryResponse? _latestResearchResponse;
  String _currentSessionId = '';
  final List<ResearchChatMessage> _researchChatMessages = [];

  // Live Feed Data (Simulated)
  final List<Map<String, String>> _liveFeedItems = [
    {
      "agent": "IQVIA Insights",
      "update": "Updated respiratory market sizing data available."
    },
    {
      "agent": "Patent Landscape",
      "update": "Flagged expiring CNS patents in key regions."
    },
    {
      "agent": "EXIM Trends",
      "update": "Detected potential API supply dependency risk."
    },
  ];

  // User Preferences State
  String _verbosity = 'standard';
  String _temporalPreference = 'recent';
  List<String> _studyTypePreference = ['all'];

  bool _emailNotifications = true;
  bool _pushNotifications = true;
  bool _dailyDigest = false;

  bool _sourceFDA = true;
  bool _sourceEMA = true;
  bool _sourcePubMed = true;
  bool _sourceClinicalTrials = true;

  // Onboarding state
  bool _hasCompletedOnboarding = false;

  // Getters
  String get apiKey => _apiKey;
  String get modelId => _modelId;
  String get userName => _userName;
  int get selectedTabIndex => _selectedTabIndex;
  List<Map<String, dynamic>> get history => List.unmodifiable(_history);
  bool get isLoadingHistory => _isLoadingHistory;

  bool get isAnalyzing => _isAnalyzing;
  String get currentQuery => _currentQuery;
  Map<String, String> get agentStatuses => Map.unmodifiable(_agentStatuses);
  Map<String, dynamic> get agentResults => Map.unmodifiable(_agentResults);
  List<Map<String, String>> get liveFeedItems => List.unmodifiable(_liveFeedItems);
  List<AgentConfig> get agents => Agents.allAgents;

  // Preferences getters
  String get verbosity => _verbosity;
  String get temporalPreference => _temporalPreference;
  List<String> get studyTypePreference => List.unmodifiable(_studyTypePreference);

  bool get emailNotifications => _emailNotifications;
  bool get pushNotifications => _pushNotifications;
  bool get dailyDigest => _dailyDigest;

  bool get sourceFDA => _sourceFDA;
  bool get sourceEMA => _sourceEMA;
  bool get sourcePubMed => _sourcePubMed;
  bool get sourceClinicalTrials => _sourceClinicalTrials;

  bool get hasCompletedOnboarding => _hasCompletedOnboarding;

  void setOnboardingCompleted(bool completed) {
    _hasCompletedOnboarding = completed;
    notifyListeners();
  }

  Map<String, dynamic> get userPreferencesPayload => {
    'verbosity': _verbosity,
    'temporal_preference': _temporalPreference,
    'study_type_preference': _studyTypePreference,
  };

  // Pharmalyx getters
  bool get isResearching => _isResearching;
  String? get researchError => _researchError;
  PharmalyxQueryResponse? get latestResearchResponse => _latestResearchResponse;
  String get currentSessionId => _currentSessionId;
  List<ResearchChatMessage> get researchChatMessages => List.unmodifiable(_researchChatMessages);

  // Auth getters & state
  PharmalyxApiService get apiService => _apiService;
  SessionStorage get storage => _storage;
  bool get isAuthenticated => _authToken != null && _currentUser != null;
  String? get authToken => _authToken;
  Map<String, dynamic>? get currentUser => _currentUser;
  bool get isAuthenticating => _isAuthenticating;
  String? get authError => _authError;
  bool get isInitialized => _isInitialized;
  bool get sessionExpired => _sessionExpired;
  String? get pendingRedirectRoute => _pendingRedirectRoute;
  String? get lastActiveSessionId => _lastActiveSessionId;

  void clearAuthError() {
    _authError = null;
    notifyListeners();
  }

  void setPendingRedirect(String? route) {
    _pendingRedirectRoute = route;
    if (route != null && route.isNotEmpty) {
      _storage.setItem('pharmalyx_pending_redirect', route);
    } else {
      _storage.removeItem('pharmalyx_pending_redirect');
    }
    notifyListeners();
  }

  void clearPendingRedirect() {
    _pendingRedirectRoute = null;
    _storage.removeItem('pharmalyx_pending_redirect');
    notifyListeners();
  }

  void setActiveSessionId(String sessionId) {
    if (sessionId.trim().isEmpty) return;
    _currentSessionId = sessionId.trim();
    _lastActiveSessionId = sessionId.trim();
    _storage.setItem('pharmalyx_active_session_id', sessionId.trim());
    notifyListeners();
  }

  void clearSessionExpired() {
    _sessionExpired = false;
    notifyListeners();
  }

  /// Restore session and authenticate using persisted credentials in SessionStorage.
  Future<void> initializeAuth() async {
    if (_isInitialized) return;

    final token = _storage.getItem('pharmalyx_auth_token');
    final userJson = _storage.getItem('pharmalyx_user');
    _lastActiveSessionId = _storage.getItem('pharmalyx_active_session_id');
    _pendingRedirectRoute = _storage.getItem('pharmalyx_pending_redirect');

    if (token == null || token.trim().isEmpty) {
      _isInitialized = true;
      _authToken = null;
      _currentUser = null;
      _apiService.setAuthToken(null);
      notifyListeners();
      return;
    }

    _isAuthenticating = true;
    _authToken = token.trim();
    _apiService.setAuthToken(_authToken);

    // If cached user exists, populate optimistically
    if (userJson != null && userJson.trim().isNotEmpty) {
      try {
        _currentUser = jsonDecode(userJson) as Map<String, dynamic>;
        if (_currentUser?['username'] != null) {
          _userName = _currentUser!['username'] as String;
        }
      } catch (_) {}
    }

    notifyListeners();

    try {
      final profile = await _apiService.getMe();
      _currentUser = profile;
      if (profile['username'] != null) {
        _userName = profile['username'] as String;
      }
      _storage.setItem('pharmalyx_user', jsonEncode(profile));
      _sessionExpired = false;

      // Restore active session ID if stored
      if (_lastActiveSessionId != null && _lastActiveSessionId!.trim().isNotEmpty) {
        _currentSessionId = _lastActiveSessionId!.trim();
      }
    } catch (e) {
      debugPrint("Token validation error during initializeAuth: $e");
      final errStr = e.toString().toLowerCase();
      if (errStr.contains('401') ||
          errStr.contains('unauthorized') ||
          errStr.contains('invalid') ||
          errStr.contains('expired')) {
        _sessionExpired = true;
        _authToken = null;
        _currentUser = null;
        _apiService.setAuthToken(null);
        _storage.removeItem('pharmalyx_auth_token');
        _storage.removeItem('pharmalyx_user');
      }
    } finally {
      _isAuthenticating = false;
      _isInitialized = true;
      notifyListeners();
    }
  }

  void setAuthSession({required String token, required Map<String, dynamic> user}) {
    _authToken = token;
    _currentUser = user;
    _userName = user['username'] ?? _userName;
    _apiService.setAuthToken(token);
    _storage.setItem('pharmalyx_auth_token', token);
    _storage.setItem('pharmalyx_user', jsonEncode(user));
    _sessionExpired = false;
    _isInitialized = true;
    notifyListeners();
  }

  Future<bool> login(String username, String password) async {
    _isAuthenticating = true;
    _authError = null;
    notifyListeners();

    try {
      final res = await _apiService.login(
        username: username,
        password: password,
      );
      if (res['token'] != null) {
        _authToken = res['token'] as String;
        _currentUser = res['user'] as Map<String, dynamic>?;
        if (_currentUser != null && _currentUser!['username'] != null) {
          _userName = _currentUser!['username'] as String;
        } else {
          _userName = username;
        }
        _storage.setItem('pharmalyx_auth_token', _authToken!);
        if (_currentUser != null) {
          _storage.setItem('pharmalyx_user', jsonEncode(_currentUser));
        }
        _sessionExpired = false;
        _isInitialized = true;
        _isAuthenticating = false;
        notifyListeners();
        return true;
      } else {
        _authToken = null;
        _currentUser = null;
        _authError = (res['error'] as String?) ?? 'Authentication failed';
        _isAuthenticating = false;
        _isInitialized = true;
        notifyListeners();
        return false;
      }
    } catch (e) {
      _authToken = null;
      _currentUser = null;
      _authError = e.toString().replaceFirst('Exception: ', '');
      _isAuthenticating = false;
      _isInitialized = true;
      notifyListeners();
      return false;
    }
  }

  Future<bool> register({
    required String username,
    required String password,
    String? email,
  }) async {
    _isAuthenticating = true;
    _authError = null;
    notifyListeners();

    try {
      final res = await _apiService.register(
        username: username,
        password: password,
        email: email,
      );
      if (res['token'] != null) {
        _authToken = res['token'] as String;
        _currentUser = res['user'] as Map<String, dynamic>?;
        if (_currentUser != null && _currentUser!['username'] != null) {
          _userName = _currentUser!['username'] as String;
        } else {
          _userName = username;
        }
        _storage.setItem('pharmalyx_auth_token', _authToken!);
        if (_currentUser != null) {
          _storage.setItem('pharmalyx_user', jsonEncode(_currentUser));
        }
        _sessionExpired = false;
        _isInitialized = true;
        _isAuthenticating = false;
        notifyListeners();
        return true;
      } else {
        _authError = (res['error'] as String?) ?? 'Registration failed';
        _isAuthenticating = false;
        _isInitialized = true;
        notifyListeners();
        return false;
      }
    } catch (e) {
      _authError = e.toString().replaceFirst('Exception: ', '');
      _isAuthenticating = false;
      _isInitialized = true;
      notifyListeners();
      return false;
    }
  }

  Future<void> logout() async {
    try {
      await _apiService.logout();
    } catch (e) {
      debugPrint("Logout error: $e");
    } finally {
      _authToken = null;
      _currentUser = null;
      _sessionExpired = false;
      _apiService.setAuthToken(null);
      _storage.removeItem('pharmalyx_auth_token');
      _storage.removeItem('pharmalyx_user');
      _storage.removeItem('pharmalyx_active_session_id');
      _storage.removeItem('pharmalyx_pending_redirect');
      notifyListeners();
    }
  }

  void setApiKey(String key) {
    _apiKey = key;
    notifyListeners();
  }

  void setUserName(String name) {
    _userName = name;
    notifyListeners();
  }

  void setTabIndex(int index) {
    _selectedTabIndex = index;
    notifyListeners();
  }

  void setModelId(String id) {
    _modelId = id;
    notifyListeners();
  }

  void setVerbosity(String val) {
    _verbosity = val;
    notifyListeners();
  }

  void setTemporalPreference(String val) {
    _temporalPreference = val;
    notifyListeners();
  }

  void setStudyTypePreference(List<String> val) {
    _studyTypePreference = val;
    notifyListeners();
  }

  void setEmailNotifications(bool val) {
    _emailNotifications = val;
    notifyListeners();
  }

  void setPushNotifications(bool val) {
    _pushNotifications = val;
    notifyListeners();
  }

  void setDailyDigest(bool val) {
    _dailyDigest = val;
    notifyListeners();
  }

  void setSourceFDA(bool val) {
    _sourceFDA = val;
    notifyListeners();
  }

  void setSourceEMA(bool val) {
    _sourceEMA = val;
    notifyListeners();
  }

  void setSourcePubMed(bool val) {
    _sourcePubMed = val;
    notifyListeners();
  }

  void setSourceClinicalTrials(bool val) {
    _sourceClinicalTrials = val;
    notifyListeners();
  }

  // ============================================================================
  // PERSISTENT HISTORY & SESSION RETRIEVAL
  // ============================================================================

  /// Fetch persistent research sessions from SQLite database
  Future<void> fetchHistory() async {
    _isLoadingHistory = true;
    notifyListeners();

    try {
      final sessions = await _apiService.listSessions(limit: 50);
      _history.clear();

      for (var s in sessions) {
        PharmalyxQueryResponse? resp;
        final rawPayload = s['latest_payload'];
        if (rawPayload != null) {
          try {
            resp = PharmalyxQueryResponse.fromJson(rawPayload);
          } catch (e) {
            debugPrint("Failed to parse response payload for session ${s['session_id']}: $e");
          }
        }

        DateTime dt;
        try {
          dt = DateTime.parse(s['updated_at'] ?? s['created_at']);
        } catch (_) {
          dt = DateTime.now();
        }

        String mol = s['primary_molecule']?.toString() ?? 'Unspecified Molecule';
        if (mol == 'Unspecified Molecule' && resp != null && resp.primaryMolecule.isNotEmpty && resp.primaryMolecule != 'Unspecified Molecule') {
          mol = resp.primaryMolecule;
        }

        String summaryText = s['summary']?.toString() ?? '';
        if (summaryText.isEmpty && resp != null) {
          summaryText = resp.mainSummary.isNotEmpty ? resp.mainSummary : resp.responseText;
        }

        _history.add({
          "session_id": s['session_id']?.toString() ?? '',
          "query": s['title']?.toString() ?? 'Research Investigation',
          "summary": summaryText,
          "molecule": mol,
          "evidence_count": resp?.evidenceCards.length ?? 0,
          "contradictions_count": resp?.contradictionAlerts.length ?? 0,
          "strength": resp?.evidenceStrength ?? 'Moderate',
          "timestamp": dt,
          "response": resp,
          "results": resp != null ? {"synthesis": resp.mainSummary} : null,
        });
      }
    } catch (e) {
      debugPrint("Failed to fetch history: $e");
    } finally {
      _isLoadingHistory = false;
      notifyListeners();
    }
  }

  /// Open a previous research session from history
  Future<PharmalyxQueryResponse?> openSession(String sessionId) async {
    if (sessionId.trim().isEmpty) return null;
    try {
      final detail = await _apiService.getSession(sessionId.trim());
      if (detail != null) {
        _currentSessionId = sessionId.trim();
        _lastActiveSessionId = sessionId.trim();
        _storage.setItem('pharmalyx_active_session_id', sessionId.trim());
        _researchChatMessages.clear();

        // Restore conversation messages
        final msgs = detail['conversation_history'] as List? ?? [];
        for (var m in msgs) {
          if (m is Map) {
            _researchChatMessages.add(ResearchChatMessage(
              role: m['role']?.toString() ?? 'user',
              content: m['content']?.toString() ?? '',
            ));
          }
        }

        // Restore latest investigation result
        if (detail['latest_result'] != null && detail['latest_result']['response_payload'] != null) {
          final payload = detail['latest_result']['response_payload'];
          try {
            _latestResearchResponse = PharmalyxQueryResponse.fromJson(payload);
            notifyListeners();
            return _latestResearchResponse;
          } catch (e) {
            debugPrint("Failed to parse latest_result in openSession: $e");
          }
        }

        // Fallback: Fetch from session investigations endpoint
        final investigations = await _apiService.getSessionInvestigations(sessionId.trim());
        if (investigations.isNotEmpty && investigations.first['response_payload'] != null) {
          final payload = investigations.first['response_payload'];
          try {
            _latestResearchResponse = PharmalyxQueryResponse.fromJson(payload);
            notifyListeners();
            return _latestResearchResponse;
          } catch (e) {
            debugPrint("Failed to parse investigation fallback payload: $e");
          }
        }
      }
    } catch (e) {
      debugPrint("Failed to open session $sessionId: $e");
    }
    return null;
  }

  /// Delete a session from SQLite database and local state
  Future<void> deleteSession(String sessionId) async {
    try {
      await _apiService.deleteSession(sessionId);
      _history.removeWhere((item) => item['session_id'] == sessionId);
      if (_currentSessionId == sessionId) {
        clearResearchChat();
      } else if (_lastActiveSessionId == sessionId) {
        _lastActiveSessionId = null;
        _storage.removeItem('pharmalyx_active_session_id');
      }
      notifyListeners();
    } catch (e) {
      debugPrint("Failed to delete session: $e");
    }
  }

  // ============================================================================
  // PHARMALYX BACKEND PIPELINE EXECUTION
  // ============================================================================

  /// Execute a natural language research query through the Pharmalyx 6-agent backend
  Future<void> submitResearchQuery(String rawQuery) async {
    if (rawQuery.trim().isEmpty) return;

    _isResearching = true;
    _researchError = null;

    // Add user message to chat
    _researchChatMessages.add(ResearchChatMessage(role: 'user', content: rawQuery));
    notifyListeners();

    try {
      // Build conversation history payload
      final historyPayload = _researchChatMessages
          .map((msg) => {'role': msg.role, 'content': msg.content})
          .toList();

      final response = await _apiService.submitQuery(
        rawQuery: rawQuery,
        sessionId: _currentSessionId.isNotEmpty ? _currentSessionId : null,
        conversationHistory: historyPayload,
        userPreferences: userPreferencesPayload,
      );

      _latestResearchResponse = response;
      _currentSessionId = response.sessionId;
      _lastActiveSessionId = response.sessionId;
      _storage.setItem('pharmalyx_active_session_id', response.sessionId);

      // Add assistant response to chat
      _researchChatMessages.add(ResearchChatMessage(
        role: 'assistant',
        content: response.responseText,
        response: response,
      ));

      _isResearching = false;
      notifyListeners();

      // Update history asynchronously
      fetchHistory();

    } catch (e) {
      debugPrint("Research query error: $e");
      _researchError = e.toString().replaceAll('Exception: ', '');
      _researchChatMessages.add(ResearchChatMessage(
        role: 'assistant',
        content: "⚠️ Research pipeline encountered an error: $_researchError",
      ));
    } finally {
      _isResearching = false;
      notifyListeners();
    }
  }

  void clearResearchChat() {
    _researchChatMessages.clear();
    _latestResearchResponse = null;
    _currentSessionId = '';
    _lastActiveSessionId = null;
    _storage.removeItem('pharmalyx_active_session_id');
    _researchError = null;
    notifyListeners();
  }

  // ============================================================================
  // LEGACY PHARMALYX AGENT PIPELINE
  // ============================================================================

  void startInvestigation({
    required String query,
    required Map<String, dynamic> context,
    required List<String> selectedAgents,
  }) {
    _currentQuery = query;
    _investigationContext = context;
    _selectedAgentIds = selectedAgents;
    _agentStatuses.clear();
    _agentResults.clear();
    _isAnalyzing = true;
    notifyListeners();

    _executeAgents();
  }

  Future<void> _executeAgents() async {
    try {
      for (var agentId in _selectedAgentIds) {
        _agentStatuses[agentId] = 'pending';
      }
      notifyListeners();

      final service = GeminiService();

      for (var agentId in _selectedAgentIds) {
        if (agentId == 'report_generator') continue;
        await _runSingleAgent(agentId, service);
      }

      if (_selectedAgentIds.contains('report_generator')) {
        await _runSingleAgent('report_generator', service);
      }

      addToHistory({
        "query": _currentQuery,
        "results": _agentResults,
        "timestamp": DateTime.now(),
      });
    } catch (e) {
      debugPrint("Investigation execution failed: $e");
    } finally {
      _isAnalyzing = false;
      notifyListeners();
    }
  }

  Future<void> _runSingleAgent(String agentId, GeminiService service) async {
    _agentStatuses[agentId] = 'running';
    notifyListeners();

    try {
      final agentConfig = Agents.allAgents.firstWhere((a) => a.id == agentId);
      String prompt = "User Query: $_currentQuery\nContext: $_investigationContext\n";

      if (agentId == 'report_generator') {
        prompt += "\nPRIOR AGENT FINDINGS:\n${jsonEncode(_agentResults)}";
      }

      final result = await service.queryAgent(
        systemPrompt: agentConfig.systemPrompt,
        userQuery: prompt,
      );

      _agentResults[agentId] = result;
      _agentStatuses[agentId] = 'completed';
    } catch (e) {
      debugPrint("Agent $agentId failed: $e");
      _agentStatuses[agentId] = 'error';
    }
    notifyListeners();
  }

  void addToHistory(Map<String, dynamic> item) {
    _history.insert(0, item);
    notifyListeners();
  }

  Future<void> clearHistory() async {
    for (var item in List.from(_history)) {
      if (item['session_id'] != null) {
        await _apiService.deleteSession(item['session_id']);
      }
    }
    _history.clear();
    notifyListeners();
  }
}
