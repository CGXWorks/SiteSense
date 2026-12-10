// Props: value (0-100), planned (optional), label, colorClass
export default function ProgressBar({ value = 0, planned, label, colorClass = 'bg-accent-green' }) {
  const safeVal = Math.min(Math.max(value || 0, 0), 100)
  const safePlanned = planned !== undefined && planned !== null ? Math.min(Math.max(planned, 0), 100) : null

  return (
    <div className="w-full">
      {label && (
        <div className="flex justify-between text-xs text-gray-400 mb-1">
          <span>{label}</span>
          <span>{safeVal.toFixed(1)}%</span>
        </div>
      )}
      <div className="relative h-2 bg-dark-600 rounded-full overflow-hidden">
        {safePlanned !== null && (
          <div
            className="absolute h-full bg-blue-800/60 rounded-full"
            style={{ width: `${safePlanned}%` }}
            title={`Planned: ${safePlanned.toFixed(1)}%`}
          />
        )}
        <div
          className={`absolute h-full ${colorClass} rounded-full transition-all duration-300`}
          style={{ width: `${safeVal}%` }}
        />
      </div>
    </div>
  )
}
