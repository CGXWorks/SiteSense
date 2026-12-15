import { useState, useEffect, useCallback } from 'react'
import { adminAPI, dailyReportsAPI, projectsAPI } from '../services/api'
import { formatCurrencyAmount } from '../utils/formatters'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import Modal from '../components/Modal'
import { CheckCircle2, RotateCcw, Eye, ClipboardList } from 'lucide-react'

const STATUS_BADGE = {
  DRAFT: 'bg-dark-700 text-gray-300 border-dark-500',
  SUBMITTED: 'bg-accent-blue/20 text-accent-blue border-accent-blue/40',
  REVIEWED: 'bg-accent-green/20 text-accent-green border-accent-green/40',
  RETURNED: 'bg-amber-950/60 text-amber-300 border-amber-700/60',
}

export default function AdminDailyReports() {
  const [reports, setReports] = useState([])
  const [projects, setProjects] = useState([])
  const [managers, setManagers] = useState([])

  const [projectFilter, setProjectFilter] = useState('')
  const [managerFilter, setManagerFilter] = useState('')
  const [dateFilter, setDateFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [selectedReport, setSelectedReport] = useState(null)
  const [reviewNote, setReviewNote] = useState('')
  const [actionError, setActionError] = useState(null)
  const [acting, setActing] = useState(false)

  const fetchData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const params = {}
      if (projectFilter) params.project_id = projectFilter
      if (managerFilter) params.submitted_by_user_id = managerFilter
      if (dateFilter) params.report_date = dateFilter
      if (statusFilter) params.status = statusFilter

      const [repRes, projRes, mgrRes] = await Promise.all([
        dailyReportsAPI.adminList(params),
        projectsAPI.getAll(),
        adminAPI.getUsers({ role: 'PROJECT_MANAGER' }),
      ])
      setReports(repRes.data || [])
      setProjects(projRes.data || [])
      setManagers(mgrRes.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load organization daily reports.')
    } finally {
      setLoading(false)
    }
  }, [projectFilter, managerFilter, dateFilter, statusFilter])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const openInspection = async (reportId) => {
    try {
      setActionError(null)
      const res = await dailyReportsAPI.adminGetById(reportId)
      setSelectedReport(res.data)
      setReviewNote(res.data.review_note || '')
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to inspect report.')
    }
  }

  const handleReview = async () => {
    if (!selectedReport) return
    try {
      setActing(true)
      setActionError(null)
      const res = await dailyReportsAPI.adminReview(selectedReport.id, {
        review_note: reviewNote.trim() || null,
      })
      setSelectedReport(res.data)
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to mark report as reviewed.')
    } finally {
      setActing(false)
    }
  }

  const handleReturn = async () => {
    if (!selectedReport) return
    if (reviewNote.trim().length < 3) {
      setActionError('A correction explanation (at least 3 characters) is required to return a report.')
      return
    }
    try {
      setActing(true)
      setActionError(null)
      const res = await dailyReportsAPI.adminReturn(selectedReport.id, {
        review_note: reviewNote.trim(),
      })
      setSelectedReport(res.data)
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to return report.')
    } finally {
      setActing(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading organization daily reports..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchData} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-100">Organization Daily Reports</h2>
        <p className="text-xs text-gray-400">
          Inspect site progress, resource observations, interruptions, and backend-verified daily expenses across projects.
        </p>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <select value={projectFilter} onChange={(e) => setProjectFilter(e.target.value)} className="select-field text-xs">
          <option value="">All Projects</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>

        <select value={managerFilter} onChange={(e) => setManagerFilter(e.target.value)} className="select-field text-xs">
          <option value="">All Project Managers</option>
          {managers.map((m) => (
            <option key={m.id} value={m.id}>{m.full_name}</option>
          ))}
        </select>

        <input
          type="date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          className="input-field text-xs"
          title="Filter by reporting date"
        />

        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="select-field text-xs">
          <option value="">All Statuses</option>
          <option value="SUBMITTED">SUBMITTED (Pending Review)</option>
          <option value="REVIEWED">REVIEWED</option>
          <option value="RETURNED">RETURNED</option>
          <option value="DRAFT">DRAFT</option>
        </select>
      </div>

      {/* Table */}
      {reports.length === 0 ? (
        <div className="card text-center py-10 space-y-2">
          <ClipboardList size={28} className="mx-auto text-gray-500" />
          <p className="text-sm font-semibold text-gray-200">No daily reports match the selected filters</p>
        </div>
      ) : (
        <div className="card p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600 uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4">Date</th>
                  <th className="py-3 px-4">Project</th>
                  <th className="py-3 px-4">Project Manager</th>
                  <th className="py-3 px-4">Activities / Delays</th>
                  <th className="py-3 px-4">Daily Expense Total</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-600">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-dark-700/30">
                    <td className="py-3 px-4 font-semibold text-gray-100 whitespace-nowrap">{r.report_date}</td>
                    <td className="py-3 px-4 text-gray-200">{r.project_name}</td>
                    <td className="py-3 px-4 text-gray-300">{r.submitted_by_name || '-'}</td>
                    <td className="py-3 px-4 text-gray-400">
                      {r.no_work_performed ? 'No work performed' : `${r.activity_count} activities`} • {r.interruption_count} delays
                    </td>
                    <td className="py-3 px-4 font-medium text-gray-200 whitespace-nowrap">
                      {formatCurrencyAmount(r.daily_expense_total, r.currency_code)}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded-full border text-[11px] font-medium ${STATUS_BADGE[r.status] || ''}`}>
                        {r.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => openInspection(r.id)}
                        className="inline-flex items-center gap-1 text-accent-blue hover:underline font-medium"
                      >
                        <Eye size={13} /> Open
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Detailed Inspection & Review Modal */}
      <Modal
        isOpen={Boolean(selectedReport)}
        onClose={() => setSelectedReport(null)}
        title={selectedReport ? `${selectedReport.project_name} — ${selectedReport.report_date}` : 'Inspect Daily Report'}
        size="xl"
      >
        {selectedReport && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3 rounded-lg bg-dark-900 border border-dark-600">
              <div><span className="text-gray-400 block">Submitted By</span><strong className="text-gray-100">{selectedReport.submitted_by_name || '-'}</strong></div>
              <div><span className="text-gray-400 block">Status</span><strong className="text-accent-blue">{selectedReport.status} (v{selectedReport.version})</strong></div>
              <div><span className="text-gray-400 block">Weather</span><span className="text-gray-200">{selectedReport.weather_condition || '-'} {selectedReport.weather_stoppage_hours ? `(${selectedReport.weather_stoppage_hours}h stop)` : ''}</span></div>
              <div><span className="text-gray-400 block">Daily Expense Total</span><strong className="text-accent-green">{formatCurrencyAmount(selectedReport.daily_expense_total, selectedReport.currency_code)}</strong></div>
            </div>

            {selectedReport.no_work_performed && (
              <div className="p-3 rounded-lg bg-amber-950/40 border border-amber-800/50 text-amber-200">
                <strong>No Work Performed Today:</strong> {selectedReport.no_work_reason}
              </div>
            )}

            {/* Activity Progress */}
            <div className="space-y-1.5">
              <h4 className="font-semibold text-gray-200">Activity Progress ({selectedReport.activity_progress.length})</h4>
              {selectedReport.activity_progress.length === 0 ? (
                <p className="text-gray-500">No activity progress entries logged.</p>
              ) : (
                <div className="overflow-x-auto border border-dark-600 rounded">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-dark-700/60 text-gray-400">
                      <tr>
                        <th className="py-2 px-3">Activity</th>
                        <th className="py-2 px-3">Block / Floor</th>
                        <th className="py-2 px-3">Completed Today</th>
                        <th className="py-2 px-3">Planned Ref</th>
                        <th className="py-2 px-3">Remarks</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-dark-600">
                      {selectedReport.activity_progress.map((ap) => (
                        <tr key={ap.id}>
                          <td className="py-2 px-3 font-medium text-gray-100">{ap.activity_code} — {ap.activity_name}</td>
                          <td className="py-2 px-3 text-gray-400">{[ap.block_zone, ap.floor_label, ap.zone_label].filter(Boolean).join(' / ') || '-'}</td>
                          <td className="py-2 px-3 font-semibold text-gray-100">{ap.completed_quantity_today} {ap.unit_code_snapshot}</td>
                          <td className="py-2 px-3 text-gray-400">{ap.planned_total_quantity} {ap.unit_code_snapshot}</td>
                          <td className="py-2 px-3 text-gray-400">{ap.remarks || '-'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Resources & Interruptions */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="p-3 rounded-lg bg-dark-900 border border-dark-600 space-y-1">
                <div className="font-semibold text-gray-200">Workforce & Equipment</div>
                {selectedReport.workforce_observation ? (
                  <p className="text-gray-300">
                    Present: {selectedReport.workforce_observation.workers_present} (Skilled: {selectedReport.workforce_observation.skilled_workers_present ?? '-'}, Unskilled: {selectedReport.workforce_observation.unskilled_workers_present ?? '-'}) • Work hrs: {selectedReport.workforce_observation.actual_work_hours ?? '-'}
                  </p>
                ) : (
                  <p className="text-gray-500">No workforce summary logged.</p>
                )}
                {selectedReport.equipment_observations.map((eq) => (
                  <p key={eq.id} className="text-gray-400">
                    {eq.equipment_type}: Avail {eq.available_count}{eq.required_count != null ? `/${eq.required_count}` : ''} • Op {eq.operating_hours ?? '-'}h / Down {eq.downtime_hours ?? '-'}h
                  </p>
                ))}
              </div>

              <div className="p-3 rounded-lg bg-dark-900 border border-dark-600 space-y-1">
                <div className="font-semibold text-gray-200">Materials & Interruptions</div>
                {selectedReport.material_observations.map((m) => (
                  <p key={m.id} className="text-gray-300">
                    {m.material_name}: Rec {m.quantity_received}, Cons {m.quantity_consumed} {m.unit_code} ({m.availability_status})
                  </p>
                ))}
                {selectedReport.delay_events.map((d) => (
                  <p key={d.id} className="text-amber-300">
                    [{d.category}] {d.duration_hours}h — {d.description}
                  </p>
                ))}
                {selectedReport.material_observations.length === 0 && selectedReport.delay_events.length === 0 && (
                  <p className="text-gray-500">No material or interruption logs.</p>
                )}
              </div>
            </div>

            {/* Expense Entries */}
            <div className="space-y-1.5">
              <h4 className="font-semibold text-gray-200">Expense Entries ({selectedReport.expense_entries.length})</h4>
              {selectedReport.expense_entries.length === 0 ? (
                <p className="text-gray-500">No expenses logged.</p>
              ) : (
                <div className="overflow-x-auto border border-dark-600 rounded">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-dark-700/60 text-gray-400">
                      <tr>
                        <th className="py-2 px-3">Category</th>
                        <th className="py-2 px-3">Description</th>
                        <th className="py-2 px-3">Vendor / Ref</th>
                        <th className="py-2 px-3 text-right">Amount ({selectedReport.currency_code})</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-dark-600">
                      {selectedReport.expense_entries.map((ex) => (
                        <tr key={ex.id}>
                          <td className="py-2 px-3 text-gray-300">{ex.expense_category}</td>
                          <td className="py-2 px-3 text-gray-100">{ex.description}</td>
                          <td className="py-2 px-3 text-gray-400">{ex.vendor_name || ex.reference_number || '-'}</td>
                          <td className="py-2 px-3 text-right font-semibold text-gray-100">
                            {formatCurrencyAmount(ex.amount, ex.currency_code)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {actionError && (
              <div className="p-2.5 rounded bg-red-950/50 border border-red-900/60 text-red-300">{actionError}</div>
            )}

            {/* Review / Return Action Controls */}
            {selectedReport.status === 'SUBMITTED' ? (
              <div className="pt-3 border-t border-dark-600 space-y-3">
                <div>
                  <label className="block text-gray-400 mb-1">Review / Correction Note</label>
                  <textarea
                    rows={2}
                    value={reviewNote}
                    onChange={(e) => setReviewNote(e.target.value)}
                    className="input-field text-xs"
                    placeholder="Optional note for review, or required explanation when returning for correction..."
                  />
                </div>
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    disabled={acting}
                    onClick={handleReturn}
                    className="btn-secondary btn-sm text-amber-300 border-amber-700/60 flex items-center gap-1.5"
                  >
                    <RotateCcw size={14} /> Return for Correction
                  </button>
                  <button
                    type="button"
                    disabled={acting}
                    onClick={handleReview}
                    className="btn-primary btn-sm flex items-center gap-1.5"
                  >
                    <CheckCircle2 size={14} /> Mark as Reviewed
                  </button>
                </div>
              </div>
            ) : selectedReport.review_note ? (
              <div className="p-2.5 rounded bg-dark-900 border border-dark-600 text-gray-300">
                <strong>Review Note:</strong> {selectedReport.review_note}
              </div>
            ) : null}
          </div>
        )}
      </Modal>
    </div>
  )
}
