import 'package:latlong2/latlong.dart';

class AccidentZone {
  final int id;
  final int clusterId;
  final double centroidLat;
  final double centroidLon;
  final double radiusMeters;
  final String riskScore;
  final int accidentCount;
  final double areaSqKm;
  final double density;
  final List<LatLng> polygon;

  AccidentZone({
    required this.id,
    required this.clusterId,
    required this.centroidLat,
    required this.centroidLon,
    required this.radiusMeters,
    required this.riskScore,
    required this.accidentCount,
    required this.areaSqKm,
    required this.density,
    required this.polygon,
  });

  LatLng get center => LatLng(centroidLat, centroidLon);

  factory AccidentZone.fromJson(Map<String, dynamic> json) {
    final poly = json['polygon'] as List<dynamic>? ?? [];
    final pts = poly
        .map((p) {
          final e = p as List<dynamic>;
          return LatLng(
            (e[0] as num).toDouble(),
            (e[1] as num).toDouble(),
          );
        })
        .toList();
    return AccidentZone(
      id: json['id'] as int,
      clusterId: json['cluster_id'] as int,
      centroidLat: (json['centroid_lat'] as num).toDouble(),
      centroidLon: (json['centroid_lon'] as num).toDouble(),
      radiusMeters: (json['radius_meters'] as num).toDouble(),
      riskScore: json['risk_score']?.toString() ?? 'MEDIUM',
      accidentCount: json['accident_count'] as int,
      areaSqKm: (json['area_sq_km'] as num).toDouble(),
      density: (json['density'] as num).toDouble(),
      polygon: pts,
    );
  }
}
