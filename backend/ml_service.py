"""
ML pipeline: data.csv -> preprocess -> DBSCAN -> octagon zones -> risk levels.
Clustering uses latitude/longitude only. Zones stored in MySQL.
"""
from __future__ import annotations

import json
import math
import os
from typing import Any, List, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sqlalchemy.orm import Session

import models

R_EARTH_M = 6371000.0
OCTAGON_DEGREES = (0, 45, 90, 135, 180, 225, 270, 315)
MAX_CLUSTER_SAMPLE = 120_000
CSV_CHUNK_ROWS = 50_000


def haversine_m_vec(
    lat0: float, lon0: float, lats: np.ndarray, lons: np.ndarray
) -> np.ndarray:
    """Vectorized haversine distances in meters."""
    lat0_r = np.radians(lat0)
    lon0_r = np.radians(lon0)
    lat_r = np.radians(lats)
    lon_r = np.radians(lons)
    dlat = lat_r - lat0_r
    dlon = lon_r - lon0_r
    a = np.sin(dlat / 2) ** 2 + np.cos(lat0_r) * np.cos(lat_r) * np.sin(dlon / 2) ** 2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    return R_EARTH_M * c


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlamb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlamb / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R_EARTH_M * c


def octagon_polygon_lat_lon(
    centroid_lat: float, centroid_lon: float, radius_m: float
) -> List[List[float]]:
    """
    Eight vertices at bearings 0°,45°,…315° from North (0=N, 90=E).
    """
    lat_rad = math.radians(centroid_lat)
    m_per_deg_lat = 111320.0
    m_per_deg_lon = 111320.0 * math.cos(lat_rad)
    pts: List[List[float]] = []
    for deg in OCTAGON_DEGREES:
        br = math.radians(deg)
        north = radius_m * math.cos(br)
        east = radius_m * math.sin(br)
        dlat = north / m_per_deg_lat
        dlon = east / m_per_deg_lon
        pts.append([centroid_lat + dlat, centroid_lon + dlon])
    return pts


def point_in_octagon(lat: float, lon: float, ring: List[List[float]]) -> bool:
    """Ray casting; ring is [[lat, lon], ...] closed or open."""
    if len(ring) < 3:
        return False
    x, y = lon, lat
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        yi, xi = ring[i][0], ring[i][1]
        yj, xj = ring[j][0], ring[j][1]
        denom = (yj - yi) if (yj - yi) != 0 else 1e-15
        intersect = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / denom + xi
        )
        if intersect:
            inside = not inside
        j = i
    return inside


def polygon_area_sq_km(lat0: float, ring: List[List[float]]) -> float:
    """Shoelace area in local meters (small polygon)."""
    if len(ring) < 3:
        return 1e-6
    xs = []
    ys = []
    for lat, lon in ring:
        y = (lat - lat0) * 111320.0
        x = (lon - ring[0][1]) * 111320.0 * math.cos(math.radians(lat0))
        xs.append(x)
        ys.append(y)
    area_m2 = 0.0
    n = len(xs)
    for i in range(n):
        j = (i + 1) % n
        area_m2 += xs[i] * ys[j] - xs[j] * ys[i]
    area_m2 = abs(area_m2) / 2.0
    return max(area_m2 / 1_000_000.0, 1e-9)


def _resolve_csv_path() -> str:
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "data.csv")


def load_and_clean_dataframe(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path, low_memory=False)
    cols = {c.lower().strip(): c for c in df.columns}

    def pick(*names: str) -> str | None:
        for n in names:
            if n in cols:
                return cols[n]
        return None

    lat_c = pick("latitude", "lat")
    lon_c = pick("longitude", "lon", "lng")
    sev_c = pick("severity", "severity of the accident")

    if not lat_c or not lon_c or not sev_c:
        raise ValueError(
            "CSV must contain Latitude, Longitude, and severity columns "
            "(found columns: %s)" % list(df.columns)[:20]
        )

    out = pd.DataFrame(
        {
            "latitude": pd.to_numeric(df[lat_c], errors="coerce"),
            "longitude": pd.to_numeric(df[lon_c], errors="coerce"),
            "severity": df[sev_c].astype(str).str.strip(),
        }
    )

    date_c = pick("date", "accident_date")
    time_c = pick("time", "accident_time")
    if date_c:
        out["accident_date"] = pd.to_datetime(df[date_c], errors="coerce").dt.date
    else:
        out["accident_date"] = pd.NaT
    if time_c:
        tt = pd.to_datetime(df[time_c], errors="coerce")
        out["accident_time"] = tt.dt.time
    else:
        out["accident_time"] = pd.NaT

    out = out.dropna(subset=["latitude", "longitude"])
    out = out[
        (out["latitude"].between(-90, 90)) & (out["longitude"].between(-180, 180))
    ]
    out = out[out["severity"].str.len() > 0]
    return out.reset_index(drop=True)


def import_csv_to_db(db: Session, csv_path: str | None = None) -> int:
    path = csv_path or _resolve_csv_path()
    if not os.path.isfile(path):
        raise FileNotFoundError(f"data.csv not found at {path}")

    db.query(models.AccidentRecord).filter(
        models.AccidentRecord.source == "csv"
    ).delete()
    db.commit()

    total = 0
    for chunk in pd.read_csv(path, chunksize=CSV_CHUNK_ROWS, low_memory=False):
        cols = {c.lower().strip(): c for c in chunk.columns}
        lat_c = cols.get("latitude") or cols.get("lat")
        lon_c = cols.get("longitude") or cols.get("lon") or cols.get("lng")
        sev_c = cols.get("severity") or cols.get("severity of the accident")
        if not lat_c or not lon_c or not sev_c:
            continue
        sub = pd.DataFrame(
            {
                "latitude": pd.to_numeric(chunk[lat_c], errors="coerce"),
                "longitude": pd.to_numeric(chunk[lon_c], errors="coerce"),
                "severity": chunk[sev_c].astype(str).str.strip(),
            }
        )
        date_c = cols.get("date") or cols.get("accident_date")
        time_c = cols.get("time") or cols.get("accident_time")
        if date_c:
            sub["accident_date"] = pd.to_datetime(
                chunk[date_c], errors="coerce"
            ).dt.date
        else:
            sub["accident_date"] = None
        if time_c:
            tt = pd.to_datetime(chunk[time_c], errors="coerce")
            sub["accident_time"] = tt.dt.time
        else:
            sub["accident_time"] = None

        sub = sub.dropna(subset=["latitude", "longitude"])
        sub = sub[
            (sub["latitude"].between(-90, 90))
            & (sub["longitude"].between(-180, 180))
        ]
        sub = sub[sub["severity"].str.len() > 0]

        def _d(v):
            if v is None or (isinstance(v, float) and np.isnan(v)):
                return None
            try:
                if pd.isna(v):
                    return None
            except TypeError:
                pass
            return v

        rows = []
        for _, r in sub.iterrows():
            ad = _d(r.get("accident_date"))
            at = _d(r.get("accident_time"))
            ar = models.AccidentRecord(
                latitude=float(r["latitude"]),
                longitude=float(r["longitude"]),
                severity=str(r["severity"])[:120],
                accident_date=ad,
                accident_time=at,
                source="csv",
            )
            rows.append(ar)
        if rows:
            db.bulk_save_objects(rows)
            db.commit()
            total += len(rows)
    return total


def run_dbscan_zones(db: Session) -> dict[str, Any]:
    """Rebuild zone + risk_score from accident_record (source=csv)."""
    db.query(models.RiskScore).delete()
    db.query(models.Zone).delete()
    db.commit()

    q = (
        db.query(models.AccidentRecord)
        .all()
    )
    if len(q) < 3:
        return {"zones_created": 0, "message": "Not enough CSV accident points"}

    all_lats = np.array([r.latitude for r in q], dtype=np.float64)
    all_lons = np.array([r.longitude for r in q], dtype=np.float64)
    n = len(all_lats)
    lats = all_lats
    lons = all_lons
    idx = np.arange(n)
    if n > MAX_CLUSTER_SAMPLE:
        rng = np.random.default_rng(42)
        idx = rng.choice(n, size=MAX_CLUSTER_SAMPLE, replace=False)
        lats = all_lats[idx]
        lons = all_lons[idx]

    coords = np.radians(np.column_stack([lats, lons]))
    eps_rad = (350.0 / R_EARTH_M)
    dbscan = DBSCAN(
        eps=eps_rad,
        min_samples=8,
        algorithm="ball_tree",
        metric="haversine",
    )
    labels = dbscan.fit_predict(coords)

    unique = [c for c in np.unique(labels) if c != -1]
    densities: List[float] = []
    zone_payloads: List[dict[str, Any]] = []

    for cluster_id in unique:
        mask = labels == cluster_id
        clats = lats[mask]
        clons = lons[mask]
        c_lat = float(np.mean(clats))
        c_lon = float(np.mean(clons))
        max_d = 0.0
        for i in range(len(clats)):
            d = haversine_m(c_lat, c_lon, clats[i], clons[i])
            if d > max_d:
                max_d = d
        radius_m = max(max_d + 40.0, 120.0)
        ring = octagon_polygon_lat_lon(c_lat, c_lon, radius_m)
        area_km2 = polygon_area_sq_km(c_lat, ring)
        dists = haversine_m_vec(c_lat, c_lon, all_lats, all_lons)
        full_count = int(np.sum(dists <= radius_m))
        density = full_count / area_km2
        densities.append(density)
        zone_payloads.append(
            {
                "cluster_id": int(cluster_id),
                "centroid_lat": c_lat,
                "centroid_lon": c_lon,
                "radius_meters": radius_m,
                "polygon_json": json.dumps(ring),
                "accident_count": full_count,
                "area_sq_km": area_km2,
                "density": density,
            }
        )

    if not zone_payloads:
        return {"zones_created": 0, "message": "DBSCAN found no clusters (noise only)"}

    d_arr = np.array(densities)
    q25, q50, q75 = np.percentile(d_arr, [25, 50, 75])

    def level(d: float) -> str:
        if d <= q25:
            return "LOW"
        if d <= q50:
            return "MEDIUM"
        if d <= q75:
            return "HIGH"
        return "VERY_HIGH"

    created = 0
    for z in zone_payloads:
        dens = z.pop("density")
        zone = models.Zone(
            cluster_id=z["cluster_id"],
            centroid_lat=z["centroid_lat"],
            centroid_lon=z["centroid_lon"],
            radius_meters=z["radius_meters"],
            polygon_json=z["polygon_json"],
            accident_count=z["accident_count"],
            area_sq_km=z["area_sq_km"],
        )
        db.add(zone)
        db.flush()
        rs = models.RiskScore(
            zone_id=zone.id,
            risk_score=level(dens),
            density=float(dens),
        )
        db.add(rs)
        created += 1
    db.commit()
    return {"zones_created": created, "message": "OK"}


def full_pipeline(db: Session, csv_path: str | None = None) -> dict[str, Any]:
    imported = import_csv_to_db(db, csv_path)
    zones = run_dbscan_zones(db)
    zones["csv_rows_imported"] = imported
    return zones
