import { NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import {
  LayoutDashboard,
  FolderKanban,
  Users,
  FolderKey,
  CalendarClock,
  Wallet,
  ClipboardCheck,
  Brain,
  Sparkles,
  Building2,
} from 'lucide-react'

const ADMIN_NAV_ITEMS = [
  { label: 'Overview', path: '/', icon: LayoutDashboard },
  { label: 'Projects', path: '/projects', icon: FolderKanban },
  { label: 'User Management', path: '/admin/users', icon: Users },
  { label: 'Project Assignments', path: '/admin/assignments', icon: FolderKey },
  { label: 'Schedule Management', path: '/schedule', icon: CalendarClock },
  { label: 'Budget Overview', path: '/budget', icon: Wallet },
]

const PM_NAV_ITEMS = [
  { label: 'My Projects', path: '/projects', icon: FolderKanban },
  { label: 'Daily Reporting', path: '/daily-reporting', icon: ClipboardCheck },
  { label: 'Predictions', path: '/predictions', icon: Brain },
  { label: 'Insights', path: '/insights', icon: Sparkles },
]

export default function Sidebar() {
  const location = useLocation()
  const { user } = useAuth()

  const navItems = user?.role === 'ADMIN' ? ADMIN_NAV_ITEMS : PM_NAV_ITEMS

  return (
    <aside className="w-60 flex-shrink-0 bg-dark-800 border-r border-dark-600 flex flex-col">
      {/* Brand */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-dark-600">
        <div className="p-2 bg-accent-blue rounded-lg">
          <Building2 size={20} className="text-white" />
        </div>
        <div>
          <span className="text-lg font-bold text-white tracking-wide">SiteSense</span>
          <p className="text-xs text-gray-500 leading-none">Construction AI</p>
        </div>
      </div>

      {/* Role Badge */}
      <div className="px-4 pt-3 pb-1">
        <span className="inline-block text-[11px] uppercase tracking-wider font-semibold text-gray-400">
          {user?.role === 'ADMIN' ? 'Admin Workspace' : 'Manager Workspace'}
        </span>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-2 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const NavIcon = item.icon
          const isActive =
            item.path === '/'
              ? location.pathname === '/'
              : location.pathname.startsWith(item.path)

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all
                ${
                  isActive
                    ? 'bg-dark-700 text-accent-blue border-l-2 border-accent-blue pl-[10px]'
                    : 'text-gray-400 hover:text-gray-200 hover:bg-dark-700'
                }`}
            >
              <NavIcon size={18} />
              <span>{item.label}</span>
            </NavLink>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="px-5 py-4 border-t border-dark-600">
        <p className="text-xs text-gray-500">AI Construction Analytics</p>
        <span className="inline-block mt-1 text-xs bg-dark-700 text-gray-500 border border-dark-500 px-2 py-0.5 rounded-full">
          v1.3 Project Setup
        </span>
      </div>
    </aside>
  )
}
