import { useEffect, useState } from 'react'
import { fetchAnalytics } from '../api'

export default function DashboardHome() {
  const [data, setData] = useState<{
    total_accidents: number
    high_risk_zones: number
    pending_reports: number
    zones_total: number
  } | null>(null)

  useEffect(() => {
    fetchAnalytics().then(setData).catch(() => setData(null))
  }, [])

  return (
    <div>
      <h2 style={{ marginTop: 0, color: '#0d47a1' }}>Overview</h2>
      <div className="card-grid">
        <div className="stat-card">
          <h3>Total accidents (records)</h3>
          <p>{data?.total_accidents ?? '—'}</p>
        </div>
        <div className="stat-card">
          <h3>High-risk zones</h3>
          <p>{data?.high_risk_zones ?? '—'}</p>
        </div>
        <div className="stat-card">
          <h3>Pending user reports</h3>
          <p>{data?.pending_reports ?? '—'}</p>
        </div>
        <div className="stat-card">
          <h3>Zones generated</h3>
          <p>{data?.zones_total ?? '—'}</p>
        </div>
      </div>
    </div>
  )
}
