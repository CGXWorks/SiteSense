export default function TopBar({ title }) {
  const today = new Date().toLocaleDateString('en-US', {
    weekday: 'short',
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })

  return (
    <header className="h-16 bg-dark-800 border-b border-dark-600 px-6 flex items-center justify-between flex-shrink-0">
      <h1 className="text-xl font-bold text-gray-100">{title}</h1>

      <div className="flex items-center gap-5">
        {/* System Status Indicator */}
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-accent-green animate-pulse"></span>
          <span className="text-xs font-medium text-emerald-400">System Online</span>
        </div>

        {/* Date */}
        <span className="text-xs text-gray-400 hidden sm:inline-block">
          {today}
        </span>

        {/* User Avatar */}
        <div className="flex items-center gap-2 pl-2 border-l border-dark-600">
          <div className="w-8 h-8 rounded-full bg-accent-blue/20 border border-accent-blue/40 flex items-center justify-center text-xs font-semibold text-accent-blue">
            PM
          </div>
          <span className="text-xs font-medium text-gray-300 hidden md:inline-block">Project Manager</span>
        </div>
      </div>
    </header>
  )
}
