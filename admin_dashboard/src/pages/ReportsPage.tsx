import { useEffect, useState } from 'react'
import { approveReport, fetchReports, rejectReport } from '../api'

const base = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export default function ReportsPage() {
  const [rows, setRows] = useState<
    {
      id: number
      user_id: number
      latitude: number
      longitude: number
      severity: string
      description: string | null
      status: string
      reported_at: string | null
      image_path: string | null
    }[]
  >([])

  async function load() {
    const data = await fetchReports()
    setRows(data)
  }

  useEffect(() => {
    load().catch(() => {})
  }, [])

  async function approve(id: number) {
    await approveReport(id)
    await load()
  }

  async function reject(id: number) {
    await rejectReport(id)
    await load()
  }

  return (
    <div>
      <h2 style={{ marginTop: 0, color: '#0d47a1' }}>User reports</h2>
      <div className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>User</th>
              <th>Severity</th>
              <th>Status</th>
              <th>Location</th>
              <th>Image</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.user_id}</td>
                <td>{r.severity}</td>
                <td>{r.status}</td>
                <td>
                  {r.latitude.toFixed(4)}, {r.longitude.toFixed(4)}
                </td>
                <td>
                  {r.image_path ? (
                    <a
                      href={`${base}/${r.image_path}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      View
                    </a>
                  ) : (
                    '—'
                  )}
                </td>
                <td>
                  {r.status === 'pending' && (
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => approve(r.id)}
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger"
                        onClick={() => reject(r.id)}
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
