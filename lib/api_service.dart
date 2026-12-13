import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiService {
  static const defaultUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');
  static const _urlKey = 'api_url';
  String baseUrl = defaultUrl;
  String? token;
  /// Offline demo: no server is contacted and entries live only in memory.
  bool demo = false;
  final _demoEntries = <Map<String,dynamic>>[];
  Map<String,String> get headers => {'Content-Type':'application/json', if(token != null) 'Authorization':'Bearer $token'};

  /// Accepts "192.168.1.10", "192.168.1.10:8000" or a full http(s) URL.
  static String? normalizeUrl(String input) {
    var text = input.trim();
    if (text.isEmpty || text.contains(' ')) return null;
    final bare = !text.contains('://');
    if (bare) text = 'http://$text';
    var uri = Uri.tryParse(text);
    if (uri == null || uri.host.isEmpty || !['http', 'https'].contains(uri.scheme)) return null;
    // A local IP means the development server; a domain name means a hosted HTTPS one.
    final local = uri.host == 'localhost' || RegExp(r'^\d+\.\d+\.\d+\.\d+$').hasMatch(uri.host);
    if (bare && !uri.hasPort) uri = local ? uri.replace(port: 8000) : uri.replace(scheme: 'https');
    return uri.toString().replaceFirst(RegExp(r'/+$'), '');
  }

  Future<void> loadBaseUrl() async {
    final prefs = await SharedPreferences.getInstance();
    baseUrl = prefs.getString(_urlKey) ?? defaultUrl;
  }

  Future<void> setBaseUrl(String input) async {
    if (input.trim().isEmpty) {
      baseUrl = defaultUrl;
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_urlKey);
      return;
    }
    final url = normalizeUrl(input);
    if (url == null) throw Exception('Enter a valid server address, such as 192.168.1.10:8000.');
    baseUrl = url;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_urlKey, url);
  }

  Future<void> checkHealth() async {
    final data = await request('GET', '/health');
    if (data['service'] != 'neuro-gen-ai-api') throw Exception('That address is not a Neuro-Gen AI server.');
  }

  Map<String,dynamic> _demoRequest(String method, String path, Map<String,dynamic>? body) {
    if (path == '/api/v1/progress' && method == 'GET') {
      return {'items': List<Map<String,dynamic>>.of(_demoEntries)};
    }
    if (path == '/api/v1/progress') {
      _demoEntries.insert(0, {...?body, 'id': _demoEntries.length + 1, 'created_at': DateTime.now().toIso8601String()});
      return {'saved': true};
    }
    if (path == '/api/v1/progress/report') {
      if (_demoEntries.isEmpty) return {'report': 'No personal check-ins have been recorded yet.'};
      final groups = <String,List<int>>{};
      for (final e in _demoEntries) {
        groups.putIfAbsent(e['area'] as String, () => <int>[]).add(e['rating'] as int);
      }
      final lines = ['Demo history contains ${_demoEntries.length} personal check-ins.'];
      groups.forEach((area, values) {
        final average = values.reduce((a, b) => a + b) / values.length;
        lines.add('$area: ${values.length} entries; average self-rating ${average.toStringAsFixed(1)}/5.');
      });
      lines.add('This is a descriptive summary only. It does not diagnose or recommend treatment.');
      return {'report': lines.join('\n')};
    }
    return {'answer': 'Offline demo: the AI assistant needs a server. Please speak with a qualified professional about medical concerns.'};
  }

  Future<Map<String,dynamic>> request(String method, String path, [Map<String,dynamic>? body]) async {
    if (demo) return _demoRequest(method, path, body);
    late http.Response response;
    try {
      final uri = Uri.parse('$baseUrl$path');
      response = method == 'GET'
        ? await http.get(uri, headers: headers).timeout(const Duration(seconds:90))
        : await http.post(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds:90));
    } catch (_) {
      if (baseUrl == defaultUrl) throw Exception('No server is set up yet. To try the app on this phone, use "Try offline demo" below.');
      throw Exception('Cannot reach the server at $baseUrl. Check the address and Wi-Fi.');
    }
    var data = <String,dynamic>{};
    try {
      if (response.body.isNotEmpty) data = jsonDecode(response.body) as Map<String,dynamic>;
    } catch (_) { throw Exception('Unexpected reply from server (HTTP ${response.statusCode}).'); }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = data['detail'];
      // FastAPI validation errors arrive as a list of {loc, msg}.
      final message = detail is List
        ? detail.map((e) => '${(e['loc'] as List).last}: ${e['msg']}').join('\n')
        : detail?.toString();
      throw Exception(message ?? 'Request failed.');
    }
    return data;
  }
  /// Uses the ID built into the APK, otherwise asks the server for it.
  Future<String?> googleWebClientId() async {
    const built = String.fromEnvironment('GOOGLE_WEB_CLIENT_ID');
    if (built.isNotEmpty) return built;
    if (baseUrl == defaultUrl) return null;
    final id = (await request('GET', '/api/v1/auth/config'))['google_client_id']?.toString() ?? '';
    return id.isEmpty ? null : id;
  }

  /// With no server configured, Google sign-in only unlocks the on-phone journal.
  Future<void> signInWithGoogle(String? idToken) async {
    if (baseUrl == defaultUrl) {
      demo = true;
      return;
    }
    if (idToken == null) throw Exception('This build has no Google web client ID, so the server cannot verify the sign-in.');
    final d=await request('POST','/api/v1/auth/google',{'id_token':idToken});
    token=d['access_token'];
  }
  Future<bool> register(String email,String password,String displayName) async {
    final d=await request('POST','/api/v1/auth/register',{'email':email,'password':password,'display_name':displayName});
    if (d['verification_required'] == true) return false;
    token=d['access_token'];
    return true;
  }
  Future<void> requestEmailVerification(String email) async {
    await request('POST','/api/v1/auth/verify-email/request',{'email':email});
  }
  Future<void> requestPasswordReset(String email) async {
    await request('POST','/api/v1/auth/password-reset/request',{'email':email});
  }
  Future<void> login(String email,String password) async {
    final d=await request('POST','/api/v1/auth/login',{'email':email,'password':password});
    token=d['access_token'];
  }
  Future<List<Map<String,dynamic>>> progress() async => ((await request('GET','/api/v1/progress'))['items'] as List).cast<Map<String,dynamic>>();
  Future<void> addProgress(String area,int rating,String note) async { await request('POST','/api/v1/progress',{'area':area,'rating':rating,'note':note}); }
  Future<String> report() async => (await request('GET','/api/v1/progress/report'))['report'].toString();
  Future<String> chat(String message) async => (await request('POST','/api/v1/assistant/chat',{'message':message}))['answer'].toString();

  final _demoGameSessions = <Map<String,dynamic>>[];

  Future<Map<String,dynamic>> nextGameTask() async {
    if (demo) return {'game_id':'memory','title':'Memory sequence','reason':'Try a short baseline activity. This offline suggestion is not a clinical recommendation.'};
    return await request('GET','/api/v1/games/agent/task');
  }

  Future<Map<String,dynamic>> gameDifficulty(String gameId) async {
    if (demo) return {'game_id':gameId, 'difficulty':2, 'label':'Gentle', 'basis':'offline_default'};
    return await request('GET','/api/v1/games/difficulty?game_id=$gameId');
  }

  Future<List<Map<String,dynamic>>> gameSessions() async {
    if (demo) return List<Map<String,dynamic>>.of(_demoGameSessions);
    return ((await request('GET','/api/v1/games/sessions'))['items'] as List).cast<Map<String,dynamic>>();
  }

  Future<void> saveGameSession({
    required String gameId,
    required int score,
    required int correct,
    required int attempts,
    required int durationSeconds,
    Map<String,dynamic> details = const {},
  }) async {
    final payload = {
      'game_id': gameId, 'score': score, 'correct': correct,
      'attempts': attempts, 'duration_seconds': durationSeconds,
      'details': details,
    };
    if (demo) {
      _demoGameSessions.insert(0, {
        ...payload, 'game_title': gameId, 'id': _demoGameSessions.length + 1,
        'created_at': DateTime.now().toIso8601String(),
      });
      return;
    }
    await request('POST','/api/v1/games/sessions',payload);
  }

}
