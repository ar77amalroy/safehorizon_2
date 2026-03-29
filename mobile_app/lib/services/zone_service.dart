import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

import '../models/accident_zone.dart';
import 'api_service.dart';

class ZoneService {
  static Future<List<AccidentZone>> fetchZones() async {
    try {
      final response = await http.get(Uri.parse('${ApiService.baseUrl}/zones'));
      if (response.statusCode == 200) {
        final List data = json.decode(response.body) as List<dynamic>;
        return data
            .map((e) => AccidentZone.fromJson(e as Map<String, dynamic>))
            .toList();
      }
      debugPrint('Zones HTTP ${response.statusCode}');
    } catch (e) {
      debugPrint('Zone fetch error: $e');
    }
    return [];
  }
}
