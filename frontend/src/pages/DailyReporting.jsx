import { useState, useEffect, useMemo, useCallback } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { dailyReportsAPI, projectsAPI } from '../services/api'
import { useAuth } from '../context/useAuth'
import { formatCurrencyAmount, getTodayIsoDate } from '../utils/formatters'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import {
  ClipboardCheck,
  Plus,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  Send,
  Save,
  Info,
  Lock,
} from 'lucide-react'

const DEFAULT_META = {
  weather_conditions: ['Clear', 'Cloudy', 'Rain', 'Extreme Heat', 'High Wind', 'Other'],
  material_availability_statuses: ['SUFFICIENT', 'LOW', 'SHORTAGE'],
  material_units: ['m3', 'm2', 'm', 'kg', 'tonnes', 'bags', 'litres', 'numbers', 'units', 'lots'],
  delay_event_categories: [
    'WORKFORCE_SHORTAGE',
    'EQUIPMENT_BREAKDOWN',
    'MATERIAL_SHORTAGE',
    'WEATHER',
    'DESIGN_CHANGE',
    'APPROVAL_DELAY',
    'SITE_ACCESS',
    'REWORK',
    'OTHER',
  ],
  expense_categories: ['LABOUR', 'MATERIALS', 'EQUIPMENT', 'SUBCONTRACTOR', 'TRANSPORTATION', 'OTHER'],
}

export default function DailyReporting() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const editReportId = searchParams.get('reportId')

  const [projects, setProjects] = useState([])
  const [metadata, setMetadata] = useState(DEFAULT_META)
  const [projectActivities, setProjectActivities] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [formError, setFormError] = useState(null)
  const [saveMessage, setSaveMessage] = useState(null)

  const [existingReport, setExistingReport] = useState(null)
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [reportDate, setReportDate] = useState(() => getTodayIsoDate())
  const [noWorkPerformed, setNoWorkPerformed] = useState(false)
  const [noWorkReason, setNoWorkReason] = useState('')
  const [generalRemarks, setGeneralRemarks] = useState('')

  // Weather
  const [weatherCondition, setWeatherCondition] = useState('Clear')
  const [rainfallMm, setRainfallMm] = useState('')
  const [weatherStoppageHours, setWeatherStoppageHours] = useState('')

  // Child sections
  const [activityRows, setActivityRows] = useState([])
  const [workforce, setWorkforce] = useState({
    workers_present: '',
    skilled_workers_present: '',
    unskilled_workers_present: '',
    actual_work_hours: '',
    overtime_hours: '',
    remarks: '',
  })
  const [equipmentRows, setEquipmentRows] = useState([])
  const [materialRows, setMaterialRows] = useState([])
  const [delayRows, setDelayRows] = useState([])
  const [expenseRows, setExpenseRows] = useState([])

  const selectedProject = useMemo(
    () => projects.find((p) => String(p.id) === String(selectedProjectId)) || null,
    [projects, selectedProjectId]
  )

  const isLocked = Boolean(
    existingReport && existingReport.status !== 'DRAFT' && existingReport.status !== 'RETURNED'
  )

  const loadActivitiesForProject = useCallback(async (projId) => {
    if (!projId) {
      setProjectActivities([])
      return
    }
    try {
      const res = await projectsAPI.getActivities(projId)
      setProjectActivities(res.data?.activities || [])
    } catch {
      setProjectActivities([])
    }
  }, [])

  const hydrateFromReport = useCallback((rep) => {
    setExistingReport(rep)
    setSelectedProjectId(String(rep.project_id))
    setReportDate(rep.report_date)
    setNoWorkPerformed(Boolean(rep.no_work_performed))
    setNoWorkReason(rep.no_work_reason || '')
    setGeneralRemarks(rep.general_remarks || '')
    setWeatherCondition(rep.weather_condition || 'Clear')
    setRainfallMm(rep.rainfall_mm ?? '')
    setWeatherStoppageHours(rep.weather_stoppage_hours ?? '')

    setActivityRows(
      (rep.activity_progress || []).map((a) => ({
        activity_id: String(a.activity_id),
        completed_quantity_today: String(a.completed_quantity_today),
        work_hours: a.work_hours ?? '',
        remarks: a.remarks || '',
      }))
    )

    if (rep.workforce_observation) {
      setWorkforce({
        workers_present: String(rep.workforce_observation.workers_present ?? ''),
        skilled_workers_present: rep.workforce_observation.skilled_workers_present ?? '',
        unskilled_workers_present: rep.workforce_observation.unskilled_workers_present ?? '',
        actual_work_hours: rep.workforce_observation.actual_work_hours ?? '',
        overtime_hours: rep.workforce_observation.overtime_hours ?? '',
        remarks: rep.workforce_observation.remarks || '',
      })
    } else {
      setWorkforce({
        workers_present: '',
        skilled_workers_present: '',
        unskilled_workers_present: '',
        actual_work_hours: '',
        overtime_hours: '',
        remarks: '',
      })
    }

    setEquipmentRows(
      (rep.equipment_observations || []).map((e) => ({
        equipment_type: e.equipment_type,
        required_count: e.required_count ?? '',
        available_count: String(e.available_count),
        operating_hours: e.operating_hours ?? '',
        downtime_hours: e.downtime_hours ?? '',
        breakdown_count: String(e.breakdown_count ?? 0),
        remarks: e.remarks || '',
      }))
    )

    setMaterialRows(
      (rep.material_observations || []).map((m) => ({
        material_name: m.material_name,
        quantity_received: String(m.quantity_received),
        quantity_consumed: String(m.quantity_consumed),
        closing_stock: m.closing_stock ?? '',
        unit_code: m.unit_code,
        availability_status: m.availability_status,
        remarks: m.remarks || '',
      }))
    )

    setDelayRows(
      (rep.delay_events || []).map((d) => ({
        activity_id: d.activity_id ? String(d.activity_id) : '',
        category: d.category,
        description: d.description,
        duration_hours: String(d.duration_hours),
        resolved: Boolean(d.resolved),
      }))
    )

    setExpenseRows(
      (rep.expense_entries || []).map((ex) => ({
        expense_category: ex.expense_category,
        description: ex.description,
        amount: ex.amount_decimal || String(ex.amount),
        activity_id: ex.activity_id ? String(ex.activity_id) : '',
        vendor_name: ex.vendor_name || '',
        reference_number: ex.reference_number || '',
      }))
    )
  }, [])

  const init = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const [projRes, metaRes] = await Promise.all([
        projectsAPI.getAll(),
        dailyReportsAPI.getMetadata().catch(() => ({ data: DEFAULT_META })),
      ])
      const projs = projRes.data || []
      setProjects(projs)
      if (metaRes?.data) setMetadata(metaRes.data)

      if (editReportId) {
        const repRes = await dailyReportsAPI.getById(editReportId)
        hydrateFromReport(repRes.data)
        await loadActivitiesForProject(repRes.data.project_id)
      } else {
        const defaultProjId = searchParams.get('projectId') || (projs[0] ? String(projs[0].id) : '')
        setSelectedProjectId(defaultProjId)
        if (defaultProjId) {
          await loadActivitiesForProject(defaultProjId)
        }
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load daily reporting workspace.')
    } finally {
      setLoading(false)
    }
  }, [editReportId, searchParams, hydrateFromReport, loadActivitiesForProject])

  useEffect(() => {
    init()
  }, [init])

  const handleProjectChange = async (newProjId) => {
    setSelectedProjectId(newProjId)
    setExistingReport(null)
    setActivityRows([])
    setDelayRows([])
    setExpenseRows([])
    setFormError(null)
    setSaveMessage(null)
    await loadActivitiesForProject(newProjId)
  }

  const previewExpenseTotal = useMemo(() => {
    return expenseRows.reduce((sum, r) => {
      const val = Number(r.amount || 0)
      return sum + (Number.isFinite(val) && val > 0 ? val : 0)
    }, 0)
  }, [expenseRows])

  const buildPayload = (submitNow) => {
    const cleanWorkforce =
      workforce.workers_present !== ''
        ? {
            workers_present: Number(workforce.workers_present),
            skilled_workers_present:
              workforce.skilled_workers_present !== '' ? Number(workforce.skilled_workers_present) : null,
            unskilled_workers_present:
              workforce.unskilled_workers_present !== '' ? Number(workforce.unskilled_workers_present) : null,
            actual_work_hours: workforce.actual_work_hours !== '' ? Number(workforce.actual_work_hours) : null,
            overtime_hours: workforce.overtime_hours !== '' ? Number(workforce.overtime_hours) : null,
            remarks: workforce.remarks.trim() || null,
          }
        : null

    const common = {
      general_remarks: generalRemarks.trim() || null,
      no_work_performed: noWorkPerformed,
      no_work_reason: noWorkPerformed ? noWorkReason.trim() : null,
      weather_condition: weatherCondition || null,
      rainfall_mm: rainfallMm !== '' ? Number(rainfallMm) : null,
      weather_stoppage_hours: weatherStoppageHours !== '' ? Number(weatherStoppageHours) : null,
      activity_progress: noWorkPerformed
        ? []
        : activityRows
            .filter((r) => r.activity_id)
            .map((r) => ({
              activity_id: Number(r.activity_id),
              completed_quantity_today: Number(r.completed_quantity_today || 0),
              work_hours: r.work_hours !== '' ? Number(r.work_hours) : null,
              remarks: r.remarks.trim() || null,
            })),
      workforce_observation: cleanWorkforce,
      equipment_observations: equipmentRows
        .filter((e) => e.equipment_type.trim())
        .map((e) => ({
          equipment_type: e.equipment_type.trim(),
          required_count: e.required_count !== '' ? Number(e.required_count) : null,
          available_count: Number(e.available_count || 0),
          operating_hours: e.operating_hours !== '' ? Number(e.operating_hours) : null,
          downtime_hours: e.downtime_hours !== '' ? Number(e.downtime_hours) : null,
          breakdown_count: Number(e.breakdown_count || 0),
          remarks: e.remarks.trim() || null,
        })),
      material_observations: materialRows
        .filter((m) => m.material_name.trim())
        .map((m) => ({
          material_name: m.material_name.trim(),
          quantity_received: Number(m.quantity_received || 0),
          quantity_consumed: Number(m.quantity_consumed || 0),
          closing_stock: m.closing_stock !== '' ? Number(m.closing_stock) : null,
          unit_code: m.unit_code,
          availability_status: m.availability_status,
          remarks: m.remarks.trim() || null,
        })),
      delay_events: delayRows
        .filter((d) => d.description.trim())
        .map((d) => ({
          activity_id: d.activity_id ? Number(d.activity_id) : null,
          category: d.category,
          description: d.description.trim(),
          duration_hours: Number(d.duration_hours || 0),
          resolved: Boolean(d.resolved),
        })),
      expense_entries: expenseRows
        .filter((ex) => ex.description.trim() && Number(ex.amount) > 0)
        .map((ex) => ({
          expense_category: ex.expense_category,
          description: ex.description.trim(),
          amount: String(ex.amount),
          activity_id: ex.activity_id ? Number(ex.activity_id) : null,
          vendor_name: ex.vendor_name.trim() || null,
          reference_number: ex.reference_number.trim() || null,
        })),
    }

    if (existingReport) {
      return {
        ...common,
        expected_version: existingReport.version,
      }
    }

    return {
      ...common,
      project_id: Number(selectedProjectId),
      report_date: reportDate,
      submit_now: submitNow,
    }
  }

  const handleSaveOrSubmit = async (submitNow) => {
    setFormError(null)
    setSaveMessage(null)

    if (!selectedProjectId) {
      setFormError('Select an assigned project first.')
      return
    }
    if (noWorkPerformed && noWorkReason.trim().length < 3) {
      setFormError('Explain why no work was performed today.')
      return
    }

    try {
      setSaving(true)
      const payload = buildPayload(submitNow)
      let res
      if (existingReport) {
        res = await dailyReportsAPI.update(existingReport.id, payload)
        if (submitNow) {
          res = await dailyReportsAPI.submit(existingReport.id)
        }
      } else {
        res = await dailyReportsAPI.create(payload)
      }
      hydrateFromReport(res.data)
      setSaveMessage(
        submitNow
          ? 'Daily report submitted for Admin review.'
          : 'Daily report saved as Draft.'
      )
    } catch (err) {
      setFormError(err.response?.data?.detail || 'Failed to save daily report.')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading daily reporting..." />
  if (error) return <ErrorMessage message={error} onRetry={init} />

  if (projects.length === 0) {
    return (
      <div className="card text-center py-10 space-y-2">
        <ClipboardCheck size={28} className="mx-auto text-gray-500" />
        <h3 className="text-base font-semibold text-gray-200">No Assigned Projects</h3>
        <p className="text-xs text-gray-400">
          You do not have any active project assignments yet. Contact your organization Administrator.
        </p>
      </div>
    )
  }

  const currency = selectedProject?.currency_code || 'INR'

  return (
    <div className="space-y-6 max-w-5xl">
      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-gray-100">
            {existingReport ? `Daily Report — ${existingReport.report_date}` : 'New Daily Site Report'}
          </h2>
          <p className="text-xs text-gray-400">
            Log today&apos;s completed activity quantities, site conditions, interruptions, and expenses.
          </p>
        </div>
        <button
          type="button"
          onClick={() => navigate('/daily-reports/history')}
          className="btn-secondary btn-sm"
        >
          View Report History
        </button>
      </div>

      {isLocked && (
        <div className="p-3 rounded-lg bg-dark-700 border border-dark-500 text-xs text-gray-300 flex items-center gap-2">
          <Lock size={15} className="text-accent-amber flex-shrink-0" />
          <span>
            This report is <strong>{existingReport.status}</strong> and is locked against edits.
          </span>
        </div>
      )}

      {existingReport?.status === 'RETURNED' && existingReport.review_note && (
        <div className="p-3 rounded-lg bg-amber-950/40 border border-amber-700/60 text-xs text-amber-200 space-y-1">
          <div className="font-semibold flex items-center gap-1.5">
            <AlertTriangle size={14} /> Returned by Admin for Correction
          </div>
          <p>{existingReport.review_note}</p>
        </div>
      )}

      {formError && (
        <div className="p-3 rounded-lg bg-red-950/50 border border-red-900/60 text-xs text-red-300 flex items-center gap-2">
          <AlertTriangle size={15} className="flex-shrink-0" />
          <span>{formError}</span>
        </div>
      )}

      {saveMessage && (
        <div className="p-3 rounded-lg bg-emerald-950/40 border border-emerald-800/60 text-xs text-emerald-300 flex items-center gap-2">
          <CheckCircle2 size={15} className="flex-shrink-0" />
          <span>{saveMessage}</span>
        </div>
      )}

      {/* Section A: Report Information */}
      <div className="card space-y-4">
        <h3 className="text-sm font-semibold text-gray-100 border-b border-dark-600 pb-2">
          Section A — Report Information
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
          <div>
            <label className="block text-gray-400 mb-1">Assigned Project *</label>
            <select
              disabled={Boolean(existingReport)}
              value={selectedProjectId}
              onChange={(e) => handleProjectChange(e.target.value)}
              className="select-field"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} {p.project_code ? `(${p.project_code})` : ''}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-gray-400 mb-1">Report Date *</label>
            <input
              type="date"
              disabled={Boolean(existingReport)}
              max={getTodayIsoDate()}
              min={selectedProject?.planned_start || undefined}
              value={reportDate}
              onChange={(e) => setReportDate(e.target.value)}
              className="input-field"
            />
          </div>

          <div>
            <label className="block text-gray-400 mb-1">Project Manager</label>
            <div className="input-field bg-dark-900 text-gray-300">{user?.full_name}</div>
          </div>

          <div>
            <label className="block text-gray-400 mb-1">Report Status</label>
            <div className="input-field bg-dark-900 font-semibold text-accent-blue">
              {existingReport ? `${existingReport.status} (v${existingReport.version})` : 'NEW DRAFT'}
            </div>
          </div>
        </div>
      </div>

      {/* Section B: Construction Progress */}
      <div className="card space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-dark-600 pb-2">
          <div>
            <h3 className="text-sm font-semibold text-gray-100">Section B — Construction Progress</h3>
            <p className="text-[11px] text-gray-400">
              Quantity completed today is distinct from cumulative project progress or schedule delay days.
            </p>
          </div>
          {!isLocked && !noWorkPerformed && (
            <button
              type="button"
              onClick={() =>
                setActivityRows((prev) => [
                  ...prev,
                  { activity_id: '', completed_quantity_today: '', work_hours: '', remarks: '' },
                ])
              }
              className="btn-secondary btn-sm flex items-center gap-1.5"
            >
              <Plus size={14} /> Add Activity Row
            </button>
          )}
        </div>

        <label className="flex items-center gap-2 text-xs text-gray-200">
          <input
            type="checkbox"
            disabled={isLocked}
            checked={noWorkPerformed}
            onChange={(e) => setNoWorkPerformed(e.target.checked)}
          />
          No construction work performed today
        </label>

        {noWorkPerformed ? (
          <div>
            <label className="block text-xs text-gray-400 mb-1">Mandatory Explanation *</label>
            <textarea
              disabled={isLocked}
              rows={2}
              value={noWorkReason}
              onChange={(e) => setNoWorkReason(e.target.value)}
              className="input-field text-xs"
              placeholder="Explain why no physical work occurred (e.g. Heavy rain closure, safety stand-down)..."
            />
          </div>
        ) : projectActivities.length === 0 ? (
          <div className="p-3 rounded bg-dark-900 text-xs text-gray-400 flex items-center gap-2">
            <Info size={14} />
            No active baseline activities are configured for this project yet. Ask Admin to add activities, or log resource/expense observations below.
          </div>
        ) : activityRows.length === 0 ? (
          <div className="text-xs text-gray-500">Click &quot;Add Activity Row&quot; to log today&apos;s output quantities.</div>
        ) : (
          <div className="space-y-3">
            {activityRows.map((row, idx) => {
              const actObj = projectActivities.find((a) => String(a.id) === String(row.activity_id))
              return (
                <div key={idx} className="p-3 rounded-lg bg-dark-900 border border-dark-600 grid grid-cols-1 sm:grid-cols-12 gap-2.5 items-end text-xs">
                  <div className="sm:col-span-5">
                    <label className="block text-[11px] text-gray-400 mb-1">Block / Floor / Activity *</label>
                    <select
                      disabled={isLocked}
                      value={row.activity_id}
                      onChange={(e) => {
                        const copy = [...activityRows]
                        copy[idx].activity_id = e.target.value
                        setActivityRows(copy)
                      }}
                      className="select-field text-xs py-1.5"
                    >
                      <option value="">Select activity...</option>
                      {projectActivities.map((a) => (
                        <option key={a.id} value={a.id}>
                          {[a.block_zone, a.floor_label, a.zone_label].filter(Boolean).join(' / ') || 'Site'} — {a.name} ({a.planned_total_quantity} {a.unit_code})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="sm:col-span-3">
                    <label className="block text-[11px] text-gray-400 mb-1">
                      Completed Today {actObj ? `(${actObj.unit_code})` : ''} *
                    </label>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      disabled={isLocked}
                      value={row.completed_quantity_today}
                      onChange={(e) => {
                        const copy = [...activityRows]
                        copy[idx].completed_quantity_today = e.target.value
                        setActivityRows(copy)
                      }}
                      className="input-field text-xs py-1.5"
                      placeholder={actObj ? `Planned: ${actObj.planned_total_quantity} ${actObj.unit_code}` : '0'}
                    />
                  </div>

                  <div className="sm:col-span-3">
                    <label className="block text-[11px] text-gray-400 mb-1">Remarks</label>
                    <input
                      type="text"
                      disabled={isLocked}
                      value={row.remarks}
                      onChange={(e) => {
                        const copy = [...activityRows]
                        copy[idx].remarks = e.target.value
                        setActivityRows(copy)
                      }}
                      className="input-field text-xs py-1.5"
                    />
                  </div>

                  {!isLocked && (
                    <div className="sm:col-span-1 text-right">
                      <button
                        type="button"
                        onClick={() => setActivityRows((prev) => prev.filter((_, i) => i !== idx))}
                        className="p-1.5 text-gray-400 hover:text-accent-red"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Section C: Resources, Weather & Site Interruptions */}
      <div className="card space-y-5">
        <h3 className="text-sm font-semibold text-gray-100 border-b border-dark-600 pb-2">
          Section C — Resources & Site Conditions
        </h3>

        {/* Weather */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div>
            <label className="block text-gray-400 mb-1">Weather Condition</label>
            <select
              disabled={isLocked}
              value={weatherCondition}
              onChange={(e) => setWeatherCondition(e.target.value)}
              className="select-field text-xs py-1.5"
            >
              {metadata.weather_conditions.map((w) => (
                <option key={w} value={w}>{w}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-gray-400 mb-1">Rainfall (mm, Optional)</label>
            <input
              type="number"
              min="0"
              step="0.1"
              disabled={isLocked}
              value={rainfallMm}
              onChange={(e) => setRainfallMm(e.target.value)}
              className="input-field text-xs py-1.5"
            />
          </div>
          <div>
            <label className="block text-gray-400 mb-1">Weather Stoppage (hrs, Optional)</label>
            <input
              type="number"
              min="0"
              max="24"
              step="0.5"
              disabled={isLocked}
              value={weatherStoppageHours}
              onChange={(e) => setWeatherStoppageHours(e.target.value)}
              className="input-field text-xs py-1.5"
            />
          </div>
        </div>

        {/* Workforce */}
        <div className="space-y-2">
          <h4 className="text-xs font-semibold text-gray-300">Workforce Summary (Optional)</h4>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-xs">
            <div>
              <label className="block text-[11px] text-gray-400 mb-1">Workers Present</label>
              <input type="number" min="0" disabled={isLocked} value={workforce.workers_present} onChange={(e) => setWorkforce({ ...workforce, workers_present: e.target.value })} className="input-field text-xs py-1.5" />
            </div>
            <div>
              <label className="block text-[11px] text-gray-400 mb-1">Skilled</label>
              <input type="number" min="0" disabled={isLocked} value={workforce.skilled_workers_present} onChange={(e) => setWorkforce({ ...workforce, skilled_workers_present: e.target.value })} className="input-field text-xs py-1.5" />
            </div>
            <div>
              <label className="block text-[11px] text-gray-400 mb-1">Unskilled</label>
              <input type="number" min="0" disabled={isLocked} value={workforce.unskilled_workers_present} onChange={(e) => setWorkforce({ ...workforce, unskilled_workers_present: e.target.value })} className="input-field text-xs py-1.5" />
            </div>
            <div>
              <label className="block text-[11px] text-gray-400 mb-1">Actual Work Hrs</label>
              <input type="number" min="0" step="0.5" disabled={isLocked} value={workforce.actual_work_hours} onChange={(e) => setWorkforce({ ...workforce, actual_work_hours: e.target.value })} className="input-field text-xs py-1.5" />
            </div>
            <div>
              <label className="block text-[11px] text-gray-400 mb-1">Overtime Hrs</label>
              <input type="number" min="0" step="0.5" disabled={isLocked} value={workforce.overtime_hours} onChange={(e) => setWorkforce({ ...workforce, overtime_hours: e.target.value })} className="input-field text-xs py-1.5" />
            </div>
          </div>
        </div>

        {/* Equipment */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold text-gray-300">Equipment Observations</h4>
            {!isLocked && (
              <button
                type="button"
                onClick={() =>
                  setEquipmentRows((prev) => [
                    ...prev,
                    { equipment_type: '', required_count: '', available_count: '1', operating_hours: '8', downtime_hours: '0', breakdown_count: '0', remarks: '' },
                  ])
                }
                className="text-xs text-accent-blue hover:underline flex items-center gap-1"
              >
                <Plus size={13} /> Add Equipment
              </button>
            )}
          </div>
          {equipmentRows.map((eq, idx) => (
            <div key={idx} className="p-2.5 rounded bg-dark-900 border border-dark-600 grid grid-cols-2 sm:grid-cols-7 gap-2 text-xs items-end">
              <div className="col-span-2">
                <label className="block text-[11px] text-gray-400 mb-1">Equipment Type *</label>
                <input type="text" disabled={isLocked} value={eq.equipment_type} onChange={(e) => { const c = [...equipmentRows]; c[idx].equipment_type = e.target.value; setEquipmentRows(c) }} className="input-field text-xs py-1" placeholder="e.g. Concrete Mixer" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Req.</label>
                <input type="number" min="0" disabled={isLocked} value={eq.required_count} onChange={(e) => { const c = [...equipmentRows]; c[idx].required_count = e.target.value; setEquipmentRows(c) }} className="input-field text-xs py-1" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Avail.</label>
                <input type="number" min="0" disabled={isLocked} value={eq.available_count} onChange={(e) => { const c = [...equipmentRows]; c[idx].available_count = e.target.value; setEquipmentRows(c) }} className="input-field text-xs py-1" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Op Hrs</label>
                <input type="number" min="0" max="24" step="0.5" disabled={isLocked} value={eq.operating_hours} onChange={(e) => { const c = [...equipmentRows]; c[idx].operating_hours = e.target.value; setEquipmentRows(c) }} className="input-field text-xs py-1" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Downtime</label>
                <input type="number" min="0" max="24" step="0.5" disabled={isLocked} value={eq.downtime_hours} onChange={(e) => { const c = [...equipmentRows]; c[idx].downtime_hours = e.target.value; setEquipmentRows(c) }} className="input-field text-xs py-1" />
              </div>
              {!isLocked && (
                <div className="text-right">
                  <button type="button" onClick={() => setEquipmentRows((p) => p.filter((_, i) => i !== idx))} className="p-1 text-gray-400 hover:text-accent-red"><Trash2 size={14} /></button>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Materials */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-xs font-semibold text-gray-300">Material Observations</h4>
            {!isLocked && (
              <button
                type="button"
                onClick={() =>
                  setMaterialRows((prev) => [
                    ...prev,
                    { material_name: '', quantity_received: '0', quantity_consumed: '0', closing_stock: '', unit_code: 'bags', availability_status: 'SUFFICIENT', remarks: '' },
                  ])
                }
                className="text-xs text-accent-blue hover:underline flex items-center gap-1"
              >
                <Plus size={13} /> Add Material
              </button>
            )}
          </div>
          {materialRows.map((mat, idx) => (
            <div key={idx} className="p-2.5 rounded bg-dark-900 border border-dark-600 grid grid-cols-2 sm:grid-cols-7 gap-2 text-xs items-end">
              <div className="col-span-2">
                <label className="block text-[11px] text-gray-400 mb-1">Material *</label>
                <input type="text" disabled={isLocked} value={mat.material_name} onChange={(e) => { const c = [...materialRows]; c[idx].material_name = e.target.value; setMaterialRows(c) }} className="input-field text-xs py-1" placeholder="e.g. Cement / Rebar Steel" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Received</label>
                <input type="number" min="0" step="0.01" disabled={isLocked} value={mat.quantity_received} onChange={(e) => { const c = [...materialRows]; c[idx].quantity_received = e.target.value; setMaterialRows(c) }} className="input-field text-xs py-1" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Consumed</label>
                <input type="number" min="0" step="0.01" disabled={isLocked} value={mat.quantity_consumed} onChange={(e) => { const c = [...materialRows]; c[idx].quantity_consumed = e.target.value; setMaterialRows(c) }} className="input-field text-xs py-1" />
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Unit</label>
                <select disabled={isLocked} value={mat.unit_code} onChange={(e) => { const c = [...materialRows]; c[idx].unit_code = e.target.value; setMaterialRows(c) }} className="select-field text-xs py-1">
                  {metadata.material_units.map((u) => <option key={u} value={u}>{u}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-[11px] text-gray-400 mb-1">Status</label>
                <select disabled={isLocked} value={mat.availability_status} onChange={(e) => { const c = [...materialRows]; c[idx].availability_status = e.target.value; setMaterialRows(c) }} className="select-field text-xs py-1">
                  {metadata.material_availability_statuses.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              {!isLocked && (
                <div className="text-right">
                  <button type="button" onClick={() => setMaterialRows((p) => p.filter((_, i) => i !== idx))} className="p-1 text-gray-400 hover:text-accent-red"><Trash2 size={14} /></button>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Interruptions */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="text-xs font-semibold text-gray-300">Site Interruptions / Delay Events</h4>
              <p className="text-[11px] text-gray-500">Logged downtime hours (not an ML delay prediction).</p>
            </div>
            {!isLocked && (
              <button
                type="button"
                onClick={() =>
                  setDelayRows((prev) => [
                    ...prev,
                    { activity_id: '', category: 'WEATHER', description: '', duration_hours: '1', resolved: false },
                  ])
                }
                className="text-xs text-accent-blue hover:underline flex items-center gap-1"
              >
                <Plus size={13} /> Add Interruption
              </button>
            )}
          </div>
          {delayRows.map((d, idx) => (
            <div key={idx} className="p-2.5 rounded bg-dark-900 border border-dark-600 grid grid-cols-1 sm:grid-cols-12 gap-2 text-xs items-end">
              <div className="sm:col-span-3">
                <label className="block text-[11px] text-gray-400 mb-1">Category *</label>
                <select disabled={isLocked} value={d.category} onChange={(e) => { const c = [...delayRows]; c[idx].category = e.target.value; setDelayRows(c) }} className="select-field text-xs py-1">
                  {metadata.delay_event_categories.map((cat) => <option key={cat} value={cat}>{cat}</option>)}
                </select>
              </div>
              <div className="sm:col-span-4">
                <label className="block text-[11px] text-gray-400 mb-1">Description *</label>
                <input type="text" disabled={isLocked} value={d.description} onChange={(e) => { const c = [...delayRows]; c[idx].description = e.target.value; setDelayRows(c) }} className="input-field text-xs py-1" placeholder="Cause and impact" />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-[11px] text-gray-400 mb-1">Hours *</label>
                <input type="number" min="0.25" max="24" step="0.25" disabled={isLocked} value={d.duration_hours} onChange={(e) => { const c = [...delayRows]; c[idx].duration_hours = e.target.value; setDelayRows(c) }} className="input-field text-xs py-1" />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-[11px] text-gray-400 mb-1">Activity (Opt.)</label>
                <select disabled={isLocked} value={d.activity_id} onChange={(e) => { const c = [...delayRows]; c[idx].activity_id = e.target.value; setDelayRows(c) }} className="select-field text-xs py-1">
                  <option value="">Project-wide</option>
                  {projectActivities.map((a) => <option key={a.id} value={a.id}>{a.activity_code}</option>)}
                </select>
              </div>
              {!isLocked && (
                <div className="sm:col-span-1 text-right">
                  <button type="button" onClick={() => setDelayRows((p) => p.filter((_, i) => i !== idx))} className="p-1 text-gray-400 hover:text-accent-red"><Trash2 size={14} /></button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Section D: Daily Expenses */}
      <div className="card space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-dark-600 pb-2">
          <div>
            <h3 className="text-sm font-semibold text-gray-100">
              Section D — Daily Expenses ({currency})
            </h3>
            <p className="text-[11px] text-gray-400">
              Project currency ({currency}) applies automatically. Authoritative total is calculated on the backend using Decimal.
            </p>
          </div>
          {!isLocked && (
            <button
              type="button"
              onClick={() =>
                setExpenseRows((prev) => [
                  ...prev,
                  { expense_category: 'LABOUR', description: '', amount: '', activity_id: '', vendor_name: '', reference_number: '' },
                ])
              }
              className="btn-secondary btn-sm flex items-center gap-1.5"
            >
              <Plus size={14} /> Add Expense Row
            </button>
          )}
        </div>

        {expenseRows.map((ex, idx) => (
          <div key={idx} className="p-2.5 rounded bg-dark-900 border border-dark-600 grid grid-cols-1 sm:grid-cols-12 gap-2 text-xs items-end">
            <div className="sm:col-span-2">
              <label className="block text-[11px] text-gray-400 mb-1">Category *</label>
              <select disabled={isLocked} value={ex.expense_category} onChange={(e) => { const c = [...expenseRows]; c[idx].expense_category = e.target.value; setExpenseRows(c) }} className="select-field text-xs py-1">
                {metadata.expense_categories.map((cat) => <option key={cat} value={cat}>{cat}</option>)}
              </select>
            </div>
            <div className="sm:col-span-3">
              <label className="block text-[11px] text-gray-400 mb-1">Description *</label>
              <input type="text" disabled={isLocked} value={ex.description} onChange={(e) => { const c = [...expenseRows]; c[idx].description = e.target.value; setExpenseRows(c) }} className="input-field text-xs py-1" placeholder="Expense item" />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-[11px] text-gray-400 mb-1">Amount ({currency}) *</label>
              <input type="number" min="0.01" step="0.01" disabled={isLocked} value={ex.amount} onChange={(e) => { const c = [...expenseRows]; c[idx].amount = e.target.value; setExpenseRows(c) }} className="input-field text-xs py-1" />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-[11px] text-gray-400 mb-1">Activity (Opt.)</label>
              <select disabled={isLocked} value={ex.activity_id} onChange={(e) => { const c = [...expenseRows]; c[idx].activity_id = e.target.value; setExpenseRows(c) }} className="select-field text-xs py-1">
                <option value="">General</option>
                {projectActivities.map((a) => <option key={a.id} value={a.id}>{a.activity_code}</option>)}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-[11px] text-gray-400 mb-1">Vendor / Ref</label>
              <input type="text" disabled={isLocked} value={ex.vendor_name} onChange={(e) => { const c = [...expenseRows]; c[idx].vendor_name = e.target.value; setExpenseRows(c) }} className="input-field text-xs py-1" placeholder="Optional" />
            </div>
            {!isLocked && (
              <div className="sm:col-span-1 text-right">
                <button type="button" onClick={() => setExpenseRows((p) => p.filter((_, i) => i !== idx))} className="p-1 text-gray-400 hover:text-accent-red"><Trash2 size={14} /></button>
              </div>
            )}
          </div>
        ))}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-2 border-t border-dark-600 text-xs">
          <div>
            <label className="block text-gray-400 mb-1">General Site Remarks (Optional)</label>
            <input
              type="text"
              disabled={isLocked}
              value={generalRemarks}
              onChange={(e) => setGeneralRemarks(e.target.value)}
              className="input-field text-xs py-1.5 sm:w-96"
              placeholder="Summary notes..."
            />
          </div>
          <div className="text-right">
            <span className="text-gray-400 block">
              {existingReport ? 'Recorded Backend Total' : 'Daily Expense Preview'}
            </span>
            <strong className="text-base text-accent-green">
              {formatCurrencyAmount(
                existingReport && isLocked ? existingReport.daily_expense_total : previewExpenseTotal,
                currency
              )}
            </strong>
          </div>
        </div>
      </div>

      {/* Footer Submit Bar */}
      {!isLocked && (
        <div className="flex items-center justify-end gap-3">
          <button
            type="button"
            disabled={saving}
            onClick={() => handleSaveOrSubmit(false)}
            className="btn-secondary flex items-center gap-2 text-sm"
          >
            <Save size={15} /> {saving ? 'Saving...' : 'Save Draft'}
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={() => handleSaveOrSubmit(true)}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            <Send size={15} /> {existingReport?.status === 'RETURNED' ? 'Resubmit Report' : 'Submit Report'}
          </button>
        </div>
      )}
    </div>
  )
}
