import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import { Building2, Lock, Mail, AlertCircle } from 'lucide-react'

export default function Login() {
  const { user, login, sessionError } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (user) {
      const target = user.role === 'ADMIN' ? '/' : '/projects'
      navigate(target, { replace: true })
    }
  }, [user, navigate])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const loggedInUser = await login(email, password)
      const fromPath = location.state?.from?.pathname
      const defaultPath = loggedInUser.role === 'ADMIN' ? '/' : '/projects'
      navigate(fromPath && fromPath !== '/login' ? fromPath : defaultPath, { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password.')
    } finally {
      setSubmitting(false)
    }
  }

  const displayError = error || sessionError

  return (
    <div className="min-h-screen bg-dark-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md card space-y-6 border-dark-500 shadow-2xl">
        <div className="flex items-center gap-3 justify-center pt-2">
          <div className="p-2.5 bg-accent-blue rounded-xl">
            <Building2 size={24} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-wide">SiteSense</h1>
            <p className="text-xs text-gray-400">Construction Monitoring & Delay Forecasting</p>
          </div>
        </div>

        <div className="border-t border-dark-600 pt-5">
          <h2 className="text-base font-semibold text-gray-100">Sign in to your workspace</h2>
          <p className="text-xs text-gray-400 mt-1">
            Use your administrator-provisioned SiteSense credentials
          </p>
        </div>

        {displayError && (
          <div className="p-3 rounded-lg bg-red-950/40 border border-red-800/50 text-red-400 text-xs flex items-center gap-2.5">
            <AlertCircle size={16} className="flex-shrink-0" />
            <span>{displayError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Email Address</label>
            <div className="relative">
              <Mail size={16} className="absolute left-3 top-2.5 text-gray-500" />
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@company.com"
                className="input-field pl-9 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Password</label>
            <div className="relative">
              <Lock size={16} className="absolute left-3 top-2.5 text-gray-500" />
              <input
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="input-field pl-9 text-sm"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="btn-primary w-full py-2.5 text-sm font-semibold"
          >
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  )
}
