import { useEffect, useMemo, useState } from 'react'
import { MapContainer, Polygon, Popup, TileLayer } from 'react-leaflet'
import { fetchZones, type ZoneOut } from '../api'

function colorForRisk(r: string) {
  switch (r) {
    case 'LOW':
      return '#2e7d32'
    case 'MEDIUM':
      return '#f9a825'
    case 'HIGH':
      return '#ef6c00'
    case 'VERY_HIGH':
      return '#c62828'
    default:
      return '#546e7a'
  }
}

export default function ZonesPage() {
  const [zones, setZones] = useState<ZoneOut[]>([])

  useEffect(() => {
    fetchZones().then(setZones).catch(() => setZones([]))
  }, [])

  const center = useMemo(() => {
    if (!zones.length) return [9.63, 76.61] as [number, number]
    const z = zones[0]
    return [z.centroid_lat, z.centroid_lon] as [number, number]
  }, [zones])

  return (
    <div>
      <h2 style={{ marginTop: 0, color: '#0d47a1' }}>Risk zones (octagons)</h2>
      <p style={{ color: '#546e7a' }}>
        Polygons are eight-sided zones produced by the ML pipeline (DBSCAN →
        centroid & radius → octagon vertices).
      </p>
      <div className="map-wrap">
        <MapContainer
          center={center}
          zoom={12}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/">OSM</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {zones.map((z) => {
            const latlngs = z.polygon.map(
              ([lat, lon]) => [lat, lon] as [number, number],
            )
            const fill = colorForRisk(z.risk_score)
            return (
              <Polygon
                key={z.id}
                positions={latlngs}
                pathOptions={{
                  color: fill,
                  fillColor: fill,
                  fillOpacity: 0.35,
                  weight: 2,
                }}
              >
                <Popup>
                  <strong>Zone {z.id}</strong>
                  <br />
                  Risk: {z.risk_score}
                  <br />
                  Accidents: {z.accident_count}
                  <br />
                  Density: {z.density.toFixed(2)} / km²
                </Popup>
              </Polygon>
            )
          })}
        </MapContainer>
      </div>
    </div>
  )
}
