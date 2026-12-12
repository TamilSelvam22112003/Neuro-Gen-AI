import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  static const baseUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');
  String? token;
  Map<String,String> get headers => {'Content-Type':'application/json', if(token != null) 'Authorization':'Bearer $token'};

  Future<Map<String,dynamic>> request(String method, String path, [Map<String,dynamic>? body]) async {
    final uri = Uri.parse('$baseUrl$path');
    late http.Response response;
    try {
      if (method == 'GET') {
        response = await http.get(uri, headers: headers).timeout(const Duration(seconds:20));
      } else if (method == 'DELETE') {
        response = await http.delete(uri, headers: headers).timeout(const Duration(seconds:30));
      } else {
        response = await http.post(uri, headers: headers, body: jsonEncode(body ?? {})).timeout(const Duration(seconds:30));
      }
    } catch (_) { throw Exception('Cannot reach API server. Check API_URL and network.'); }
    final data = response.body.isEmpty ? <String,dynamic>{} : jsonDecode(response.body) as Map<String,dynamic>;
    if(response.statusCode < 200 || response.statusCode >= 300) throw Exception(data['detail']?.toString() ?? 'Request failed.');
    return data;
  }
  Future<void> register(String email,String password,String displayName) async {
    final d=await request('POST','/api/v1/auth/register',{'email':email,'password':password,'display_name':displayName});
    token=d['access_token'];
  }
  Future<void> login(String email,String password) async {
    final d=await request('POST','/api/v1/auth/login',{'email':email,'password':password});
    token=d['access_token'];
  }
  Future<List<Map<String,dynamic>>> progress() async => ((await request('GET','/api/v1/progress'))['items'] as List).cast<Map<String,dynamic>>();
  Future<void> addProgress(String area,int rating,String note) async { await request('POST','/api/v1/progress',{'area':area,'rating':rating,'note':note}); }
  Future<String> report() async => (await request('GET','/api/v1/progress/report'))['report'].toString();
  Future<String> chat(String message) async => (await request('POST','/api/v1/assistant/chat',{'message':message}))['answer'].toString();
  Future<void> deleteAccount() async {
    await request('DELETE','/api/v1/account');
    token = null;
  }
}
