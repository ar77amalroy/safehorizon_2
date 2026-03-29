import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:flutter_tts/flutter_tts.dart';

import '../models/accident_zone.dart';

/// Ray casting point-in-polygon (same semantics as backend).
bool pointInPolygon(LatLng p, List<LatLng> ring) {
  if (ring.length < 3) return false;
  final x = p.longitude;
  final y = p.latitude;
  var inside = false;
  var j = ring.length - 1;
  for (var i = 0; i < ring.length; i++) {
    final yi = ring[i].latitude;
    final xi = ring[i].longitude;
    final yj = ring[j].latitude;
    final xj = ring[j].longitude;
    final denom = (yj - yi) == 0 ? 1e-15 : (yj - yi);
    final intersect =
        ((yi > y) != (yj > y)) && (x < (xj - xi) * (y - yi) / denom + xi);
    if (intersect) inside = !inside;
    j = i;
  }
  return inside;
}

int _riskOrder(String r) {
  switch (r.toUpperCase()) {
    case 'LOW':
      return 1;
    case 'MEDIUM':
      return 2;
    case 'HIGH':
      return 3;
    case 'VERY_HIGH':
      return 4;
    default:
      return 0;
  }
}

/// Returns worst zone risk at [p], or null if outside all octagons.
String? highestRiskAt(LatLng p, List<AccidentZone> zones) {
  String? best;
  var bestOrd = 0;
  for (final z in zones) {
    if (z.polygon.length >= 3 && pointInPolygon(p, z.polygon)) {
      final o = _riskOrder(z.riskScore);
      if (o > bestOrd) {
        bestOrd = o;
        best = z.riskScore;
      }
    }
  }
  return best;
}

bool shouldAlert(String? risk) {
  if (risk == null) return false;
  final u = risk.toUpperCase();
  return u == 'HIGH' || u == 'VERY_HIGH';
}

final FlutterTts _tts = FlutterTts();

Future<void> speakAlert(String risk) async {
  await _tts.setSpeechRate(0.45);
  await _tts.speak('Caution. You are entering a $risk risk accident zone.');
}

Future<void> showRiskPopup(BuildContext context, String risk) {
  return showDialog<void>(
    context: context,
    barrierDismissible: true,
    builder: (ctx) => AlertDialog(
      title: const Text('Risk alert'),
      content: Text(
        'You entered a $risk risk zone. Drive carefully.',
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(ctx),
          child: const Text('OK'),
        ),
      ],
    ),
  );
}
