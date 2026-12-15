import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { useAuth } from './context/useAuth'
import ProtectedRoute from './components/ProtectedRoute'
import MainLayout from './layouts/MainLayout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Projects from './pages/Projects'
import ProjectDetail from './pages/ProjectDetail'
import AdminUsers from './pages/AdminUsers'
import AdminAssignments from './pages/AdminAssignments'
import AdminDailyReports from './pages/AdminDailyReports'
import DailyReporting from './pages/DailyReporting'
import DailyReportHistory from './pages/DailyReportHistory'
import ScheduleManagement from './pages/ScheduleManagement'
import PlaceholderPage from './pages/PlaceholderPage'
import DataIngestion from './pages/DataIngestion'
import Predictions from './pages/Predictions'
import ExplainableAI from './pages/ExplainableAI'
import Simulation from './pages/Simulation'
import AIInsights from './pages/AIInsights'
import './index.css'

function RoleIndexRoute() {
  const { user } = useAuth()
  if (user?.role === 'PROJECT_MANAGER') {
    return <Navigate to="/projects" replace />
  }
  return <Dashboard />
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <MainLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<RoleIndexRoute />} />
            <Route path="projects" element={<Projects />} />
            <Route path="projects/:id" element={<ProjectDetail />} />

            {/* Admin-only routes */}
            <Route
              path="admin/users"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <AdminUsers />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/assignments"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <AdminAssignments />
                </ProtectedRoute>
              }
            />
            <Route
              path="admin/daily-reports"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <AdminDailyReports />
                </ProtectedRoute>
              }
            />
            <Route
              path="schedule"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <ScheduleManagement />
                </ProtectedRoute>
              }
            />
            <Route
              path="budget"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <PlaceholderPage
                    title="Budget & Expenditure Overview"
                    milestone="Milestone 2 & Milestone 3"
                    description="Approved project budgets, activity budget allocations, daily expense rollups, remaining budget, and cost forecasts will appear here in Milestones 2–3."
                  />
                </ProtectedRoute>
              }
            />
            <Route
              path="ingestion"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <DataIngestion />
                </ProtectedRoute>
              }
            />

            {/* Project Manager Daily Reporting & History routes */}
            <Route
              path="daily-reports"
              element={
                <ProtectedRoute allowedRoles={['PROJECT_MANAGER']}>
                  <DailyReporting />
                </ProtectedRoute>
              }
            />
            <Route
              path="daily-reports/history"
              element={
                <ProtectedRoute allowedRoles={['PROJECT_MANAGER']}>
                  <DailyReportHistory />
                </ProtectedRoute>
              }
            />
            <Route path="daily-reporting" element={<Navigate to="/daily-reports" replace />} />
            <Route path="predictions" element={<Predictions />} />
            <Route path="explainable-ai" element={<ExplainableAI />} />
            <Route path="simulation" element={<Simulation />} />
            <Route path="insights" element={<AIInsights />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
