import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import { LogOut } from 'lucide-react'

function getInitials(fullName) {
  if (!fullName) return 'U'
  const parts = fullName.trim().split(/\s+/)
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase()
}

export default function TopBar({ title }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const today = new Date().toLocaleDateString('en-US', {
    weekday: 'short',
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="h-16 bg-dark-800 border-b border-dark-600 px-6 flex items-center justify-between flex-shrink-0">
      <h1 className="text-xl font-bold text-gray-100">{title}</h1>

      <div className="flex items-center gap-5">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-accent-green animate-pulse"></span>
          <span className="text-xs font-medium text-emerald-400">System Online</span>
        </div>

        <span className="text-xs text-gray-400 hidden sm:inline-block">{today}</span>

        {user && (
          <div className="flex items-center gap-3 pl-3 border-l border-dark-600">
            <div className="w-8 h-8 rounded-full bg-accent-blue/20 border border-accent-blue/40 flex items-center justify-center text-xs font-semibold text-accent-blue">
              {getInitials(user.full_name)}
            </div>
            <div className="hidden md:block leading-tight">
              <p className="text-xs font-semibold text-gray-200">{user.full_name}</p>
              <p className="text-[11px] text-gray-400">
                {user.role === 'ADMIN' ? 'Administrator' : 'Project Manager'}
              </p>
            </div>
            <button
              onClick={handleLogout}
              className="btn-secondary btn-sm flex items-center gap-1.5 text-xs ml-1"
              title="Sign Out"
            >
              <LogOut size={14} />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        )}
      </div>
    </header>
  )
}
