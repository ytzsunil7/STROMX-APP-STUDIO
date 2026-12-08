import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:supabase_flutter/supabase_flutter.dart';

class StromxApi {
  StromxApi._();
  static final StromxApi instance = StromxApi._();

  static const String baseUrl = String.fromEnvironment(
    'STROMX_API_URL',
    defaultValue: 'https://stromx-app-studio.onrender.com',
  );

  String? get _token => Supabase.instance.client.auth.currentSession?.accessToken;

  Map<String, String> get _headers => {
    'Accept': 'application/json',
    'Content-Type': 'application/json',
    if (_token != null) 'Authorization': 'Bearer $_token',
  };

  Future<dynamic> _request(String method, String path, {Object? body, Duration timeout = const Duration(seconds: 35)}) async {
    final uri = Uri.parse('$baseUrl$path');
    late final http.Response response;
    try {
      if (method == 'POST') {
        response = await http.post(uri, headers: _headers, body: jsonEncode(body)).timeout(timeout);
      } else if (method == 'PUT') {
        response = await http.put(uri, headers: _headers, body: jsonEncode(body)).timeout(timeout);
      } else {
        response = await http.get(uri, headers: _headers).timeout(timeout);
      }
    } catch (_) {
      throw Exception('Network connection failed. Check your internet and try again.');
    }
    final dynamic data = response.body.isEmpty ? null : jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final message = data is Map ? (data['detail'] ?? data['message']) : null;
      throw Exception(message?.toString() ?? 'Server error: HTTP ${response.statusCode}');
    }
    return data;
  }

  Future<List<dynamic>> projects() async =>
      (await _request('GET', '/api/projects') as List<dynamic>);

  Future<List<dynamic>> templates() async =>
      (await _request('GET', '/api/templates') as List<dynamic>);

  Future<Map<String, dynamic>> createProject({
    required String name,
    required String template,
    required String language,
  }) async => Map<String, dynamic>.from(await _request('POST', '/api/projects', body: {
    'name': name, 'template': template, 'language': language,
  }));

  Future<Map<String, dynamic>> project(String id) async =>
      Map<String, dynamic>.from(await _request('GET', '/api/projects/$id'));

  Future<void> saveFile(String id, String path, String content) async {
    await _request('PUT', '/api/projects/$id/file', body: {'path': path, 'content': content});
  }

  Future<Map<String, dynamic>> generate(String id, String idea) async =>
      Map<String, dynamic>.from(await _request('POST', '/api/projects/$id/generate', body: {'idea': idea}, timeout: const Duration(seconds: 170)));

  Future<Set<String>> compilerLanguages() async {
    final data = await _request('GET', '/api/compiler/languages');
    final values = (data is Map ? data['languages'] : null) as List<dynamic>? ?? [];
    return values.map((value) => value.toString().toLowerCase()).toSet();
  }

  Future<Map<String, dynamic>> execute(String language, String code, {String stdin = ''}) async =>
      Map<String, dynamic>.from(await _request('POST', '/api/execute', body: {
        'language': language, 'code': code, 'stdin': stdin,
      }));
}
