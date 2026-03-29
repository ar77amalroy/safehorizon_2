import 'dart:math';
import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:flutter_tts/flutter_tts.dart';

import '../models/accident_zone.dart';
import 'risk_alert_service.dart';
import 'zone_service.dart';

/// Proximity checks for navigation using octagonal zones from the API.
class SafetyService {
  List<AccidentZone> activeZones = [];
  final FlutterTts _tts = FlutterTts();

  int? _lastAlertedInsideZoneId;
  int? _lastAlertedApproachZoneId;

  DateTime? _lastMathCheck;

  Function(String title, String message, Color color)? onAlertPopup;
  void Function()? onHotspotUpdateLegacy;

  SafetyService() {
    _initTTS();
  }

  void _initTTS() async {
    await _tts.setLanguage('en-US');
    await _tts.setSpeechRate(0.5);
    await _tts.setPitch(1.0);
  }

  Future<void> fetchDangerZones() async {
    try {
      activeZones = await ZoneService.fetchZones();
    } catch (e) {
      debugPrint('Failed to sync zones: $e');
    }
  }

  double _calculateDistance(
    double lat1,
    double lon1,
    double lat2,
    double lon2,
  ) {
    const r = 6371000.0;
    final dLat = _toRadians(lat2 - lat1);
    final dLon = _toRadians(lon2 - lon1);
    final a = sin(dLat / 2) * sin(dLat / 2) +
        cos(_toRadians(lat1)) *
            cos(_toRadians(lat2)) *
            sin(dLon / 2) *
            sin(dLon / 2);
    final c = 2 * atan2(sqrt(a), sqrt(1 - a));
    return r * c;
  }

  double _toRadians(double degree) => degree * pi / 180;

  double _calculateBearing(LatLng start, LatLng end) {
    final dLon = _toRadians(end.longitude - start.longitude);
    final y = sin(dLon) * cos(_toRadians(end.latitude));
    final x = cos(_toRadians(start.latitude)) * sin(_toRadians(end.latitude)) -
        sin(_toRadians(start.latitude)) *
            cos(_toRadians(end.latitude)) *
            cos(dLon);
    final bearing = atan2(y, x);
    return (bearing * 180 / pi + 360) % 360;
  }

  void checkProximity({
    required LatLng markerPosition,
    required double markerHeading,
    required double currentSpeedMetersPerSec,
  }) {
    if (_lastMathCheck != null &&
        DateTime.now().difference(_lastMathCheck!).inMilliseconds < 1000) {
      return;
    }
    _lastMathCheck = DateTime.now();

    if (activeZones.isEmpty) return;

    int? triggeredInsideZoneId;
    int? triggeredApproachZoneId;

    final dynamicWarningDistance = (currentSpeedMetersPerSec * 20).clamp(
      50.0,
      600.0,
    );

    for (final zone in activeZones) {
      if ((markerPosition.latitude - zone.centroidLat).abs() > 0.02 ||
          (markerPosition.longitude - zone.centroidLon).abs() > 0.02) {
        continue;
      }

      final insidePoly = zone.polygon.length >= 3 &&
          pointInPolygon(markerPosition, zone.polygon);

      final distanceToCenter = _calculateDistance(
        markerPosition.latitude,
        markerPosition.longitude,
        zone.centroidLat,
        zone.centroidLon,
      );

      if (insidePoly) {
        triggeredInsideZoneId = zone.id;
        break;
      }
      if (distanceToCenter <= (zone.radiusMeters + dynamicWarningDistance)) {
        final bearingToZone = _calculateBearing(
          markerPosition,
          LatLng(zone.centroidLat, zone.centroidLon),
        );
        var headingDifference = (markerHeading - bearingToZone).abs();
        if (headingDifference > 180) headingDifference = 360 - headingDifference;
        if (headingDifference < 45) {
          triggeredApproachZoneId = zone.id;
        }
      }
    }

    onHotspotUpdateLegacy?.call();

    if (triggeredInsideZoneId != null) {
      _triggerInsideAlert(triggeredInsideZoneId);
      _lastAlertedApproachZoneId = null;
    } else {
      _lastAlertedInsideZoneId = null;
      if (triggeredApproachZoneId != null) {
        _triggerApproachAlert(triggeredApproachZoneId);
      } else {
        _lastAlertedApproachZoneId = null;
      }
    }
  }

  void _triggerApproachAlert(int zoneId) {
    if (_lastAlertedApproachZoneId != zoneId) {
      _tts.speak('Heads up. You are approaching a risk zone.');
      _lastAlertedApproachZoneId = zoneId;
      onAlertPopup?.call(
        'Approaching hazard',
        'You are approaching a mapped accident-risk zone. Stay alert.',
        Colors.orange.shade800,
      );
    }
  }

  void _triggerInsideAlert(int zoneId) {
    if (_lastAlertedInsideZoneId != zoneId) {
      _tts.speak('Caution. You are inside a mapped risk zone.');
      _lastAlertedInsideZoneId = zoneId;
      onAlertPopup?.call(
        'Inside risk zone',
        'Reduce speed and drive carefully.',
        Colors.red.shade900,
      );
    }
  }
}
