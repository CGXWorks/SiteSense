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
              path="schedule"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <PlaceholderPage
                    title="Schedule & Activity Baseline Management"
                    milestone="Milestone 1.3 & Milestone 3"
                    description="Activity setup, Finish-to-Start dependencies, baseline versioning, and Critical Path Method scheduling will be available here after Milestone 1.2."
                  />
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

            {/* Project Manager placeholder & project analytics routes */}
            <Route
              path="daily-reporting"
              element={
                <ProtectedRoute allowedRoles={['PROJECT_MANAGER']}>
                  <PlaceholderPage
                    title="Daily Site Reporting"
                    milestone="Milestone 2"
                    description="Guided daily activity progress, workforce/equipment/material observations, interruptions, and categorized expense entries will be implemented in Milestone 2."
                  />
                </ProtectedRoute>
              }
            />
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
