import { useState, useEffect, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import { projectsAPI, predictionsAPI, calendarsAPI } from '../services/api'
import { useAuth } from '../context/useAuth'
import { formatCurrencyAmount } from '../utils/formatters'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import Modal from '../components/Modal'
import StatusBadge from '../components/StatusBadge'
import RiskBadge from '../components/RiskBadge'
import {
  ArrowLeft,
  CalendarDays,
  GitBranch,
  History,
  Layers,
  Plus,
  Trash2,
  UserCheck,
  Wallet,
  AlertTriangle,
  Clock,
  Info,
} from 'lucide-react'

const DAY_NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const DEFAULT_UNITS = ['m3', 'm2', 'm', 'kg', 'tonnes', 'numbers', 'units', 'lots']
const DEFAULT_CURRENCIES = ['INR', 'USD', 'EUR', 'GBP', 'AED', 'SGD', 'AUD', 'CAD', 'JPY']

export default function ProjectDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const isAdmin = user?.role === 'ADMIN'

  const [schedule, setSchedule] = useState(null)
  const [history, setHistory] = useState([])
  const [calendars, setCalendars] = useState([])
  const [units, setUnits] = useState(DEFAULT_UNITS)
  const [currencies, setCurrencies] = useState(DEFAULT_CURRENCIES)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('activities')

  // Admin inline modals/forms
  const [showAddActivity, setShowAddActivity] = useState(false)
  const [activityForm, setActivityForm] = useState({
    activity_code: '',
    name: '',
    block_zone: '',
    floor_label: '',
    zone_label: '',
    activity_type: 'CONSTRUCTION',
    planned_total_quantity: 100,
    unit_code: 'm3',
    budget_amount: '',
    baseline_start: '',
    baseline_finish: '',
  })

  const [showAddDep, setShowAddDep] = useState(false)
  const [depForm, setDepForm] = useState({
    predecessor_activity_id: '',
    successor_activity_id: '',
    lag_working_days: 0,
    override_reason: '',
  })

  const [showReviseBaseline, setShowReviseBaseline] = useState(false)
  const [baselineForm, setBaselineForm] = useState({
    planned_start_date: '',
    planned_completion_date: '',
    budget_amount: 0,
    currency_code: 'INR',
    working_calendar_id: '',
    reason: '',
  })

  const [actionError, setActionError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const fetchData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const [schedRes, histRes, calRes, metaRes] = await Promise.all([
        projectsAPI.getSchedule(id),
        predictionsAPI.getProjectHistory(id).catch(() => ({ data: [] })),
        calendarsAPI.getAll().catch(() => ({ data: [] })),
        calendarsAPI.getMetadata().catch(() => null),
      ])
      const sched = schedRes.data
      setSchedule(sched)
      setHistory(histRes.data || [])
      setCalendars(calRes.data || [])
      if (metaRes?.data?.units) setUnits(metaRes.data.units)
      if (metaRes?.data?.currencies) setCurrencies(metaRes.data.currencies)

      const proj = sched.project
      setActivityForm((prev) => ({
        ...prev,
        activity_code: `ACT-${String((sched.activities?.length || 0) + 1).padStart(3, '0')}`,
        baseline_start: proj.planned_start,
        baseline_finish: proj.planned_completion,
      }))
      setBaselineForm({
        planned_start_date: proj.planned_start,
        planned_completion_date: proj.planned_completion,
        budget_amount: proj.approved_budget_amount ?? proj.budget ?? 0,
        currency_code: proj.currency_code || 'INR',
        working_calendar_id: proj.working_calendar_id ? String(proj.working_calendar_id) : '',
        reason: '',
      })
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load project schedule details.')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleAddActivity = async (e) => {
    e.preventDefault()
    try {
      setSubmitting(true)
      setActionError(null)
      await projectsAPI.createActivity(id, {
        ...activityForm,
        planned_total_quantity: Number(activityForm.planned_total_quantity),
        budget_amount: activityForm.budget_amount === '' ? null : Number(activityForm.budget_amount),
      })
      setShowAddActivity(false)
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to create activity.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDeleteActivity = async (actId) => {
    if (!window.confirm('Delete this construction activity and any attached dependencies?')) return
    try {
      setActionError(null)
      await projectsAPI.deleteActivity(id, actId)
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to delete activity.')
    }
  }

  const handleAddDependency = async (e) => {
    e.preventDefault()
    try {
      setSubmitting(true)
      setActionError(null)
      await projectsAPI.createDependency(id, {
        predecessor_activity_id: Number(depForm.predecessor_activity_id),
        successor_activity_id: Number(depForm.successor_activity_id),
        dependency_type: 'FS',
        lag_working_days: Number(depForm.lag_working_days || 0),
        override_reason: depForm.override_reason.trim() || null,
      })
      setShowAddDep(false)
      setDepForm({ predecessor_activity_id: '', successor_activity_id: '', lag_working_days: 0, override_reason: '' })
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to create Finish-to-Start dependency.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDeleteDependency = async (depId) => {
    try {
      setActionError(null)
      await projectsAPI.deleteDependency(id, depId)
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to remove dependency.')
    }
  }

  const handleCreateBaselineRevision = async (e) => {
    e.preventDefault()
    try {
      setSubmitting(true)
      setActionError(null)
      await projectsAPI.createBaseline(id, {
        planned_start_date: baselineForm.planned_start_date,
        planned_completion_date: baselineForm.planned_completion_date,
        budget_amount: Number(baselineForm.budget_amount),
        currency_code: baselineForm.currency_code,
        working_calendar_id: baselineForm.working_calendar_id ? Number(baselineForm.working_calendar_id) : null,
        reason: baselineForm.reason.trim(),
      })
      setShowReviseBaseline(false)
      await fetchData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to create baseline revision.')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading project setup and schedule..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchData} />
  if (!schedule) return null

  const {
    project,
    working_calendar: cal,
    current_baseline: currentBaseline,
    baselines = [],
    activities = [],
    dependencies = [],
    budget_summary: budgetSummary,
    schedule_warnings: scheduleWarnings = [],
    assigned_managers: assignedManagers = [],
  } = schedule

  const currency = project.currency_code || 'INR'

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-start gap-3">
          <Link
            to="/projects"
            className="p-2 rounded-lg bg-dark-800 hover:bg-dark-700 text-gray-400 hover:text-gray-200 transition-colors border border-dark-600"
          >
            <ArrowLeft size={18} />
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h2 className="text-xl font-bold text-gray-100">{project.name}</h2>
              {project.project_code && (
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-dark-700 border border-dark-500 text-gray-300">
                  {project.project_code}
                </span>
              )}
              <StatusBadge status={project.lifecycle_status || project.status} />
              {project.has_genuine_risk ? (
                <RiskBadge risk={project.risk_level} />
              ) : (
                <span className="text-xs px-2 py-0.5 rounded-full bg-dark-700 border border-dark-600 text-gray-400">
                  Risk Not Evaluated
                </span>
              )}
            </div>
            <p className="text-xs text-gray-400 mt-1">
              {project.project_type || 'Construction'} • {project.location}
              {project.site_address ? ` (${project.site_address})` : ''} • Timezone: {project.timezone || 'Asia/Kolkata'}
            </p>
          </div>
        </div>

        {isAdmin && (
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => { setActionError(null); setShowReviseBaseline(true) }}
              className="btn-secondary btn-sm flex items-center gap-1.5"
            >
              <History size={14} /> Revise Baseline
            </button>
            <Link to="/admin/assignments" className="btn-primary btn-sm flex items-center gap-1.5">
              <UserCheck size={14} /> Manage Assignments
            </Link>
          </div>
        )}
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card space-y-2">
          <div className="flex items-center justify-between text-xs text-gray-400">
            <span>Approved Baseline</span>
            <CalendarDays size={16} className="text-accent-blue" />
          </div>
          <div className="text-lg font-bold text-gray-100">
            {currentBaseline ? `Version ${currentBaseline.version}` : 'No Formal Baseline'}
          </div>
          <div className="text-xs text-gray-400">
            {project.planned_start} → {project.planned_completion}
            {currentBaseline ? ` (${currentBaseline.planned_working_days} working days)` : ''}
          </div>
        </div>

        <div className="card space-y-2">
          <div className="flex items-center justify-between text-xs text-gray-400">
            <span>Budget Allocation ({currency})</span>
            <Wallet size={16} className="text-accent-green" />
          </div>
          <div className="text-lg font-bold text-gray-100">
            {formatCurrencyAmount(budgetSummary.approved_budget, currency)}
          </div>
          <div className="text-xs text-gray-400">
            Allocated: <span className="text-gray-200">{formatCurrencyAmount(budgetSummary.allocated_budget, currency)}</span> •{' '}
            Unallocated: <span className="text-accent-green">{formatCurrencyAmount(budgetSummary.unallocated_budget, currency)}</span>
          </div>
        </div>

        <div className="card space-y-2">
          <div className="flex items-center justify-between text-xs text-gray-400">
            <span>Working Calendar</span>
            <Clock size={16} className="text-accent-cyan" />
          </div>
          <div className="text-sm font-semibold text-gray-100 truncate">
            {cal ? cal.name : 'Default / Unlinked'}
          </div>
          <div className="text-xs text-gray-400">
            {cal ? `${cal.workdays_per_week} working days/wk • ${cal.work_hours_per_day} hrs/day` : 'Standard Mon–Sat'}
          </div>
        </div>

        <div className="card space-y-2">
          <div className="flex items-center justify-between text-xs text-gray-400">
            <span>Assigned Managers</span>
            <UserCheck size={16} className="text-accent-purple" />
          </div>
          <div className="text-sm font-semibold text-gray-100 truncate">
            {assignedManagers.length > 0
              ? assignedManagers.map((m) => m.user_full_name).join(', ')
              : project.project_manager || 'Unassigned'}
          </div>
          <div className="text-xs text-gray-400">
            {assignedManagers.length} active RBAC assignment(s)
          </div>
        </div>
      </div>

      {/* Monitoring / Forecasting Honest Status Notice */}
      <div className="card border-dark-500 bg-dark-800/70 flex items-start gap-3">
        <Info size={18} className="text-accent-blue flex-shrink-0 mt-0.5" />
        <div className="text-xs text-gray-300 space-y-1">
          <div className="font-semibold text-gray-100">Progress, Cost Expenditure & Delay Forecasting (Milestones 2–5)</div>
          <p className="text-gray-400">
            Calculated actual physical progress, weighted project progress, cumulative expenses, productivity, and remaining-duration CPM delay forecasts will populate automatically once Daily Site Reporting and the Schedule/Forecast engines are enabled in Milestones 2–5.
          </p>
        </div>
      </div>

      {/* Schedule Warnings */}
      {scheduleWarnings.length > 0 && (
        <div className="card border-amber-800/60 bg-amber-950/30 space-y-1.5">
          <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
            <AlertTriangle size={15} /> Schedule & Dependency Notices
          </div>
          <ul className="list-disc pl-5 text-xs text-amber-200/90 space-y-0.5">
            {scheduleWarnings.map((w, idx) => <li key={idx}>{w}</li>)}
          </ul>
        </div>
      )}

      {actionError && (
        <div className="p-3 rounded-lg bg-red-950/50 border border-red-900/60 text-xs text-red-300">
          {actionError}
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-dark-600 flex flex-wrap gap-2">
        {[
          { key: 'activities', label: `Activities (${activities.length})`, icon: Layers },
          { key: 'dependencies', label: `Dependencies (${dependencies.length})`, icon: GitBranch },
          { key: 'baselines', label: `Baseline History (${baselines.length})`, icon: History },
          { key: 'calendar', label: 'Working Calendar', icon: CalendarDays },
        ].map((tab) => {
          const Icon = tab.icon
          const active = activeTab === tab.key
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium border-b-2 transition-colors ${
                active
                  ? 'border-accent-blue text-accent-blue'
                  : 'border-transparent text-gray-400 hover:text-gray-200'
              }`}
            >
              <Icon size={14} /> {tab.label}
            </button>
          )
        })}
      </div>

      {/* Tab 1: Activities */}
      {activeTab === 'activities' && (
        <div className="card p-0 overflow-hidden">
          <div className="px-5 py-4 border-b border-dark-600 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-gray-100">Construction Activities</h3>
              <p className="text-xs text-gray-400">Physical quantities, units, blocks/floors/zones, baseline dates, and allocated budgets</p>
            </div>
            {isAdmin && (
              <button onClick={() => { setActionError(null); setShowAddActivity(true) }} className="btn-primary btn-sm flex items-center gap-1.5">
                <Plus size={14} /> Add Activity
              </button>
            )}
          </div>
          {activities.length === 0 ? (
            <div className="p-6 text-center text-xs text-gray-500">
              No construction activities configured yet for this project.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
                  <tr>
                    <th className="py-2.5 px-4">Code / Activity</th>
                    <th className="py-2.5 px-4">Block / Floor / Zone</th>
                    <th className="py-2.5 px-4">Planned Quantity</th>
                    <th className="py-2.5 px-4">Baseline Window</th>
                    <th className="py-2.5 px-4">Budget ({currency})</th>
                    <th className="py-2.5 px-4">Status</th>
                    {isAdmin && <th className="py-2.5 px-4 text-right">Action</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-600">
                  {activities.map((a) => (
                    <tr key={a.id} className="hover:bg-dark-700/30">
                      <td className="py-3 px-4">
                        <div className="font-semibold text-gray-200">{a.name}</div>
                        <div className="text-[11px] font-mono text-gray-500">{a.activity_code} • {a.activity_type}</div>
                      </td>
                      <td className="py-3 px-4 text-gray-400">
                        {[a.block_zone, a.floor_label, a.zone_label].filter(Boolean).join(' / ') || '-'}
                      </td>
                      <td className="py-3 px-4 font-medium text-gray-200">
                        {a.planned_total_quantity} <span className="text-gray-400">{a.unit_code}</span>
                      </td>
                      <td className="py-3 px-4 text-gray-400 whitespace-nowrap">
                        {a.baseline_start} → {a.baseline_finish} ({a.planned_working_days} wd)
                      </td>
                      <td className="py-3 px-4 text-gray-200">
                        {a.budget_amount != null ? formatCurrencyAmount(a.budget_amount, currency) : '-'}
                      </td>
                      <td className="py-3 px-4"><StatusBadge status={a.status} /></td>
                      {isAdmin && (
                        <td className="py-3 px-4 text-right">
                          <button
                            onClick={() => handleDeleteActivity(a.id)}
                            className="p-1 rounded text-gray-400 hover:text-accent-red hover:bg-dark-600"
                            title="Delete Activity"
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Dependencies */}
      {activeTab === 'dependencies' && (
        <div className="card p-0 overflow-hidden">
          <div className="px-5 py-4 border-b border-dark-600 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-gray-100">Finish-to-Start (FS) Dependencies</h3>
              <p className="text-xs text-gray-400">Circular, duplicate, self, and cross-project edges are blocked on the backend</p>
            </div>
            {isAdmin && activities.length >= 2 && (
              <button onClick={() => { setActionError(null); setShowAddDep(true) }} className="btn-primary btn-sm flex items-center gap-1.5">
                <Plus size={14} /> Add Dependency
              </button>
            )}
          </div>
          {dependencies.length === 0 ? (
            <div className="p-6 text-center text-xs text-gray-500">
              No Finish-to-Start dependencies defined yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
                  <tr>
                    <th className="py-2.5 px-4">Predecessor</th>
                    <th className="py-2.5 px-4">Type</th>
                    <th className="py-2.5 px-4">Successor</th>
                    <th className="py-2.5 px-4">Notes / Warnings</th>
                    {isAdmin && <th className="py-2.5 px-4 text-right">Remove</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-600">
                  {dependencies.map((d) => (
                    <tr key={d.id} className="hover:bg-dark-700/30">
                      <td className="py-3 px-4 font-medium text-gray-200">{d.predecessor_code} — {d.predecessor_name}</td>
                      <td className="py-3 px-4"><span className="px-2 py-0.5 rounded bg-dark-700 border border-dark-500">{d.dependency_type}</span></td>
                      <td className="py-3 px-4 font-medium text-gray-200">{d.successor_code} — {d.successor_name}</td>
                      <td className="py-3 px-4 text-xs">
                        {d.date_warning ? (
                          <span className="text-amber-300">
                            {d.date_warning}{d.override_reason ? ` (Override: ${d.override_reason})` : ''}
                          </span>
                        ) : (
                          <span className="text-gray-400">{d.override_reason || 'Dates consistent'}</span>
                        )}
                      </td>
                      {isAdmin && (
                        <td className="py-3 px-4 text-right">
                          <button onClick={() => handleDeleteDependency(d.id)} className="p-1 rounded text-gray-400 hover:text-accent-red">
                            <Trash2 size={14} />
                          </button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Baseline History */}
      {activeTab === 'baselines' && (
        <div className="card p-0 overflow-hidden">
          <div className="px-5 py-4 border-b border-dark-600 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-gray-100">Immutable Baseline Schedule History</h3>
              <p className="text-xs text-gray-400">Revisions preserve prior approved baseline records and record Admin + reason</p>
            </div>
            {isAdmin && (
              <button onClick={() => { setActionError(null); setShowReviseBaseline(true) }} className="btn-primary btn-sm flex items-center gap-1.5">
                <Plus size={14} /> New Baseline Revision
              </button>
            )}
          </div>
          {baselines.length === 0 ? (
            <div className="p-6 text-center text-xs text-gray-500">
              No baseline version records exist yet for this project.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
                  <tr>
                    <th className="py-2.5 px-4">Version</th>
                    <th className="py-2.5 px-4">Schedule Window</th>
                    <th className="py-2.5 px-4">Working Days</th>
                    <th className="py-2.5 px-4">Approved Budget</th>
                    <th className="py-2.5 px-4">Approved By</th>
                    <th className="py-2.5 px-4">Reason</th>
                    <th className="py-2.5 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-600">
                  {baselines.map((b) => (
                    <tr key={b.id} className="hover:bg-dark-700/30">
                      <td className="py-3 px-4 font-bold text-gray-100">v{b.version}</td>
                      <td className="py-3 px-4 text-gray-300">{b.planned_start_date} → {b.planned_completion_date}</td>
                      <td className="py-3 px-4 text-gray-400">{b.planned_working_days} days</td>
                      <td className="py-3 px-4 text-gray-200">{formatCurrencyAmount(b.budget_amount, b.currency_code)}</td>
                      <td className="py-3 px-4 text-gray-400">{b.approved_by_name || 'System'}</td>
                      <td className="py-3 px-4 text-gray-400">{b.reason || '-'}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${b.is_current ? 'bg-accent-green/20 text-accent-green' : 'bg-dark-700 text-gray-400'}`}>
                          {b.is_current ? 'Current' : 'Historical'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Working Calendar */}
      {activeTab === 'calendar' && (
        <div className="card space-y-4">
          <h3 className="text-sm font-semibold text-gray-100">Assigned Working Calendar</h3>
          {cal ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div><span className="text-gray-400">Calendar Name:</span> <strong className="text-gray-100">{cal.name}</strong></div>
              <div><span className="text-gray-400">Timezone:</span> <span className="text-gray-200">{cal.timezone}</span></div>
              <div><span className="text-gray-400">Working Weekdays:</span> <span className="text-gray-200">{(cal.working_weekdays || []).map((d) => DAY_NAMES[d]).join(', ')}</span></div>
              <div><span className="text-gray-400">Hours per Day:</span> <span className="text-gray-200">{cal.work_hours_per_day} hrs/day</span></div>
              <div className="md:col-span-2">
                <span className="text-gray-400 block mb-1">Configured Holidays ({(cal.holidays || []).length}):</span>
                {(cal.holidays || []).length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {cal.holidays.map((h) => (
                      <span key={h} className="px-2 py-0.5 rounded bg-dark-700 border border-dark-500 text-gray-200">{h}</span>
                    ))}
                  </div>
                ) : (
                  <span className="text-gray-500">No site/public holidays added.</span>
                )}
              </div>
            </div>
          ) : (
            <p className="text-xs text-gray-500">No working calendar explicitly linked to this project.</p>
          )}
        </div>
      )}

      {/* Legacy Prediction Log (only shown read-only if prior history exists) */}
      {history.length > 0 && (
        <div className="card p-0 overflow-hidden">
          <div className="px-5 py-4 border-b border-dark-600 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-gray-200">Recorded Forecast History</h3>
            <span className="text-xs text-gray-500">{history.length} records</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-700/50 text-gray-400 border-b border-dark-600">
                <tr>
                  <th className="py-2.5 px-4">Timestamp</th>
                  <th className="py-2.5 px-4">Predicted Delay (Days)</th>
                  <th className="py-2.5 px-4">Risk Level</th>
                  <th className="py-2.5 px-4">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-600">
                {history.map((h) => (
                  <tr key={h.id} className="hover:bg-dark-700/30">
                    <td className="py-2.5 px-4 text-gray-400">{new Date(h.created_at).toLocaleString()}</td>
                    <td className="py-2.5 px-4 font-semibold text-gray-200">{h.predicted_delay_days?.toFixed(1)} days</td>
                    <td className="py-2.5 px-4"><RiskBadge risk={h.risk_category} /></td>
                    <td className="py-2.5 px-4 text-gray-400">{h.confidence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Admin Modals */}
      <Modal isOpen={showAddActivity} onClose={() => setShowAddActivity(false)} title="Add Construction Activity" size="lg">
        <form onSubmit={handleAddActivity} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Activity Code *</label>
              <input type="text" required value={activityForm.activity_code} onChange={(e) => setActivityForm({ ...activityForm, activity_code: e.target.value })} className="input-field uppercase" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Activity Name *</label>
              <input type="text" required value={activityForm.name} onChange={(e) => setActivityForm({ ...activityForm, name: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Block</label>
              <input type="text" value={activityForm.block_zone} onChange={(e) => setActivityForm({ ...activityForm, block_zone: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Floor</label>
              <input type="text" value={activityForm.floor_label} onChange={(e) => setActivityForm({ ...activityForm, floor_label: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Zone</label>
              <input type="text" value={activityForm.zone_label} onChange={(e) => setActivityForm({ ...activityForm, zone_label: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Category</label>
              <input type="text" value={activityForm.activity_type} onChange={(e) => setActivityForm({ ...activityForm, activity_type: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Planned Quantity *</label>
              <input type="number" min="0.01" step="0.01" required value={activityForm.planned_total_quantity} onChange={(e) => setActivityForm({ ...activityForm, planned_total_quantity: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Physical Unit *</label>
              <select value={activityForm.unit_code} onChange={(e) => setActivityForm({ ...activityForm, unit_code: e.target.value })} className="select-field">
                {units.map((u) => <option key={u} value={u}>{u}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Planned Start *</label>
              <input type="date" required value={activityForm.baseline_start} onChange={(e) => setActivityForm({ ...activityForm, baseline_start: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Planned Finish *</label>
              <input type="date" required value={activityForm.baseline_finish} onChange={(e) => setActivityForm({ ...activityForm, baseline_finish: e.target.value })} className="input-field" />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs text-gray-400 mb-1">Activity Budget ({currency}, Unallocated remaining: {formatCurrencyAmount(budgetSummary.unallocated_budget, currency)})</label>
              <input type="number" min="0" step="0.01" value={activityForm.budget_amount} onChange={(e) => setActivityForm({ ...activityForm, budget_amount: e.target.value })} className="input-field" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-dark-600">
            <button type="button" onClick={() => setShowAddActivity(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={submitting} className="btn-primary">{submitting ? 'Adding...' : 'Add Activity'}</button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={showAddDep} onClose={() => setShowAddDep(false)} title="Add Finish-to-Start Dependency" size="md">
        <form onSubmit={handleAddDependency} className="space-y-4">
          <div>
            <label className="block text-xs text-gray-400 mb-1">Predecessor Activity (Finishes First) *</label>
            <select required value={depForm.predecessor_activity_id} onChange={(e) => setDepForm({ ...depForm, predecessor_activity_id: e.target.value })} className="select-field">
              <option value="">Select predecessor...</option>
              {activities.map((a) => <option key={a.id} value={a.id}>{a.activity_code} — {a.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Successor Activity (Starts After) *</label>
            <select required value={depForm.successor_activity_id} onChange={(e) => setDepForm({ ...depForm, successor_activity_id: e.target.value })} className="select-field">
              <option value="">Select successor...</option>
              {activities.map((a) => <option key={a.id} value={a.id}>{a.activity_code} — {a.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1">Date Override Reason (Optional)</label>
            <input type="text" value={depForm.override_reason} onChange={(e) => setDepForm({ ...depForm, override_reason: e.target.value })} className="input-field" placeholder="Document why dates overlap if applicable" />
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-dark-600">
            <button type="button" onClick={() => setShowAddDep(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={submitting} className="btn-primary">{submitting ? 'Saving...' : 'Create Dependency'}</button>
          </div>
        </form>
      </Modal>

      <Modal isOpen={showReviseBaseline} onClose={() => setShowReviseBaseline(false)} title="Create New Approved Baseline Revision" size="md">
        <form onSubmit={handleCreateBaselineRevision} className="space-y-4">
          <p className="text-xs text-gray-400">
            Existing baseline version history is preserved immutably. This creates a new version recording your approval and reason.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Planned Start *</label>
              <input type="date" required value={baselineForm.planned_start_date} onChange={(e) => setBaselineForm({ ...baselineForm, planned_start_date: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Planned Completion *</label>
              <input type="date" required value={baselineForm.planned_completion_date} onChange={(e) => setBaselineForm({ ...baselineForm, planned_completion_date: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Currency *</label>
              <select value={baselineForm.currency_code} onChange={(e) => setBaselineForm({ ...baselineForm, currency_code: e.target.value })} className="select-field">
                {currencies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Approved Budget *</label>
              <input type="number" min="0" step="0.01" required value={baselineForm.budget_amount} onChange={(e) => setBaselineForm({ ...baselineForm, budget_amount: e.target.value })} className="input-field" />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs text-gray-400 mb-1">Working Calendar</label>
              <select value={baselineForm.working_calendar_id} onChange={(e) => setBaselineForm({ ...baselineForm, working_calendar_id: e.target.value })} className="select-field">
                <option value="">Keep Current Calendar</option>
                {calendars.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs text-gray-400 mb-1">Revision Reason *</label>
              <textarea required minLength={3} rows={2} value={baselineForm.reason} onChange={(e) => setBaselineForm({ ...baselineForm, reason: e.target.value })} className="input-field" placeholder="e.g. Approved scope extension for Tower B foundation" />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-dark-600">
            <button type="button" onClick={() => setShowReviseBaseline(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={submitting} className="btn-primary">{submitting ? 'Creating Revision...' : 'Approve New Baseline'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
