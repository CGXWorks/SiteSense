import { useState, useEffect, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { calendarsAPI, projectsAPI } from '../services/api'
import { formatCurrencyAmount } from '../utils/formatters'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import Modal from '../components/Modal'
import StatusBadge from '../components/StatusBadge'
import { CalendarDays, Plus, Trash2, Edit2, ArrowRight } from 'lucide-react'

const WEEKDAYS = [
  { index: 0, label: 'Mon' },
  { index: 1, label: 'Tue' },
  { index: 2, label: 'Wed' },
  { index: 3, label: 'Thu' },
  { index: 4, label: 'Fri' },
  { index: 5, label: 'Sat' },
  { index: 6, label: 'Sun' },
]

export default function ScheduleManagement() {
  const [calendars, setCalendars] = useState([])
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [actionError, setActionError] = useState(null)

  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingCal, setEditingCal] = useState(null)
  const [calForm, setCalForm] = useState({
    name: '',
    timezone: 'Asia/Kolkata',
    working_weekdays: [0, 1, 2, 3, 4, 5],
    work_hours_per_day: 8,
    holidays: [],
    is_default: false,
  })
  const [holidayInput, setHolidayInput] = useState('')
  const [saving, setSaving] = useState(false)

  const loadData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const [calRes, projRes] = await Promise.all([
        calendarsAPI.getAll(),
        projectsAPI.getAll(),
      ])
      setCalendars(calRes.data || [])
      setProjects(projRes.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load working calendars and schedules.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  const openCreateModal = () => {
    setEditingCal(null)
    setActionError(null)
    setCalForm({
      name: '',
      timezone: 'Asia/Kolkata',
      working_weekdays: [0, 1, 2, 3, 4, 5],
      work_hours_per_day: 8,
      holidays: [],
      is_default: false,
    })
    setHolidayInput('')
    setIsModalOpen(true)
  }

  const openEditModal = (cal) => {
    setEditingCal(cal)
    setActionError(null)
    setCalForm({
      name: cal.name,
      timezone: cal.timezone,
      working_weekdays: cal.working_weekdays || [0, 1, 2, 3, 4, 5],
      work_hours_per_day: cal.work_hours_per_day,
      holidays: cal.holidays || [],
      is_default: Boolean(cal.is_default),
    })
    setHolidayInput('')
    setIsModalOpen(true)
  }

  const toggleWeekday = (idx) => {
    setCalForm((prev) => {
      const exists = prev.working_weekdays.includes(idx)
      const next = exists
        ? prev.working_weekdays.filter((d) => d !== idx)
        : [...prev.working_weekdays, idx].sort((a, b) => a - b)
      return { ...prev, working_weekdays: next }
    })
  }

  const addHoliday = () => {
    if (!holidayInput) return
    if (calForm.holidays.includes(holidayInput)) {
      setActionError(`Duplicate holiday date "${holidayInput}" ignored.`)
      return
    }
    setActionError(null)
    setCalForm((prev) => ({
      ...prev,
      holidays: [...prev.holidays, holidayInput].sort(),
    }))
    setHolidayInput('')
  }

  const handleSaveCalendar = async (e) => {
    e.preventDefault()
    if (calForm.working_weekdays.length === 0) {
      setActionError('Select at least one working weekday.')
      return
    }
    try {
      setSaving(true)
      setActionError(null)
      const payload = {
        ...calForm,
        work_hours_per_day: Number(calForm.work_hours_per_day),
      }
      if (editingCal) {
        await calendarsAPI.update(editingCal.id, payload)
      } else {
        await calendarsAPI.create(payload)
      }
      setIsModalOpen(false)
      await loadData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to save working calendar.')
    } finally {
      setSaving(false)
    }
  }

  const handleDeleteCalendar = async (calId) => {
    if (!window.confirm('Delete this working calendar?')) return
    try {
      setActionError(null)
      await calendarsAPI.delete(calId)
      await loadData()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Cannot delete working calendar.')
    }
  }

  if (loading) return <LoadingSpinner message="Loading schedule & calendars..." />
  if (error) return <ErrorMessage message={error} onRetry={loadData} />

  return (
    <div className="space-y-6">
      {actionError && (
        <div className="p-3 rounded-lg bg-red-950/50 border border-red-900/60 text-xs text-red-300">
          {actionError}
        </div>
      )}

      {/* Working Calendars Section */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-dark-600 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <CalendarDays size={18} className="text-accent-blue" />
            <div>
              <h3 className="text-sm font-semibold text-gray-100">Organization Working Calendars</h3>
              <p className="text-xs text-gray-400">Configure working weekdays, daily hours, timezones, and site holidays</p>
            </div>
          </div>
          <button onClick={openCreateModal} className="btn-primary btn-sm flex items-center gap-1.5">
            <Plus size={14} /> New Calendar
          </button>
        </div>

        <div className="divide-y divide-dark-600">
          {calendars.map((c) => (
            <div key={c.id} className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-gray-100">{c.name}</span>
                  {c.is_default && (
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-accent-blue/20 text-accent-blue font-semibold">
                      Default
                    </span>
                  )}
                </div>
                <div className="text-xs text-gray-400">
                  {c.timezone} • {c.workdays_per_week} working days/wk ({(c.working_weekdays || []).map((d) => WEEKDAYS[d]?.label).join(', ')}) • {c.work_hours_per_day} hrs/day • {(c.holidays || []).length} holiday(s)
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={() => openEditModal(c)} className="btn-secondary btn-sm flex items-center gap-1">
                  <Edit2 size={13} /> Edit
                </button>
                {!c.is_default && (
                  <button onClick={() => handleDeleteCalendar(c.id)} className="p-1.5 rounded text-gray-400 hover:text-accent-red hover:bg-dark-600">
                    <Trash2 size={15} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Project Schedules Directory */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-dark-600">
          <h3 className="text-sm font-semibold text-gray-100">Project Baseline Schedules & Activities</h3>
          <p className="text-xs text-gray-400">Open any project to manage approved baseline revisions, activities, and Finish-to-Start dependencies</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
              <tr>
                <th className="py-2.5 px-4">Project / Code</th>
                <th className="py-2.5 px-4">Planned Schedule</th>
                <th className="py-2.5 px-4">Approved Budget</th>
                <th className="py-2.5 px-4">Lifecycle</th>
                <th className="py-2.5 px-4 text-right">Manage Schedule</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-600">
              {projects.map((p) => (
                <tr key={p.id} className="hover:bg-dark-700/30">
                  <td className="py-3 px-4 font-medium text-gray-100">
                    {p.name} {p.project_code ? <span className="font-mono text-gray-500">({p.project_code})</span> : ''}
                  </td>
                  <td className="py-3 px-4 text-gray-400">{p.planned_start} → {p.planned_completion}</td>
                  <td className="py-3 px-4 text-gray-200">{formatCurrencyAmount(p.approved_budget_amount ?? p.budget, p.currency_code)}</td>
                  <td className="py-3 px-4"><StatusBadge status={p.lifecycle_status || p.status} /></td>
                  <td className="py-3 px-4 text-right">
                    <Link to={`/projects/${p.id}`} className="inline-flex items-center gap-1 text-accent-blue hover:underline font-medium">
                      Open Schedule <ArrowRight size={13} />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create/Edit Working Calendar Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title={editingCal ? 'Edit Working Calendar' : 'Create Working Calendar'}
        size="md"
      >
        <form onSubmit={handleSaveCalendar} className="space-y-4">
          {actionError && (
            <div className="p-2.5 rounded bg-red-950/50 border border-red-900/60 text-xs text-red-300">
              {actionError}
            </div>
          )}
          <div>
            <label className="block text-xs text-gray-400 mb-1">Calendar Name *</label>
            <input type="text" required value={calForm.name} onChange={(e) => setCalForm({ ...calForm, name: e.target.value })} className="input-field" placeholder="e.g. Site A 6-Day Calendar" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Timezone *</label>
              <input type="text" required value={calForm.timezone} onChange={(e) => setCalForm({ ...calForm, timezone: e.target.value })} className="input-field" placeholder="Asia/Kolkata" />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Hours / Day *</label>
              <input type="number" min="0.5" max="24" step="0.5" required value={calForm.work_hours_per_day} onChange={(e) => setCalForm({ ...calForm, work_hours_per_day: e.target.value })} className="input-field" />
            </div>
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1.5">Working Weekdays *</label>
            <div className="flex flex-wrap gap-1.5">
              {WEEKDAYS.map((d) => {
                const selected = calForm.working_weekdays.includes(d.index)
                return (
                  <button
                    key={d.index}
                    type="button"
                    onClick={() => toggleWeekday(d.index)}
                    className={`px-2.5 py-1 rounded text-xs font-medium border ${
                      selected
                        ? 'bg-accent-blue text-white border-accent-blue'
                        : 'bg-dark-800 text-gray-400 border-dark-600'
                    }`}
                  >
                    {d.label}
                  </button>
                )
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1">Public / Site Holidays</label>
            <div className="flex gap-2">
              <input type="date" value={holidayInput} onChange={(e) => setHolidayInput(e.target.value)} className="input-field text-xs" />
              <button type="button" onClick={addHoliday} className="btn-secondary btn-sm whitespace-nowrap">Add Date</button>
            </div>
            {calForm.holidays.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-2">
                {calForm.holidays.map((h) => (
                  <span key={h} className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-dark-700 text-xs text-gray-200">
                    {h}
                    <button
                      type="button"
                      onClick={() => setCalForm((prev) => ({ ...prev, holidays: prev.holidays.filter((x) => x !== h) }))}
                      className="text-gray-400 hover:text-accent-red"
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            )}
          </div>

          <label className="flex items-center gap-2 text-xs text-gray-300">
            <input type="checkbox" checked={calForm.is_default} onChange={(e) => setCalForm({ ...calForm, is_default: e.target.checked })} />
            Set as organization default calendar
          </label>

          <div className="flex justify-end gap-2 pt-3 border-t border-dark-600">
            <button type="button" onClick={() => setIsModalOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" disabled={saving} className="btn-primary">{saving ? 'Saving...' : 'Save Calendar'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
