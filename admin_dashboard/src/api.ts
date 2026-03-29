import axios from 'axios'

const base = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export const api = axios.create({ baseURL: base })

api.interceptors.request.use((config) => {
  const t = localStorage.getItem('admin_token')
  if (t) {
    config.headers.Authorization = `Bearer ${t}`
  }
  return config
})

export type ZoneOut = {
  id: number
  cluster_id: number
  centroid_lat: number
  centroid_lon: number
  radius_meters: number
  polygon: number[][]
  accident_count: number
  area_sq_km: number
  risk_score: string
  density: number
}

export async function adminLogin(email: string, password: string) {
  const { data } = await api.post<{
    access_token: string
    name: string
    email: string
  }>('/admin/login', { email, password })
  return data
}

export async function fetchAnalytics() {
  const { data } = await api.get<{
    total_accidents: number
    high_risk_zones: number
    pending_reports: number
    zones_total: number
  }>('/admin/analytics')
  return data
}

export async function fetchZones() {
  const { data } = await api.get<ZoneOut[]>('/admin/zones')
  return data
}

export async function generateZones() {
  const { data } = await api.post('/generate-zones')
  return data
}

export async function fetchAccidents(skip = 0, limit = 200) {
  const { data } = await api.get<
    {
      id: number
      latitude: number
      longitude: number
      severity: string
      accident_date: string | null
      accident_time: string | null
      source: string
    }[]
  >('/admin/accidents', { params: { skip, limit } })
  return data
}

export async function createAccident(body: {
  latitude: number
  longitude: number
  severity: string
  accident_date?: string | null
  accident_time?: string | null
}) {
  await api.post('/admin/accidents', body)
}

export async function updateAccident(
  id: number,
  body: {
    latitude: number
    longitude: number
    severity: string
    accident_date?: string | null
    accident_time?: string | null
  },
) {
  await api.put(`/admin/accidents/${id}`, body)
}

export async function deleteAccident(id: number) {
  await api.delete(`/admin/accidents/${id}`)
}

export async function fetchReports() {
  const { data } = await api.get<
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
  >('/admin/reports')
  return data
}

export async function approveReport(id: number) {
  await api.put(`/reports/${id}/approve`)
}

export async function rejectReport(id: number) {
  await api.put(`/reports/${id}/reject`)
}
