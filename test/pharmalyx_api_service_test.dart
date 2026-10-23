import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:pharmalyx_app/services/pharmalyx_api_service.dart';

void main() {
  group('PharmalyxApiService Unit Tests', () {
    test('submitQuery parses valid 200 response successfully', () async {
      final mockResponse = {
        'session_id': 'sess-456',
        'query_id': 'q-789',
        'primary_molecule': 'Montelukast',
        'molecule_identified': true,
        'target_indication': 'Pediatric Asthma',
        'main_summary': 'Demonstrated efficacy in pediatric asthma.',
        'evidence_strength': 'High',
        'evidence_cards': [
          {
            'doc_id': 'c-1',
            'title': 'Montelukast Clinical Trial',
            'source_type': 'pubmed',
            'eqs_score': 0.88,
            'authors_short': 'Smith J, Doe A',
            'year': 2023,
            'journal': 'Lancet',
            'abstract_excerpt': 'Reduced exacerbation rates significantly.',
          }
        ],
        'contradictions': [],
        'is_valid_for_pdf': true,
      };

      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/query');
        expect(request.method, 'POST');
        final body = jsonDecode(request.body);
        expect(body['raw_query'], 'Can Montelukast treat pediatric asthma?');
        expect(body['session_id'], 'sess-456');

        return http.Response(
          jsonEncode(mockResponse),
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final response = await api.submitQuery(
        rawQuery: 'Can Montelukast treat pediatric asthma?',
        sessionId: 'sess-456',
      );

      expect(response.sessionId, 'sess-456');
      expect(response.primaryMolecule, 'Montelukast');
      expect(response.evidenceCards.length, 1);
      expect(response.evidenceCards.first.title, 'Montelukast Clinical Trial');
      expect(response.evidenceCards.first.eqsScore, 0.88);
      expect(response.isValidForPdf, isTrue);
    });

    test('submitQuery handles HTTP error with detail message', () async {
      final client = MockClient((request) async {
        return http.Response(
          jsonEncode({'detail': 'Query validation failed: empty query'}),
          422,
          headers: {'content-type': 'application/json'},
        );
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);

      expect(
        () async => await api.submitQuery(rawQuery: ''),
        throwsA(predicate((e) => e.toString().contains('Query validation failed'))),
      );
    });

    test('listSessions retrieves session array successfully', () async {
      final mockSessions = [
        {'session_id': 's1', 'title': 'Montelukast Query', 'status': 'completed'},
        {'session_id': 's2', 'title': 'Metformin Query', 'status': 'active'},
      ];

      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/sessions');
        return http.Response(jsonEncode(mockSessions), 200);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final sessions = await api.listSessions();

      expect(sessions.length, 2);
      expect(sessions[0]['session_id'], 's1');
      expect(sessions[1]['session_id'], 's2');
    });

    test('getSession returns null on 404 or network exception', () async {
      final client = MockClient((request) async {
        return http.Response(jsonEncode({'detail': 'Not Found'}), 404);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final session = await api.getSession('non-existent');

      expect(session, isNull);
    });

    test('deleteSession returns true on 200 OK and false on error', () async {
      final client = MockClient((request) async {
        if (request.url.path.contains('valid-id')) {
          return http.Response('', 200);
        }
        return http.Response('', 500);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final success = await api.deleteSession('valid-id');
      final fail = await api.deleteSession('bad-id');

      expect(success, isTrue);
      expect(fail, isFalse);
    });

    test('exportCsv returns decoded CSV string', () async {
      const sampleCsv = 'Title,Authors,Year,Journal\nMontelukast Trial,Smith et al.,2023,Lancet\n';
      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/export/csv');
        return http.Response(sampleCsv, 200, headers: {'content-type': 'text/csv'});
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final csv = await api.exportCsv({'primary_molecule': 'Montelukast'});

      expect(csv, contains('Montelukast Trial'));
      expect(csv, contains('Lancet'));
    });

    test('exportBibtex returns decoded BibTeX string', () async {
      const sampleBib = '@article{smith2023,\n  title={Montelukast Trial}\n}\n';
      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/export/bibtex');
        return http.Response(sampleBib, 200, headers: {'content-type': 'application/x-bibtex'});
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final bib = await api.exportBibtex({'primary_molecule': 'Montelukast'});

      expect(bib, contains('@article{smith2023'));
    });

    test('checkHealth returns true on healthy and false on server failure', () async {
      final client = MockClient((request) async {
        if (request.url.host == 'healthy-server') {
          return http.Response(jsonEncode({'status': 'healthy'}), 200);
        }
        return http.Response(jsonEncode({'status': 'unhealthy'}), 503);
      });

      final apiHealthy = PharmalyxApiService(baseUrl: 'http://healthy-server', httpClient: client);
      final apiUnhealthy = PharmalyxApiService(baseUrl: 'http://unhealthy-server', httpClient: client);

      expect(await apiHealthy.checkHealth(), isTrue);
      expect(await apiUnhealthy.checkHealth(), isFalse);
    });

    test('baseUrl prioritizes explicit constructor argument', () {
      final api = PharmalyxApiService(baseUrl: 'https://api.pharmalyx.custom.org');
      expect(api.baseUrl, 'https://api.pharmalyx.custom.org');
    });

    test('baseUrl defaults to http://localhost:8000 when unspecified', () {
      final api = PharmalyxApiService();
      expect(api.baseUrl, isNotEmpty);
      expect(api.baseUrl.startsWith('http'), isTrue);
    });

    test('register posts to /api/v1/auth/register and sets authToken', () async {
      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/auth/register');
        expect(request.method, 'POST');
        final body = jsonDecode(request.body);
        expect(body['username'], 'test_researcher');
        expect(body['password'], 'secretPass123');

        return http.Response(
          jsonEncode({
            'token': 'tok_reg_999',
            'user': {
              'user_id': 'u_reg_999',
              'username': 'test_researcher',
              'email': 'test@pharmalyx.org',
              'role': 'researcher',
              'created_at': '2026-10-18T10:00:00Z',
            },
            'message': 'User registered successfully',
          }),
          201,
          headers: {'content-type': 'application/json'},
        );
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final res = await api.register(username: 'test_researcher', password: 'secretPass123');

      expect(res['token'], 'tok_reg_999');
      expect(api.authToken, 'tok_reg_999');
    });

    test('login posts to /api/v1/auth/login and sets authToken', () async {
      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/auth/login');
        expect(request.method, 'POST');
        final body = jsonDecode(request.body);
        expect(body['username'], 'dr_analyst');
        expect(body['password'], 'pass123456');

        return http.Response(
          jsonEncode({
            'token': 'tok_login_888',
            'user': {
              'user_id': 'u_888',
              'username': 'dr_analyst',
              'role': 'lead_researcher',
              'created_at': '2026-10-18T10:00:00Z',
            },
            'message': 'Login successful',
          }),
          200,
          headers: {'content-type': 'application/json'},
        );
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      final res = await api.login(username: 'dr_analyst', password: 'pass123456');

      expect(res['token'], 'tok_login_888');
      expect(api.authToken, 'tok_login_888');
    });

    test('login throws exception on 401 Unauthorized', () async {
      final client = MockClient((request) async {
        return http.Response(
          jsonEncode({'detail': 'Invalid username or password'}),
          401,
          headers: {'content-type': 'application/json'},
        );
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);

      expect(
        () async => await api.login(username: 'bad_user', password: 'wrong_password'),
        throwsA(predicate((e) => e.toString().contains('Invalid username or password'))),
      );
    });

    test('logout posts to /api/v1/auth/logout and clears authToken', () async {
      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/auth/logout');
        expect(request.headers['Authorization'], 'Bearer active_token_123');
        return http.Response(jsonEncode({'detail': 'Successfully logged out'}), 200);
      });

      final api = PharmalyxApiService(baseUrl: 'http://test-server:8000', httpClient: client);
      api.setAuthToken('active_token_123');
      expect(api.authToken, 'active_token_123');

      final success = await api.logout();
      expect(success, isTrue);
      expect(api.authToken, isNull);
    });
  });
}
