import { useState, useEffect, useMemo } from 'react'
import { adminAPI, calendarsAPI } from '../services/api'
import { formatCurrencyAmount, getTodayIsoDate, addDaysIsoDate } from '../utils/formatters'
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Plus,
  Trash2,
  AlertTriangle,
  Building2,
  CalendarDays,
  UserCheck,
  ClipboardList,
} from 'lucide-react'

const DEFAULT_CURRENCIES = ['INR', 'USD', 'EUR', 'GBP', 'AED', 'SGD', 'AUD', 'CAD', 'JPY']
const DEFAULT_UNITS = ['m3', 'm2', 'm', 'kg', 'tonnes', 'numbers', 'units', 'lots']
const DEFAULT_PROJECT_TYPES = ['Residential', 'Commercial', 'Industrial', 'Infrastructure', 'Institutional', 'Other']
const DEFAULT_LIFECYCLE_STATUSES = ['Planning', 'Active', 'On Hold', 'Completed', 'Cancelled']

const STEPS = [
  { id: 1, title: 'Project Details', icon: Building2 },
  { id: 2, title: 'Activities & Schedule', icon: CalendarDays },
  { id: 3, title: 'Project Manager', icon: UserCheck },
  { id: 4, title: 'Review & Create', icon: ClipboardList },
]

function EditProjectForm({ initialData, onSubmit, onCancel, loading }) {
  const [calendars, setCalendars] = useState([])
  const [formData, setFormData] = useState(() => ({
    name: initialData?.name || '',
    project_code: initialData?.project_code || '',
    project_type: initialData?.project_type || 'Commercial',
    location: initialData?.location || '',
    site_address: initialData?.site_address || '',
    reference_number: initialData?.reference_number || '',
    description: initialData?.description || '',
    currency_code: initialData?.currency_code || 'INR',
    timezone: initialData?.timezone || 'Asia/Kolkata',
    approved_budget_amount: initialData?.approved_budget_amount ?? initialData?.budget ?? 0,
    planned_start: initialData?.planned_start || getTodayIsoDate(),
    planned_completion: initialData?.planned_completion || addDaysIsoDate(180),
    working_calendar_id: initialData?.working_calendar_id || '',
    lifecycle_status: initialData?.lifecycle_status || initialData?.status || 'Planning',
  }))
  const [formError, setFormError] = useState(null)

  useEffect(() => {
    calendarsAPI.getAll().then((res) => setCalendars(res.data || [])).catch(() => {})
  }, [])

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: name === 'approved_budget_amount' ? (value === '' ? '' : Number(value)) : value,
    }))
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setFormError(null)
    if (Number(formData.approved_budget_amount) < 0) {
      setFormError('Approved budget must be non-negative.')
      return
    }
    if (formData.planned_completion <= formData.planned_start) {
      setFormError('Planned completion date must be after planned start date.')
      return
    }
    const payload = {
      name: formData.name.trim(),
      project_code: formData.project_code ? formData.project_code.trim().toUpperCase() : null,
      project_type: formData.project_type,
      location: formData.location.trim(),
      site_address: formData.site_address.trim() || null,
      reference_number: formData.reference_number.trim() || null,
      description: formData.description.trim() || null,
      currency_code: formData.currency_code,
      timezone: formData.timezone,
      approved_budget_amount: Number(formData.approved_budget_amount),
      planned_start: formData.planned_start,
      planned_completion: formData.planned_completion,
      working_calendar_id: formData.working_calendar_id ? Number(formData.working_calendar_id) : null,
      lifecycle_status: formData.lifecycle_status,
    }
    onSubmit(payload)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {formError && (
        <div className="p-3 rounded-lg bg-red-950/50 border border-red-900/60 text-xs text-red-300">
          {formError}
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Project Name *</label>
          <input type="text" name="name" required value={formData.name} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Project Code</label>
          <input type="text" name="project_code" value={formData.project_code} onChange={handleChange} className="input-field uppercase" placeholder="e.g. RES-2026-01" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Construction Type</label>
          <select name="project_type" value={formData.project_type} onChange={handleChange} className="select-field">
            {DEFAULT_PROJECT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Site Location *</label>
          <input type="text" name="location" required value={formData.location} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Site Address (Optional)</label>
          <input type="text" name="site_address" value={formData.site_address} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Reference Number (Optional)</label>
          <input type="text" name="reference_number" value={formData.reference_number} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Currency *</label>
          <select name="currency_code" value={formData.currency_code} onChange={handleChange} className="select-field">
            {DEFAULT_CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Approved Budget ({formData.currency_code}) *</label>
          <input type="number" name="approved_budget_amount" min="0" step="0.01" required value={formData.approved_budget_amount} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Planned Start *</label>
          <input type="date" name="planned_start" required value={formData.planned_start} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Planned Completion *</label>
          <input type="date" name="planned_completion" required value={formData.planned_completion} onChange={handleChange} className="input-field" />
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Working Calendar</label>
          <select name="working_calendar_id" value={formData.working_calendar_id} onChange={handleChange} className="select-field">
            <option value="">Organization Default</option>
            {calendars.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.workdays_per_week}d/wk, {c.work_hours_per_day}h/d)
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Lifecycle Status *</label>
          <select name="lifecycle_status" value={formData.lifecycle_status} onChange={handleChange} className="select-field">
            {DEFAULT_LIFECYCLE_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </div>

      <div>
        <label className="block text-xs font-medium text-gray-400 mb-1">Description (Optional)</label>
        <textarea name="description" rows={2} value={formData.description} onChange={handleChange} className="input-field" />
      </div>

      <p className="text-[11px] text-gray-500">
        Note: Formal baseline date/budget revisions with revision reasons can also be created from the Project Detail Schedule view.
      </p>

      <div className="flex items-center justify-end gap-3 pt-4 border-t border-dark-600">
        <button type="button" onClick={onCancel} className="btn-secondary">Cancel</button>
        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? 'Saving...' : 'Update Project'}
        </button>
      </div>
    </form>
  )
}

export default function ProjectForm({ initialData, onSubmit, onCancel, loading }) {
  const [step, setStep] = useState(1)
  const [stepError, setStepError] = useState(null)

  const [metadata, setMetadata] = useState({
    currencies: DEFAULT_CURRENCIES,
    units: DEFAULT_UNITS,
    project_types: DEFAULT_PROJECT_TYPES,
    lifecycle_statuses: DEFAULT_LIFECYCLE_STATUSES,
  })
  const [calendars, setCalendars] = useState([])
  const [managers, setManagers] = useState([])

  // Step 1: Project Details
  const [details, setDetails] = useState(() => ({
    name: '',
    project_code: '',
    project_type: 'Residential',
    location: '',
    site_address: '',
    reference_number: '',
    description: '',
    currency_code: 'INR',
    timezone: 'Asia/Kolkata',
    approved_budget_amount: 5000000,
    planned_start: getTodayIsoDate(),
    planned_completion: addDaysIsoDate(180),
    working_calendar_id: '',
    lifecycle_status: 'Planning',
    baseline_reason: 'Initial approved project baseline',
  }))

  // Step 2: Activities & Dependencies
  const [activities, setActivities] = useState([])
  const [draftAct, setDraftAct] = useState(() => ({
    activity_code: 'ACT-001',
    name: '',
    block_zone: 'Block A',
    floor_label: 'Ground',
    zone_label: '',
    activity_type: 'CONSTRUCTION',
    planned_total_quantity: 100,
    unit_code: 'm3',
    budget_amount: '',
    baseline_start: getTodayIsoDate(),
    baseline_finish: addDaysIsoDate(30),
  }))

  const [dependencies, setDependencies] = useState([])
  const [draftDep, setDraftDep] = useState({
    predecessor_key: '',
    successor_key: '',
    override_reason: '',
  })

  // Step 3: PM Assignment
  const [selectedPmId, setSelectedPmId] = useState('')

  useEffect(() => {
    if (initialData) return
    Promise.all([
      calendarsAPI.getMetadata().catch(() => null),
      calendarsAPI.getAll().catch(() => ({ data: [] })),
      adminAPI.getUsers({ role: 'PROJECT_MANAGER', is_active: true }).catch(() => ({ data: [] })),
    ]).then(([metaRes, calRes, usersRes]) => {
      if (metaRes?.data) {
        setMetadata(metaRes.data)
      }
      const cals = calRes?.data || []
      setCalendars(cals)
      const defCal = cals.find((c) => c.is_default) || cals[0]
      if (defCal) {
        setDetails((prev) => ({
          ...prev,
          working_calendar_id: prev.working_calendar_id || String(defCal.id),
          timezone: defCal.timezone || prev.timezone,
        }))
      }
      setManagers(usersRes?.data || [])
    })
  }, [initialData])

  const budgetSummary = useMemo(() => {
    const approved = Number(details.approved_budget_amount || 0)
    const allocated = activities.reduce((sum, a) => sum + (a.budget_amount !== '' && a.budget_amount != null ? Number(a.budget_amount) : 0), 0)
    return {
      approved,
      allocated,
      unallocated: approved - allocated,
      exceeds: allocated > approved,
    }
  }, [details.approved_budget_amount, activities])

  const scheduleWarnings = useMemo(() => {
    const warnings = []
    for (const act of activities) {
      if (act.baseline_start < details.planned_start || act.baseline_finish > details.planned_completion) {
        warnings.push(`Activity ${act.activity_code} dates extend beyond the project start/completion window.`)
      }
    }
    const actByCode = Object.fromEntries(activities.map((a) => [a.activity_code, a]))
    for (const dep of dependencies) {
      const pred = actByCode[dep.predecessor_key]
      const succ = actByCode[dep.successor_key]
      if (pred && succ && succ.baseline_start < pred.baseline_finish) {
        warnings.push(
          `FS contradiction: ${succ.name} starts (${succ.baseline_start}) before ${pred.name} finishes (${pred.baseline_finish}).`
        )
      }
    }
    if (details.lifecycle_status === 'Active' && !selectedPmId) {
      warnings.push('Active status requires an eligible Project Manager assignment.')
    }
    return warnings
  }, [activities, dependencies, details.planned_start, details.planned_completion, details.lifecycle_status, selectedPmId])

  if (initialData) {
    return <EditProjectForm initialData={initialData} onSubmit={onSubmit} onCancel={onCancel} loading={loading} />
  }

  const handleDetailChange = (e) => {
    const { name, value } = e.target
    setDetails((prev) => ({
      ...prev,
      [name]: name === 'approved_budget_amount' ? (value === '' ? '' : Number(value)) : value,
    }))
  }

  const handleAddActivity = () => {
    setStepError(null)
    const code = (draftAct.activity_code || '').trim().toUpperCase()
    if (!code || !draftAct.name.trim()) {
      setStepError('Activity code and name are required.')
      return
    }
    if (activities.some((a) => a.activity_code === code)) {
      setStepError(`Activity code "${code}" is already added.`)
      return
    }
    if (Number(draftAct.planned_total_quantity) <= 0) {
      setStepError('Planned quantity must be greater than zero.')
      return
    }
    if (draftAct.baseline_finish < draftAct.baseline_start) {
      setStepError('Activity finish date cannot precede start date.')
      return
    }
    const newBudget = draftAct.budget_amount === '' ? null : Number(draftAct.budget_amount)
    if (newBudget !== null && newBudget < 0) {
      setStepError('Activity budget cannot be negative.')
      return
    }
    if (newBudget !== null && budgetSummary.allocated + newBudget > budgetSummary.approved) {
      setStepError('Adding this activity would exceed the approved project budget.')
      return
    }

    const nextList = [
      ...activities,
      {
        ...draftAct,
        client_key: code,
        activity_code: code,
        name: draftAct.name.trim(),
        planned_total_quantity: Number(draftAct.planned_total_quantity),
        budget_amount: newBudget,
        sort_order: activities.length + 1,
      },
    ]
    setActivities(nextList)
    setDraftAct({
      ...draftAct,
      activity_code: `ACT-${String(nextList.length + 1).padStart(3, '0')}`,
      name: '',
      budget_amount: '',
    })
  }

  const handleRemoveActivity = (code) => {
    setActivities((prev) => prev.filter((a) => a.activity_code !== code))
    setDependencies((prev) => prev.filter((d) => d.predecessor_key !== code && d.successor_key !== code))
  }

  const handleAddDependency = () => {
    setStepError(null)
    const { predecessor_key, successor_key, override_reason } = draftDep
    if (!predecessor_key || !successor_key) {
      setStepError('Select both predecessor and successor activities.')
      return
    }
    if (predecessor_key === successor_key) {
      setStepError('An activity cannot depend on itself.')
      return
    }
    if (dependencies.some((d) => d.predecessor_key === predecessor_key && d.successor_key === successor_key)) {
      setStepError('This Finish-to-Start dependency already exists.')
      return
    }

    // Check cycle via BFS on client edge list
    const adj = {}
    for (const d of dependencies) {
      if (!adj[d.predecessor_key]) adj[d.predecessor_key] = []
      adj[d.predecessor_key].push(d.successor_key)
    }
    const queue = [successor_key]
    const visited = new Set()
    while (queue.length > 0) {
      const cur = queue.shift()
      if (cur === predecessor_key) {
        setStepError(`Adding ${predecessor_key} -> ${successor_key} creates a circular dependency.`)
        return
      }
      if (visited.has(cur)) continue
      visited.add(cur)
      for (const nxt of adj[cur] || []) queue.push(nxt)
    }

    setDependencies((prev) => [
      ...prev,
      {
        predecessor_key,
        successor_key,
        dependency_type: 'FS',
        lag_working_days: 0,
        override_reason: override_reason.trim() || null,
      },
    ])
    setDraftDep({ predecessor_key: '', successor_key: '', override_reason: '' })
  }

  const validateStep = (targetStep) => {
    setStepError(null)
    if (step === 1 && targetStep > 1) {
      if (!details.name.trim() || !details.project_code.trim() || !details.location.trim()) {
        setStepError('Project Name, Project Code, and Site Location are required.')
        return false
      }
      if (Number(details.approved_budget_amount) < 0 || details.approved_budget_amount === '') {
        setStepError('Approved budget must be non-negative.')
        return false
      }
      if (details.planned_completion <= details.planned_start) {
        setStepError('Planned completion date must be after planned start date.')
        return false
      }
    }
    if (step === 2 && targetStep > 2 && budgetSummary.exceeds) {
      setStepError('Total allocated activity budgets cannot exceed the approved project budget.')
      return false
    }
    if (step === 3 && targetStep > 3) {
      if (details.lifecycle_status === 'Active' && !selectedPmId) {
        setStepError('Select an eligible Project Manager or keep Lifecycle Status as "Planning".')
        return false
      }
    }
    return true
  }

  const handleFinalSubmit = () => {
    setStepError(null)
    if (details.lifecycle_status === 'Active' && !selectedPmId) {
      setStepError('Select an active Project Manager before activating the project.')
      return
    }
    const payload = {
      name: details.name.trim(),
      project_code: details.project_code.trim().toUpperCase(),
      project_type: details.project_type,
      location: details.location.trim(),
      description: details.description.trim() || null,
      site_address: details.site_address.trim() || null,
      reference_number: details.reference_number.trim() || null,
      currency_code: details.currency_code,
      timezone: details.timezone,
      approved_budget_amount: Number(details.approved_budget_amount),
      planned_start: details.planned_start,
      planned_completion: details.planned_completion,
      working_calendar_id: details.working_calendar_id ? Number(details.working_calendar_id) : null,
      lifecycle_status: details.lifecycle_status,
      project_manager_user_id: selectedPmId ? Number(selectedPmId) : null,
      baseline_reason: details.baseline_reason.trim() || 'Initial approved project baseline',
      activities: activities.map((a) => ({
        client_key: a.client_key,
        activity_code: a.activity_code,
        name: a.name,
        block_zone: a.block_zone || null,
        floor_label: a.floor_label || null,
        zone_label: a.zone_label || null,
        activity_type: a.activity_type,
        planned_total_quantity: Number(a.planned_total_quantity),
        unit_code: a.unit_code,
        budget_amount: a.budget_amount,
        baseline_start: a.baseline_start,
        baseline_finish: a.baseline_finish,
        sort_order: a.sort_order,
        status: 'Planned',
        is_milestone: false,
      })),
      dependencies,
    }
    onSubmit(payload)
  }

  const selectedCalendar = calendars.find((c) => String(c.id) === String(details.working_calendar_id))
  const selectedManager = managers.find((m) => String(m.id) === String(selectedPmId))

  return (
    <div className="space-y-5">
      {/* Stepper Header */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {STEPS.map((s) => {
          const Icon = s.icon
          const active = step === s.id
          const done = step > s.id
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => {
                if (s.id < step || validateStep(s.id)) setStep(s.id)
              }}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-left text-xs transition-colors ${
                active
                  ? 'bg-accent-blue/15 border-accent-blue text-accent-blue font-semibold'
                  : done
                    ? 'bg-dark-700 border-dark-500 text-gray-200'
                    : 'bg-dark-800 border-dark-600 text-gray-500'
              }`}
            >
              {done ? <CheckCircle2 size={14} className="text-accent-green flex-shrink-0" /> : <Icon size={14} className="flex-shrink-0" />}
              <span className="truncate">{s.id}. {s.title}</span>
            </button>
          )
        })}
      </div>

      {stepError && (
        <div className="p-3 rounded-lg bg-red-950/50 border border-red-900/60 text-xs text-red-300 flex items-center gap-2">
          <AlertTriangle size={15} className="flex-shrink-0" />
          <span>{stepError}</span>
        </div>
      )}

      {/* Step 1: Project Details */}
      {step === 1 && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Project Name *</label>
              <input type="text" name="name" value={details.name} onChange={handleDetailChange} className="input-field" placeholder="e.g. Residential Building A" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Project Code *</label>
              <input type="text" name="project_code" value={details.project_code} onChange={handleDetailChange} className="input-field uppercase" placeholder="e.g. RBA-2026" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Construction Type *</label>
              <select name="project_type" value={details.project_type} onChange={handleDetailChange} className="select-field">
                {metadata.project_types.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Site Location *</label>
              <input type="text" name="location" value={details.location} onChange={handleDetailChange} className="input-field" placeholder="e.g. Pune, Maharashtra" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Currency *</label>
              <select name="currency_code" value={details.currency_code} onChange={handleDetailChange} className="select-field">
                {metadata.currencies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Approved Budget ({details.currency_code}) *</label>
              <input type="number" name="approved_budget_amount" min="0" step="0.01" value={details.approved_budget_amount} onChange={handleDetailChange} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Planned Start Date *</label>
              <input type="date" name="planned_start" value={details.planned_start} onChange={handleDetailChange} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Planned Completion Date *</label>
              <input type="date" name="planned_completion" value={details.planned_completion} onChange={handleDetailChange} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Working Calendar *</label>
              <select name="working_calendar_id" value={details.working_calendar_id} onChange={handleDetailChange} className="select-field">
                <option value="">Organization Default (Mon-Sat)</option>
                {calendars.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.workdays_per_week}d/wk, {c.work_hours_per_day}h/d)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Initial Lifecycle Status *</label>
              <select name="lifecycle_status" value={details.lifecycle_status} onChange={handleDetailChange} className="select-field">
                {metadata.lifecycle_statuses.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Site Address (Optional)</label>
              <input type="text" name="site_address" value={details.site_address} onChange={handleDetailChange} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-400 mb-1">Reference Number (Optional)</label>
              <input type="text" name="reference_number" value={details.reference_number} onChange={handleDetailChange} className="input-field" placeholder="Contract / Tender Ref" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Project Description (Optional)</label>
            <textarea name="description" rows={2} value={details.description} onChange={handleDetailChange} className="input-field" placeholder="Scope overview..." />
          </div>
        </div>
      )}

      {/* Step 2: Activities & Dependencies */}
      {step === 2 && (
        <div className="space-y-4">
          {/* Live Budget Allocation Bar */}
          <div className="p-3 rounded-lg bg-dark-900 border border-dark-600 grid grid-cols-3 gap-3 text-xs">
            <div>
              <span className="text-gray-400 block">Approved Budget</span>
              <span className="font-semibold text-gray-100">{formatCurrencyAmount(budgetSummary.approved, details.currency_code)}</span>
            </div>
            <div>
              <span className="text-gray-400 block">Allocated to Activities</span>
              <span className={`font-semibold ${budgetSummary.exceeds ? 'text-accent-red' : 'text-accent-blue'}`}>
                {formatCurrencyAmount(budgetSummary.allocated, details.currency_code)}
              </span>
            </div>
            <div>
              <span className="text-gray-400 block">Unallocated Reserve</span>
              <span className={`font-semibold ${budgetSummary.unallocated < 0 ? 'text-accent-red' : 'text-accent-green'}`}>
                {formatCurrencyAmount(budgetSummary.unallocated, details.currency_code)}
              </span>
            </div>
          </div>

          {/* Add Activity Form */}
          <div className="p-3 rounded-lg bg-dark-900/60 border border-dark-600 space-y-3">
            <h4 className="text-xs font-semibold text-gray-200">Add Construction Activity</h4>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Code *</label>
                <input type="text" value={draftAct.activity_code} onChange={(e) => setDraftAct({ ...draftAct, activity_code: e.target.value })} className="input-field text-xs py-1.5 uppercase" />
              </div>
              <div className="col-span-2 sm:col-span-3">
                <label className="block text-[11px] text-gray-400 mb-1">Activity Name *</label>
                <input type="text" value={draftAct.name} onChange={(e) => setDraftAct({ ...draftAct, name: e.target.value })} className="input-field text-xs py-1.5" placeholder="e.g. Foundation Concrete" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Block</label>
                <input type="text" value={draftAct.block_zone} onChange={(e) => setDraftAct({ ...draftAct, block_zone: e.target.value })} className="input-field text-xs py-1.5" placeholder="Block A" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Floor</label>
                <input type="text" value={draftAct.floor_label} onChange={(e) => setDraftAct({ ...draftAct, floor_label: e.target.value })} className="input-field text-xs py-1.5" placeholder="Ground" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Zone</label>
                <input type="text" value={draftAct.zone_label} onChange={(e) => setDraftAct({ ...draftAct, zone_label: e.target.value })} className="input-field text-xs py-1.5" placeholder="North Wing" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Category</label>
                <input type="text" value={draftAct.activity_type} onChange={(e) => setDraftAct({ ...draftAct, activity_type: e.target.value })} className="input-field text-xs py-1.5" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Planned Qty *</label>
                <input type="number" min="0.01" step="0.01" value={draftAct.planned_total_quantity} onChange={(e) => setDraftAct({ ...draftAct, planned_total_quantity: e.target.value })} className="input-field text-xs py-1.5" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Unit *</label>
                <select value={draftAct.unit_code} onChange={(e) => setDraftAct({ ...draftAct, unit_code: e.target.value })} className="select-field text-xs py-1.5">
                  {metadata.units.map((u) => <option key={u} value={u}>{u}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Start Date *</label>
                <input type="date" value={draftAct.baseline_start} onChange={(e) => setDraftAct({ ...draftAct, baseline_start: e.target.value })} className="input-field text-xs py-1.5" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Finish Date *</label>
                <input type="date" value={draftAct.baseline_finish} onChange={(e) => setDraftAct({ ...draftAct, baseline_finish: e.target.value })} className="input-field text-xs py-1.5" />
              </div>
              <div className="col-span-2">
                <label className="block text-[11px] text-gray-400 mb-1">Activity Budget ({details.currency_code}, Optional)</label>
                <input type="number" min="0" step="0.01" value={draftAct.budget_amount} onChange={(e) => setDraftAct({ ...draftAct, budget_amount: e.target.value })} className="input-field text-xs py-1.5" placeholder="Optional allocation" />
              </div>
              <div className="col-span-2 flex items-end">
                <button type="button" onClick={handleAddActivity} className="btn-secondary btn-sm w-full flex items-center justify-center gap-1.5">
                  <Plus size={14} /> Add Activity
                </button>
              </div>
            </div>
          </div>

          {/* Added Activities Table */}
          {activities.length > 0 && (
            <div className="overflow-x-auto border border-dark-600 rounded-lg">
              <table className="w-full text-left text-xs">
                <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
                  <tr>
                    <th className="py-2 px-3">Code / Activity</th>
                    <th className="py-2 px-3">Block / Floor / Zone</th>
                    <th className="py-2 px-3">Qty & Unit</th>
                    <th className="py-2 px-3">Dates</th>
                    <th className="py-2 px-3">Budget</th>
                    <th className="py-2 px-3 text-right">Remove</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-600">
                  {activities.map((a) => (
                    <tr key={a.activity_code}>
                      <td className="py-2 px-3 font-medium text-gray-200">{a.activity_code} — {a.name}</td>
                      <td className="py-2 px-3 text-gray-400">{[a.block_zone, a.floor_label, a.zone_label].filter(Boolean).join(' / ') || '-'}</td>
                      <td className="py-2 px-3 text-gray-200">{a.planned_total_quantity} {a.unit_code}</td>
                      <td className="py-2 px-3 text-gray-400">{a.baseline_start} → {a.baseline_finish}</td>
                      <td className="py-2 px-3 text-gray-300">{a.budget_amount != null ? formatCurrencyAmount(a.budget_amount, details.currency_code) : '-'}</td>
                      <td className="py-2 px-3 text-right">
                        <button type="button" onClick={() => handleRemoveActivity(a.activity_code)} className="text-gray-400 hover:text-accent-red">
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Finish-to-Start Dependencies */}
          {activities.length >= 2 && (
            <div className="p-3 rounded-lg bg-dark-900/60 border border-dark-600 space-y-2.5">
              <h4 className="text-xs font-semibold text-gray-200">Finish-to-Start (FS) Dependencies</h4>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <select value={draftDep.predecessor_key} onChange={(e) => setDraftDep({ ...draftDep, predecessor_key: e.target.value })} className="select-field text-xs py-1.5">
                  <option value="">Predecessor (Finishes First)...</option>
                  {activities.map((a) => <option key={a.activity_code} value={a.activity_code}>{a.activity_code}: {a.name}</option>)}
                </select>
                <select value={draftDep.successor_key} onChange={(e) => setDraftDep({ ...draftDep, successor_key: e.target.value })} className="select-field text-xs py-1.5">
                  <option value="">Successor (Starts After)...</option>
                  {activities.map((a) => <option key={a.activity_code} value={a.activity_code}>{a.activity_code}: {a.name}</option>)}
                </select>
                <button type="button" onClick={handleAddDependency} className="btn-secondary btn-sm">Link (FS)</button>
              </div>
              {dependencies.length > 0 && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {dependencies.map((d) => (
                    <span key={`${d.predecessor_key}-${d.successor_key}`} className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-dark-700 border border-dark-500 text-xs text-gray-200">
                      {d.predecessor_key} -&gt; {d.successor_key} (FS)
                      <button
                        type="button"
                        onClick={() => setDependencies((prev) => prev.filter((x) => !(x.predecessor_key === d.predecessor_key && x.successor_key === d.successor_key)))}
                        className="text-gray-400 hover:text-accent-red"
                      >
                        ×
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Step 3: Project Manager Assignment */}
      {step === 3 && (
        <div className="space-y-4">
          <div className="p-3 rounded-lg bg-dark-900 border border-dark-600 text-xs text-gray-400">
            Select an eligible active Project Manager from your organization. Draft projects in <strong className="text-gray-200">Planning</strong> status may remain unassigned initially; switching to <strong className="text-gray-200">Active</strong> requires an assigned manager.
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Responsible Project Manager</label>
            <select value={selectedPmId} onChange={(e) => setSelectedPmId(e.target.value)} className="select-field">
              <option value="">-- Leave Unassigned (Draft / Planning Only) --</option>
              {managers.map((m) => (
                <option key={m.id} value={m.id}>{m.full_name} ({m.email})</option>
              ))}
            </select>
          </div>

          {managers.length === 0 && (
            <p className="text-xs text-accent-amber">
              No active Project Manager accounts found in your organization yet. Create one under User Management or keep status as Planning.
            </p>
          )}

          {selectedManager && (
            <div className="p-3 rounded-lg bg-accent-blue/10 border border-accent-blue/40 text-xs space-y-1">
              <div className="font-semibold text-gray-100">Selected Assignment</div>
              <div className="text-gray-300">Manager: {selectedManager.full_name} ({selectedManager.email})</div>
              <div className="text-gray-400">Role: {selectedManager.role} | Active Account</div>
            </div>
          )}
        </div>
      )}

      {/* Step 4: Review & Create */}
      {step === 4 && (
        <div className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3 rounded-lg bg-dark-900 border border-dark-600">
            <div><span className="text-gray-400">Project:</span> <strong className="text-gray-100">{details.name} ({details.project_code.toUpperCase()})</strong></div>
            <div><span className="text-gray-400">Type & Location:</span> <span className="text-gray-200">{details.project_type} • {details.location}</span></div>
            <div><span className="text-gray-400">Approved Budget:</span> <strong className="text-accent-green">{formatCurrencyAmount(details.approved_budget_amount, details.currency_code)}</strong></div>
            <div><span className="text-gray-400">Lifecycle Status:</span> <span className="text-gray-200">{details.lifecycle_status}</span></div>
            <div><span className="text-gray-400">Baseline Schedule (v1):</span> <span className="text-gray-200">{details.planned_start} → {details.planned_completion}</span></div>
            <div><span className="text-gray-400">Working Calendar:</span> <span className="text-gray-200">{selectedCalendar ? selectedCalendar.name : 'Organization Default'}</span></div>
            <div className="sm:col-span-2">
              <span className="text-gray-400">Assigned Manager:</span>{' '}
              <span className="text-gray-200">{selectedManager ? `${selectedManager.full_name} (${selectedManager.email})` : 'Unassigned (Planning)'}</span>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3 p-3 rounded-lg bg-dark-900 border border-dark-600">
            <div><span className="text-gray-400 block">Activities</span><strong className="text-gray-100">{activities.length}</strong></div>
            <div><span className="text-gray-400 block">Dependencies (FS)</span><strong className="text-gray-100">{dependencies.length}</strong></div>
            <div><span className="text-gray-400 block">Allocated / Unallocated</span><strong className="text-gray-100">{formatCurrencyAmount(budgetSummary.allocated, details.currency_code)} / {formatCurrencyAmount(budgetSummary.unallocated, details.currency_code)}</strong></div>
          </div>

          {scheduleWarnings.length > 0 && (
            <div className="p-3 rounded-lg bg-amber-950/40 border border-amber-800/60 space-y-1 text-amber-200">
              <div className="font-semibold flex items-center gap-1.5"><AlertTriangle size={14} /> Schedule Warnings</div>
              <ul className="list-disc pl-5 space-y-0.5">
                {scheduleWarnings.map((w, i) => <li key={i}>{w}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Footer Controls */}
      <div className="flex items-center justify-between pt-4 border-t border-dark-600">
        <div>
          {step > 1 ? (
            <button type="button" onClick={() => setStep(step - 1)} className="btn-secondary btn-sm flex items-center gap-1">
              <ChevronLeft size={14} /> Back
            </button>
          ) : (
            <button type="button" onClick={onCancel} className="btn-secondary btn-sm">Cancel</button>
          )}
        </div>
        <div className="flex items-center gap-2">
          {step < 4 ? (
            <button
              type="button"
              onClick={() => {
                if (validateStep(step + 1)) setStep(step + 1)
              }}
              className="btn-primary btn-sm flex items-center gap-1"
            >
              Next <ChevronRight size={14} />
            </button>
          ) : (
            <button type="button" onClick={handleFinalSubmit} disabled={loading} className="btn-primary btn-sm">
              {loading ? 'Creating Project...' : 'Confirm & Create Project'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
