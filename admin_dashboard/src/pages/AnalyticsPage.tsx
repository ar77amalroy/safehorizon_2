import { useEffect, useState } from 'react'
import { MapContainer, CircleMarker, TileLayer } from 'react-leaflet'
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { fetchAccidents, fetchZones } from '../api'

const COLORS = ['#2e7d32', '#f9a825', '#ef6c00', '#c62828']

export default function AnalyticsPage() {
  const [pieData, setPieData] = useState<{ name: string; value: number }[]>([])
  const [points, setPoints] = useState<[number, number][]>([])
  const [center, setCenter] = useState<[number, number]>([9.63, 76.61])

  useEffect(() => {
    Promise.all([fetchZones(), fetchAccidents(0, 500)])
      .then(([zones, acc]) => {
        const counts: Record<string, number> = {}
        for (const z of zones) {
          counts[z.risk_score] = (counts[z.risk_score] ?? 0) + 1
        }
        setPieData(
          Object.entries(counts).map(([name, value]) => ({ name, value })),
        )
        const pts: [number, number][] = acc.map((a) => [
          a.latitude,
          a.longitude,
        ])
        setPoints(pts)
        if (pts.length) setCenter(pts[0])
      })
      .catch(() => {})
  }, [])

  return (
    <div>
      <h2 style={{ marginTop: 0, color: '#0d47a1' }}>Analytics</h2>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))',
          gap: '1rem',
        }}
      >
        <div className="panel">
          <h3 style={{ marginTop: 0 }}>Risk distribution (zones)</h3>
          <div style={{ width: '100%', height: 320 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={100}
                  label
                >
                  {pieData.map((_, i) => (
                    <Cell
                      key={i}
                      fill={COLORS[i % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="panel">
          <h3 style={{ marginTop: 0 }}>Accident heat (sample)</h3>
          <p style={{ color: '#546e7a', marginTop: 0 }}>
            Up to 500 accident records as weighted markers (admin sample).
          </p>
          <div className="map-wrap" style={{ height: 360 }}>
            <MapContainer
              center={center}
              zoom={11}
              style={{ height: '100%', width: '100%' }}
            >
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              {points.map((p, i) => (
                <CircleMarker
                  key={i}
                  center={p}
                  radius={8}
                  pathOptions={{
                    color: '#c62828',
                    fillColor: '#ff7043',
                    fillOpacity: 0.35,
                    weight: 1,
                  }}
                />
              ))}
            </MapContainer>
          </div>
        </div>
      </div>
    </div>
  )
}
