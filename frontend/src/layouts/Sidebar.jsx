import { NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard, FolderKanban, Upload, Brain,
  FlaskConical, SlidersHorizontal, Sparkles, Building2
} from 'lucide-react'

const NAV_ITEMS = [
  { label: 'Dashboard', path: '/', Icon: LayoutDashboard },
  { label: 'Projects', path: '/projects', Icon: FolderKanban },
  { label: 'Data Ingestion', path: '/ingestion', Icon: Upload },
  { label: 'Delay Prediction', path: '/predictions', Icon: Brain },
  { label: 'Explainable AI', path: '/explainable-ai', Icon: FlaskConical },
  { label: 'What-if Simulation', path: '/simulation', Icon: SlidersHorizontal },
  { label: 'AI Insights', path: '/insights', Icon: Sparkles },
]

export default function Sidebar() {
  const location = useLocation()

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

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map(({ label, path, Icon }) => {
          const isActive = path === '/'
            ? location.pathname === '/'
            : location.pathname.startsWith(path)

          return (
            <NavLink
              key={path}
              to={path}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all
                ${isActive
                  ? 'bg-dark-700 text-accent-blue border-l-2 border-accent-blue pl-[10px]'
                  : 'text-gray-400 hover:text-gray-200 hover:bg-dark-700'
                }`}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="px-5 py-4 border-t border-dark-600">
        <p className="text-xs text-gray-500">AI Construction Analytics</p>
        <span className="inline-block mt-1 text-xs bg-dark-700 text-gray-500 border border-dark-500 px-2 py-0.5 rounded-full">
          v1.0 MVP
        </span>
      </div>
    </aside>
  )
}
