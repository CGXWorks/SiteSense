// Props: title, value, unit (optional), Icon (lucide), trend (optional: {value, positive}), colorClass
export default function StatCard({ title, value, unit, Icon, trend, colorClass = 'text-accent-blue' }) {
  return (
    <div className="card card-hover">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-400 mb-1">{title}</p>
          <p className="text-3xl font-bold text-gray-100">
            {value !== undefined && value !== null ? value : '-'}{unit && <span className="text-lg text-gray-400 ml-1">{unit}</span>}
          </p>
          {trend && (
            <p className={`text-xs mt-1 ${trend.positive ? 'text-accent-green' : 'text-accent-red'}`}>
              {trend.positive ? '▲' : '▼'} {trend.value}
            </p>
          )}
        </div>
        {Icon && (
          <div className={`p-3 rounded-lg bg-dark-700 ${colorClass}`}>
            <Icon size={22} />
          </div>
        )}
      </div>
    </div>
  )
}
