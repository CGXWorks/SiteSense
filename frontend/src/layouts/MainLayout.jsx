import { Outlet, useLocation } from 'react-router-dom'
import Sidebar from './Sidebar'
import TopBar from './TopBar'
import { useAuth } from '../context/useAuth'

const PAGE_TITLES = {
  '/': 'Overview Dashboard',
  '/projects': 'Projects',
  '/admin/users': 'User Management',
  '/admin/assignments': 'Project Assignments',
  '/admin/daily-reports': 'Daily Reports',
  '/schedule': 'Schedule Management',
  '/budget': 'Budget Overview',
  '/daily-reports': 'Daily Reporting',
  '/daily-reports/history': 'Report History',
  '/daily-reporting': 'Daily Reporting',
  '/ingestion': 'Data Ingestion',
  '/predictions': 'Delay Prediction',
  '/explainable-ai': 'Explainable AI',
  '/simulation': 'What-if Simulation',
  '/insights': 'AI Insights',
}

export default function MainLayout() {
  const location = useLocation()
  const { user } = useAuth()

  let title = PAGE_TITLES[location.pathname]
  if (location.pathname === '/projects') {
    title = user?.role === 'ADMIN' ? 'Project Management' : 'My Projects'
  } else if (!title && location.pathname.startsWith('/projects/')) {
    title = 'Project Details'
  }
  title = title || 'SiteSense'

  return (
    <div className="flex h-screen bg-dark-900 overflow-hidden">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <TopBar title={title} />
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
