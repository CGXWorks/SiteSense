import { useState, useEffect } from 'react'
import { dashboardAPI } from '../services/api'
import StatCard from '../components/StatCard'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, PieChart, Pie, Cell, ResponsiveContainer } from 'recharts'
import { FolderKanban, Activity, AlertTriangle, CheckCircle2, Clock } from 'lucide-react'

// Custom Recharts tooltip with dark background
const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-dark-700 border border-dark-500 rounded-lg p-3 text-sm shadow-xl">
      <p className="text-gray-300 font-medium mb-1">{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }}>{p.name}: {typeof p.value === 'number' ? p.value.toFixed(1) : p.value}</p>
      ))}
    </div>
  )
}

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [progressData, setProgressData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = async () => {
    try {
      setLoading(true)
      setError(null)
      const [statsRes, progressRes] = await Promise.all([
        dashboardAPI.getStats(),
        dashboardAPI.getProgressOverview(),
      ])
      setStats(statsRes.data)
      setProgressData(progressRes.data || [])
    } catch (e) {
      setError('Failed to load dashboard data. Is the backend running?')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  if (loading) return <LoadingSpinner message="Loading dashboard..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchData} />
  if (!stats) return null

  const riskData = [
    { name: 'Low', value: stats.risk_distribution?.Low || 0 },
    { name: 'Medium', value: stats.risk_distribution?.Medium || 0 },
    { name: 'High', value: stats.risk_distribution?.High || 0 },
  ]
  const RISK_COLORS = ['#10b981', '#f59e0b', '#ef4444']

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard title="Total Projects" value={stats.total_projects} Icon={FolderKanban} colorClass="text-accent-blue" />
        <StatCard title="Active Projects" value={stats.active_projects} Icon={Activity} colorClass="text-accent-cyan" />
        <StatCard title="At Risk" value={stats.at_risk_projects} Icon={AlertTriangle} colorClass="text-accent-amber" />
        <StatCard title="Avg Predicted Delay" value={stats.avg_predicted_delay?.toFixed(1)} unit="days" Icon={Clock} colorClass="text-accent-red" />
        <StatCard title="Completed" value={stats.completed_projects} Icon={CheckCircle2} colorClass="text-accent-green" />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Planned vs Actual bar chart - takes 2 cols */}
        <div className="card lg:col-span-2">
          <h3 className="text-base font-semibold text-gray-200 mb-4">Planned vs Actual Progress</h3>
          <div className="h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={progressData.slice(0, 10)} margin={{ top: 5, right: 10, left: -10, bottom: 60 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" />
                <XAxis dataKey="project_name" stroke="#6b7280" tick={{ fontSize: 11 }} angle={-30} textAnchor="end" interval={0} />
                <YAxis stroke="#6b7280" tick={{ fontSize: 11 }} domain={[0, 100]} />
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 12, paddingTop: 10 }} />
                <Bar dataKey="planned_progress" name="Planned %" fill="#3b82f6" radius={[3, 3, 0, 0]} />
                <Bar dataKey="actual_progress" name="Actual %" fill="#10b981" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Risk distribution pie */}
        <div className="card">
          <h3 className="text-base font-semibold text-gray-200 mb-4">Risk Distribution</h3>
          <div className="h-[260px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={riskData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} dataKey="value" nameKey="name" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false} fontSize={12}>
                  {riskData.map((_, i) => <Cell key={i} fill={RISK_COLORS[i]} />)}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Projects needing attention + recent predictions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-base font-semibold text-gray-200 mb-4">Projects Needing Attention</h3>
          {stats.projects_needing_attention?.length === 0 ? (
            <p className="text-gray-500 text-sm">No projects currently at risk.</p>
          ) : (
            <div className="space-y-3">
              {stats.projects_needing_attention?.map(p => (
                <div key={p.id} className="flex items-center justify-between py-2 border-b border-dark-600 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-gray-200">{p.name}</p>
                    <p className="text-xs text-gray-500">{p.location}</p>
                  </div>
                  <div className="text-right">
                    <span className={`badge-${p.risk_level?.toLowerCase()}`}>{p.risk_level}</span>
                    <p className="text-xs text-gray-500 mt-1">{p.actual_progress?.toFixed(0)}% complete</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <h3 className="text-base font-semibold text-gray-200 mb-4">Recent Predictions</h3>
          {stats.recent_predictions?.length === 0 ? (
            <p className="text-gray-500 text-sm">No predictions yet.</p>
          ) : (
            <div className="space-y-3">
              {stats.recent_predictions?.slice(0, 5).map(p => (
                <div key={p.id} className="flex items-center justify-between py-2 border-b border-dark-600 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-gray-200">{p.project_name}</p>
                    <p className="text-xs text-gray-500">{new Date(p.created_at).toLocaleDateString()}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-accent-amber">{p.predicted_delay_days?.toFixed(1)} days</p>
                    <span className={`badge-${p.risk_category?.toLowerCase()}`}>{p.risk_category}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
