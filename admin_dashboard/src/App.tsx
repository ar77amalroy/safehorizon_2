import type { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes, NavLink } from 'react-router-dom'
import './App.css'
import LoginPage from './pages/LoginPage'
import DashboardHome from './pages/DashboardHome'
import AccidentsPage from './pages/AccidentsPage'
import ReportsPage from './pages/ReportsPage'
import ZonesPage from './pages/ZonesPage'
import AnalyticsPage from './pages/AnalyticsPage'

function Protected({ children }: { children: ReactNode }) {
  const t = localStorage.getItem('admin_token')
  if (!t) return <Navigate to="/login" replace />
  return <>{children}</>
}

function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h1>Safe Horizon Admin</h1>
        <NavLink
          to="/"
          className={({ isActive }) => (isActive ? 'active' : '')}
          end
        >
          Dashboard
        </NavLink>
        <NavLink
          to="/accidents"
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          Accident data
        </NavLink>
        <NavLink
          to="/reports"
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          User reports
        </NavLink>
        <NavLink
          to="/zones"
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          Risk zones
        </NavLink>
        <NavLink
          to="/analytics"
          className={({ isActive }) => (isActive ? 'active' : '')}
        >
          Analytics
        </NavLink>
        <div style={{ marginTop: 'auto', paddingTop: '2rem' }}>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              localStorage.removeItem('admin_token')
              window.location.href = '/login'
            }}
          >
            Logout
          </button>
        </div>
      </aside>
      <main className="main">{children}</main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <Protected>
              <Shell>
                <DashboardHome />
              </Shell>
            </Protected>
          }
        />
        <Route
          path="/accidents"
          element={
            <Protected>
              <Shell>
                <AccidentsPage />
              </Shell>
            </Protected>
          }
        />
        <Route
          path="/reports"
          element={
            <Protected>
              <Shell>
                <ReportsPage />
              </Shell>
            </Protected>
          }
        />
        <Route
          path="/zones"
          element={
            <Protected>
              <Shell>
                <ZonesPage />
              </Shell>
            </Protected>
          }
        />
        <Route
          path="/analytics"
          element={
            <Protected>
              <Shell>
                <AnalyticsPage />
              </Shell>
            </Protected>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
