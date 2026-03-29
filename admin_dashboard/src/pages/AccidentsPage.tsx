import { useEffect, useState, type FormEvent } from 'react'
import {
  createAccident,
  deleteAccident,
  fetchAccidents,
  updateAccident,
} from '../api'

type Row = {
  id: number
  latitude: number
  longitude: number
  severity: string
  accident_date: string | null
  accident_time: string | null
  source: string
}

export default function AccidentsPage() {
  const [rows, setRows] = useState<Row[]>([])
  const [editing, setEditing] = useState<Row | null>(null)
  const [lat, setLat] = useState('')
  const [lon, setLon] = useState('')
  const [sev, setSev] = useState('')
  const [dt, setDt] = useState('')
  const [tm, setTm] = useState('')

  async function load() {
    const data = await fetchAccidents(0, 300)
    setRows(data)
  }

  useEffect(() => {
    load().catch(() => {})
  }, [])

  function startCreate() {
    setEditing(null)
    setLat('')
    setLon('')
    setSev('')
    setDt('')
    setTm('')
  }

  function startEdit(r: Row) {
    setEditing(r)
    setLat(String(r.latitude))
    setLon(String(r.longitude))
    setSev(r.severity)
    setDt(r.accident_date ?? '')
    setTm(r.accident_time ?? '')
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    const body = {
      latitude: parseFloat(lat),
      longitude: parseFloat(lon),
      severity: sev,
      accident_date: dt || null,
      accident_time: tm || null,
    }
    if (editing) {
      await updateAccident(editing.id, body)
    } else {
      await createAccident(body)
    }
    await load()
    startCreate()
  }

  async function onDelete(id: number) {
    if (!confirm('Delete this record?')) return
    await deleteAccident(id)
    await load()
  }

  return (
    <div>
      <h2 style={{ marginTop: 0, color: '#0d47a1' }}>Accident data</h2>
      <div className="panel">
        <h3 style={{ marginTop: 0 }}>{editing ? 'Edit record' : 'Add record'}</h3>
        <form onSubmit={onSubmit}>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
              gap: '0.75rem',
            }}
          >
            <div className="field">
              <label>Latitude</label>
              <input
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label>Longitude</label>
              <input
                value={lon}
                onChange={(e) => setLon(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label>Severity</label>
              <input
                value={sev}
                onChange={(e) => setSev(e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label>Date (optional)</label>
              <input
                value={dt}
                onChange={(e) => setDt(e.target.value)}
                placeholder="YYYY-MM-DD"
              />
            </div>
            <div className="field">
              <label>Time (optional)</label>
              <input
                value={tm}
                onChange={(e) => setTm(e.target.value)}
                placeholder="HH:MM"
              />
            </div>
          </div>
          <div className="row-actions" style={{ marginTop: '0.75rem' }}>
            <button type="submit" className="btn btn-primary">
              {editing ? 'Save' : 'Add'}
            </button>
            {editing && (
              <button
                type="button"
                className="btn btn-ghost"
                onClick={startCreate}
              >
                Cancel edit
              </button>
            )}
          </div>
        </form>
      </div>
      <div className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Lat</th>
              <th>Lon</th>
              <th>Severity</th>
              <th>Source</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td>{r.latitude.toFixed(5)}</td>
                <td>{r.longitude.toFixed(5)}</td>
                <td>{r.severity}</td>
                <td>{r.source}</td>
                <td>
                  <div className="row-actions">
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={() => startEdit(r)}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger"
                      onClick={() => onDelete(r.id)}
                    >
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
