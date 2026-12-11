import { Navigate, useLocation, Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import LoadingSpinner from './LoadingSpinner'
import { ShieldAlert } from 'lucide-react'

export default function ProtectedRoute({ children, allowedRoles = null }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="min-h-screen bg-dark-900 flex items-center justify-center">
        <LoadingSpinner message="Verifying authentication..." />
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const fallbackPath = user.role === 'ADMIN' ? '/' : '/projects'
    return (
      <div className="max-w-lg mx-auto mt-12 card border-red-900/50 bg-red-950/20 text-center space-y-4">
        <div className="w-12 h-12 rounded-full bg-red-900/30 text-red-400 flex items-center justify-center mx-auto">
          <ShieldAlert size={24} />
        </div>
        <h2 className="text-lg font-bold text-gray-100">Access Restricted</h2>
        <p className="text-sm text-gray-400">
          Your current role ({user.role === 'ADMIN' ? 'Administrator' : 'Project Manager'}) does not have permission to view this section.
        </p>
        <div>
          <Link to={fallbackPath} className="btn-primary btn-sm inline-block">
            Return to Home
          </Link>
        </div>
      </div>
    )
  }

  return children
}
