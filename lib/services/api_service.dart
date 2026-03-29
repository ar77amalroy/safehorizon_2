import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiService {
  /// Team-friendly: Use 127.0.0.1 (Localhost). 
  /// For physical devices, run: adb reverse tcp:8000 tcp:8000
  static const String baseUrl = String.fromEnvironment(
    'API_BASE',
    defaultValue: 'http://127.0.0.1:8000',
  );

  static const String _tokenKey = 'jwt_token';

  static Future<void> saveToken(String token) async {
    final p = await SharedPreferences.getInstance();
    await p.setString(_tokenKey, token);
  }

  static Future<String?> getToken() async {
    final p = await SharedPreferences.getInstance();
    return p.getString(_tokenKey);
  }

  static Future<void> clearToken() async {
    final p = await SharedPreferences.getInstance();
    await p.remove(_tokenKey);
  }

  static Map<String, String> jsonHeaders([String? token]) {
    final h = <String, String>{'Content-Type': 'application/json'};
    if (token != null) h['Authorization'] = 'Bearer $token';
    return h;
  }

  static Future<Map<String, dynamic>?> register({
    required String name,
    required String email,
    required String password,
    String? phone,
  }) async {
    final response = await http.post(
      Uri.parse('$baseUrl/register'),
      headers: jsonHeaders(),
      body: jsonEncode({
        'name': name,
        'email': email,
        'password': password,
        'phone': phone,
      }),
    );
    if (response.statusCode == 200) {
      final m = jsonDecode(response.body) as Map<String, dynamic>;
      final t = m['access_token'] as String?;
      if (t != null) await saveToken(t);
      return m;
    }
    if (response.statusCode == 409) return {'error': 'exists'};
    return {'error': 'failed', 'detail': response.body};
  }

  static Future<Map<String, dynamic>?> login(
    String email,
    String password,
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl/login'),
      headers: jsonHeaders(),
      body: jsonEncode({'email': email, 'password': password}),
    );
    if (response.statusCode == 200) {
      final m = jsonDecode(response.body) as Map<String, dynamic>;
      final t = m['access_token'] as String?;
      if (t != null) await saveToken(t);
      return m;
    }
    return {'error': 'invalid'};
  }

  static Future<Map<String, dynamic>?> getMe() async {
    final t = await getToken();
    if (t == null) return null;
    final response = await http.get(
      Uri.parse('$baseUrl/me'),
      headers: jsonHeaders(t),
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body) as Map<String, dynamic>;
    }
    return null;
  }

  static Future<bool> uploadProfileImage(String email, File imageFile) async {
    final t = await getToken();
    if (t == null) return false;
    var request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/upload-profile-image'),
    );
    request.headers['Authorization'] = 'Bearer $t';
    request.fields['email'] = email;
    request.files.add(
      await http.MultipartFile.fromPath('image', imageFile.path),
    );
    final response = await request.send();
    return response.statusCode == 200;
  }

  static Future<bool> deleteAccount() async {
    final t = await getToken();
    if (t == null) return false;
    final response = await http.delete(
      Uri.parse('$baseUrl/users/me'),
      headers: jsonHeaders(t),
    );
    return response.statusCode == 200;
  }

  static Future<List<dynamic>> getUserReports() async {
    final t = await getToken();
    if (t == null) return [];
    final response = await http.get(
      Uri.parse('$baseUrl/my-reports'),
      headers: jsonHeaders(t),
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body) as List<dynamic>;
    }
    throw Exception('Failed to load reports');
  }

  /// Multipart report with JWT
  /// Legacy / optional flows (not used by core Safe Horizon v2 API).
  static Future<bool> forgotPassword(String email) async {
    final response = await http.post(
      Uri.parse('$baseUrl/forgot-password'),
      headers: jsonHeaders(),
      body: jsonEncode({'email': email}),
    );
    return response.statusCode == 200;
  }

  static Future<bool> verifyEmail(String email, String code) async {
    final response = await http.post(
      Uri.parse('$baseUrl/verify-email'),
      headers: jsonHeaders(),
      body: jsonEncode({'email': email, 'code': code}),
    );
    return response.statusCode == 200;
  }

  static Future<bool> setPassword(String email, String password) async {
    final response = await http.post(
      Uri.parse('$baseUrl/set-password'),
      headers: jsonHeaders(),
      body: jsonEncode({'email': email, 'password': password}),
    );
    return response.statusCode == 200;
  }

  static Future<bool> verifyResetCode(String email, String code) async {
    final response = await http.post(
      Uri.parse('$baseUrl/verify-reset-code'),
      headers: jsonHeaders(),
      body: jsonEncode({'email': email, 'code': code}),
    );
    return response.statusCode == 200;
  }

  static Future<bool> resetPassword(String email, String password) async {
    final response = await http.post(
      Uri.parse('$baseUrl/reset-password'),
      headers: jsonHeaders(),
      body: jsonEncode({'email': email, 'password': password}),
    );
    return response.statusCode == 200;
  }

  /// Mobile admin preview — prefer the React admin dashboard.
  static Future<List<dynamic>> getPendingReports() async {
    final t = await getToken();
    if (t == null) return [];
    final response = await http.get(
      Uri.parse('$baseUrl/admin/reports'),
      headers: jsonHeaders(t),
    );
    if (response.statusCode == 200) {
      final list = jsonDecode(response.body) as List<dynamic>;
      return list.where((e) {
        final m = e as Map<String, dynamic>;
        return m['status'] == 'pending';
      }).toList();
    }
    return [];
  }

  static Future<bool> approveReport(int reportId) async {
    final t = await getToken();
    if (t == null) return false;
    final response = await http.put(
      Uri.parse('$baseUrl/reports/$reportId/approve'),
      headers: jsonHeaders(t),
    );
    return response.statusCode == 200;
  }

  static Future<bool> rejectReport(int reportId) async {
    final t = await getToken();
    if (t == null) return false;
    final response = await http.put(
      Uri.parse('$baseUrl/reports/$reportId/reject'),
      headers: jsonHeaders(t),
    );
    return response.statusCode == 200;
  }

  static Future<Map<String, dynamic>> submitReport({
    required double latitude,
    required double longitude,
    required String severity,
    String description = '',
    String? accidentDatetime,
    File? image,
  }) async {
    final t = await getToken();
    if (t == null) {
      throw Exception('Not authenticated');
    }
    final uri = Uri.parse('$baseUrl/report');
    final request = http.MultipartRequest('POST', uri);
    request.headers['Authorization'] = 'Bearer $t';
    request.fields['latitude'] = latitude.toString();
    request.fields['longitude'] = longitude.toString();
    request.fields['severity'] = severity;
    request.fields['description'] = description;
    if (accidentDatetime != null) {
      request.fields['accident_datetime'] = accidentDatetime;
    }
    if (image != null) {
      request.files.add(
        await http.MultipartFile.fromPath('image', image.path),
      );
    }
    final streamed = await request.send();
    final body = await streamed.stream.bytesToString();
    if (streamed.statusCode == 200) {
      return jsonDecode(body) as Map<String, dynamic>;
    }
    throw Exception(body);
  }
}
