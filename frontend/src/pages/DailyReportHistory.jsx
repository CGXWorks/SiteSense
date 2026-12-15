import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { dailyReportsAPI, projectsAPI } from '../services/api'
import { formatCurrencyAmount } from '../utils/formatters'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import { ClipboardList, Plus, Edit2, Eye } from 'lucide-react'

const STATUS_BADGE = {
  DRAFT: 'bg-dark-700 text-gray-300 border-dark-500',
  SUBMITTED: 'bg-accent-blue/20 text-accent-blue border-accent-blue/40',
  REVIEWED: 'bg-accent-green/20 text-accent-green border-accent-green/40',
  RETURNED: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
}

export default function DailyReportHistory() {
  const navigate = useNavigate()
  const [reports, setReports] = useState([])
  const [projects, setProjects] = useState([])
  const [projectFilter, setProjectFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const params = {}
      if (projectFilter) params.project_id = projectFilter
      if (statusFilter) params.status = statusFilter

      const [repRes, projRes] = await Promise.all([
        dailyReportsAPI.list(params),
        projectsAPI.getAll(),
      ])
      setReports(repRes.data || [])
      setProjects(projRes.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load daily report history.')
    } finally {
      setLoading(false)
    }
  }, [projectFilter, statusFilter])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  if (loading) return <LoadingSpinner message="Loading report history..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchData} />

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-100">Daily Report History</h2>
          <p className="text-xs text-gray-400">
            Assigned project submissions, review feedback, and daily expense totals
          </p>
        </div>
        <button
          onClick={() => navigate('/daily-reports')}
          className="btn-primary btn-sm flex items-center gap-1.5"
        >
          <Plus size={14} /> New Daily Report
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <select
          value={projectFilter}
          onChange={(e) => setProjectFilter(e.target.value)}
          className="select-field w-auto text-xs"
        >
          <option value="">All Assigned Projects</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="select-field w-auto text-xs"
        >
          <option value="">All Statuses</option>
          <option value="DRAFT">DRAFT</option>
          <option value="SUBMITTED">SUBMITTED</option>
          <option value="RETURNED">RETURNED</option>
          <option value="REVIEWED">REVIEWED</option>
        </select>
      </div>

      {reports.length === 0 ? (
        <div className="card text-center py-10 space-y-2">
          <ClipboardList size={28} className="mx-auto text-gray-500" />
          <p className="text-sm font-semibold text-gray-200">No daily reports found</p>
          <p className="text-xs text-gray-400">Create a daily site report for an assigned project.</p>
        </div>
      ) : (
        <div className="card p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600 uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4">Project</th>
                  <th className="py-3 px-4">Activities Reported</th>
                  <th className="py-3 px-4">Daily Expense Total</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Review Comments</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-600">
                {reports.map((r) => {
                  const editable = r.status === 'DRAFT' || r.status === 'RETURNED'
                  return (
                    <tr key={r.id} className="hover:bg-dark-700/30">
                      <td className="py-3 px-4 font-semibold text-gray-100 whitespace-nowrap">{r.report_date}</td>
                      <td className="py-3 px-4 text-gray-200">{r.project_name}</td>
                      <td className="py-3 px-4 text-gray-300">
                        {r.no_work_performed ? 'No work performed' : `${r.activity_count} activities`}
                      </td>
                      <td className="py-3 px-4 font-medium text-gray-200 whitespace-nowrap">
                        {formatCurrencyAmount(r.daily_expense_total, r.currency_code)}
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full border text-[11px] font-medium ${STATUS_BADGE[r.status] || ''}`}>
                          {r.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-gray-400 max-w-xs truncate">{r.review_note || '-'}</td>
                      <td className="py-3 px-4 text-right">
                        <button
                          onClick={() => navigate(`/daily-reports?reportId=${r.id}`)}
                          className="inline-flex items-center gap-1 text-accent-blue hover:underline font-medium"
                        >
                          {editable ? <Edit2 size={13} /> : <Eye size={13} />}
                          {editable ? 'Edit / Submit' : 'Inspect'}
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
