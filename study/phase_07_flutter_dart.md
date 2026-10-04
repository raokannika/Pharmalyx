# PHASE 7 — FLUTTER & DART FRONTEND FUNDAMENTALS

This document breaks down the frontend architecture built with Flutter and Dart, explaining how the backend response is rendered on screen.

---

## 1. Application Entry Point & Provider Setup

### Code Location: `lib/main.dart`

```dart
void main() async {
  try {
    await dotenv.load(fileName: ".env");
  } catch (e) { ... }

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AppState()),
      ],
      child: const PharmalyxApp(),
    ),
  );
}
```

### Key Concepts:
1. `dotenv.load()`: Asynchronously loads `.env` variables (e.g. `BACKEND_URL=http://localhost:8000`) before building UI.
2. `MultiProvider` & `ChangeNotifierProvider`: Wraps the widget tree at the root level, making `AppState` accessible to any child widget in the application.
3. `MaterialApp`: Sets up global app title (`Pharmalyx Intelligence`), routes map (`/home`, `/research`, `/evidence_results`, `/contradiction_detail`, `/report_preview`), and custom theme (`AppTheme.lightTheme`).

---

## 2. State Management with Provider (`AppState`)

### Code Location: `lib/providers/app_state.dart`

`AppState` inherits from `ChangeNotifier`. It acts as the central state store for both chat messages and research pipeline results:

```dart
class AppState with ChangeNotifier {
  final PharmalyxApiService _apiService = PharmalyxApiService();
  bool _isResearching = false;
  PharmalyxQueryResponse? _latestResearchResponse;
  final List<ResearchChatMessage> _researchChatMessages = [];

  Future<void> submitResearchQuery(String rawQuery) async {
    _isResearching = true;
    notifyListeners(); // Causes UI loading spinners to rebuild

    final response = await _apiService.submitQuery(...);
    _latestResearchResponse = response;
    _isResearching = false;
    notifyListeners(); // Causes UI to render fresh QueryResponse data
  }
}
```

### Reactive UI Binding:
In Flutter screens, widgets bind to `AppState` using:
* `context.watch<AppState>()`: Rebuilds the widget whenever `notifyListeners()` is called.
* `context.read<AppState>()`: Reads methods without subscribing to rebuilds (used inside button `onPressed` callbacks).

---

## 3. HTTP Networking Client (`PharmalyxApiService`)

### Code Location: `lib/services/pharmalyx_api_service.dart`

Uses Dart's `http` package to submit asynchronous HTTP POST requests:

```dart
Future<PharmalyxQueryResponse> submitQuery({
  required String rawQuery,
  String? sessionId,
  List<Map<String, String>>? conversationHistory,
}) async {
  final url = Uri.parse('$baseUrl/api/v1/query');
  final response = await http.post(
    url,
    headers: {'Content-Type': 'application/json'},
    body: jsonEncode({
      'raw_query': rawQuery,
      'session_id': sessionId ?? '',
      'conversation_history': conversationHistory ?? [],
    }),
  ).timeout(const Duration(seconds: 90));

  if (response.statusCode == 200) {
    final data = jsonDecode(response.body);
    return PharmalyxQueryResponse.fromJson(data);
  } else {
    throw Exception('Server error ${response.statusCode}');
  }
}
```

---

## 4. Strongly Typed JSON Deserialization (Dart Models)

### Code Location: `lib/models/research_models.dart`

Converts raw JSON dynamic maps returned by FastAPI into strongly typed Dart objects using factory constructors:

```dart
class PharmalyxEvidenceCard {
  final String docId;
  final String title;
  final String authorsShort;
  final double eqsScore;
  final EQSComponents eqsComponents;
  final bool hasContradiction;

  factory PharmalyxEvidenceCard.fromJson(Map<String, dynamic> json) {
    return PharmalyxEvidenceCard(
      docId: json['doc_id'] ?? '',
      title: json['title'] ?? '',
      authorsShort: json['authors_short'] ?? '',
      eqsScore: (json['eqs_score'] as num?)?.toDouble() ?? 0.0,
      eqsComponents: EQSComponents.fromJson(json['eqs_components'] ?? {}),
      hasContradiction: json['has_contradiction'] ?? false,
    );
  }
}
```

---

## 5. Trace: From Backend JSON to Flutter Widget

1. Backend returns JSON string:
   `{"response_text": "### Executive Summary...", "evidence_cards": [{"title": "Montelukast Trial", "eqs_score": 0.8521}]}`
2. `PharmalyxApiService.submitQuery()` parses JSON with `jsonDecode()` into `PharmalyxQueryResponse`.
3. `AppState` stores response and calls `notifyListeners()`.
4. `ResearchChatScreen` reads `appState.latestResearchResponse`.
5. `ListView.builder` renders list of message bubbles.
6. `EvidenceResultsScreen` iterates over `response.evidenceCards`:
   ```dart
   Card(
     child: ListTile(
       title: Text(card.title),
       subtitle: Text('${card.authorsShort} • EQS: ${card.eqsScore.toStringAsFixed(3)}'),
       trailing: card.hasContradiction
           ? Chip(label: Text('⚠ Conflict'), backgroundColor: Colors.amber)
           : null,
     ),
   )
   ```
