import { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { projectsAPI, simulationAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import RiskBadge from '../components/RiskBadge'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer
} from 'recharts'
import { SlidersHorizontal, ArrowDown, ArrowUp, RefreshCw, CheckCircle2 } from 'lucide-react'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-dark-700 border border-dark-500 rounded-lg p-3 text-xs shadow-xl">
      <p className="text-gray-200 font-semibold mb-1">{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }}>
          {p.name}: {typeof p.value === 'number' ? p.value.toFixed(1) : p.value} days
        </p>
      ))}
    </div>
  )
}

export default function Simulation() {
  const [searchParams] = useSearchParams()
  const initialProjectId = searchParams.get('projectId')

  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState(initialProjectId || '')
  const [currentProject, setCurrentProject] = useState(null)

  // Simulation parameters (sliders)
  const [workforce, setWorkforce] = useState(80)
  const [equipment, setEquipment] = useState(80)
  const [material, setMaterial] = useState(80)

  const [simulating, setSimulating] = useState(false)
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchInitial = async () => {
    try {
      setLoading(true)
      const [projRes, histRes] = await Promise.all([
        projectsAPI.getAll(),
        simulationAPI.getHistory().catch(() => ({ data: [] }))
      ])
      const list = projRes.data || []
      setProjects(list)
      setHistory(histRes.data || [])

      const targetId = initialProjectId || (list.length > 0 ? list[0].id : '')
      if (targetId) {
        setSelectedProjectId(targetId)
        const p = list.find((item) => String(item.id) === String(targetId))
        if (p) initProjectData(p)
      }
    } catch (err) {
      setError('Failed to load simulation environment.')
    } finally {
      setLoading(false)
    }
  }

  const initProjectData = (p) => {
    setCurrentProject(p)
    const wfPct = p.total_workforce > 0
      ? Math.round((p.available_workforce / p.total_workforce) * 100)
      : 80
    setWorkforce(wfPct)
    setEquipment(Math.round(p.equipment_availability ?? 80))
    setMaterial(Math.round(p.material_availability ?? 80))
    setResult(null)
  }

  useEffect(() => {
    fetchInitial()
  }, [])

  const handleSelectProject = (id) => {
    setSelectedProjectId(id)
    const p = projects.find((item) => String(item.id) === String(id))
    if (p) initProjectData(p)
  }

  const handleSimulate = async () => {
    if (!selectedProjectId) return
    try {
      setSimulating(true)
      setError(null)
      const payload = {
        project_id: Number(selectedProjectId),
        workforce_availability: Number(workforce),
        equipment_availability: Number(equipment),
        material_availability: Number(material)
      }
      const res = await simulationAPI.simulate(payload)
      setResult(res.data)

      const histRes = await simulationAPI.getHistory()
      setHistory(histRes.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Simulation run failed.')
    } finally {
      setSimulating(false)
    }
  }

  const handleReset = () => {
    if (currentProject) {
      initProjectData(currentProject)
    }
  }

  if (loading) return <LoadingSpinner message="Preparing What-If simulator..." />
  if (error && !projects.length) return <ErrorMessage message={error} />

  const comparisonChartData = result ? [
    {
      scenario: 'Baseline',
      delay: result.original_delay ?? 10,
    },
    {
      scenario: 'Simulated',
      delay: result.simulated_delay ?? 5,
    }
  ] : []

  const delayDelta = result
    ? (result.simulated_delay - result.original_delay)
    : 0

  return (
    <div className="space-y-6">
      {/* Configuration Card */}
      <div className="card space-y-6">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3">
          <div>
            <h3 className="text-base font-semibold text-gray-100">What-if Resource Scenario Simulation</h3>
            <p className="text-xs text-gray-400">Simulate how adjusting resource levels changes forecasted delays</p>
          </div>
          <button
            onClick={handleReset}
            className="btn-secondary btn-sm flex items-center gap-2 self-start"
          >
            <RefreshCw size={14} />
            <span>Reset Sliders</span>
          </button>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Target Project</label>
          <select
            value={selectedProjectId}
            onChange={(e) => handleSelectProject(e.target.value)}
            className="select-field max-w-md"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} - {p.location}
              </option>
            ))}
          </select>
        </div>

        {/* Sliders */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2">
          <div className="space-y-2 bg-dark-700/40 p-4 rounded-xl border border-dark-600">
            <div className="flex justify-between text-xs">
              <span className="font-medium text-gray-300">Workforce Availability</span>
              <span className="font-bold text-accent-blue">{workforce}%</span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              value={workforce}
              onChange={(e) => setWorkforce(Number(e.target.value))}
              className="w-full accent-accent-blue cursor-pointer"
            />
          </div>

          <div className="space-y-2 bg-dark-700/40 p-4 rounded-xl border border-dark-600">
            <div className="flex justify-between text-xs">
              <span className="font-medium text-gray-300">Equipment Availability</span>
              <span className="font-bold text-accent-cyan">{equipment}%</span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              value={equipment}
              onChange={(e) => setEquipment(Number(e.target.value))}
              className="w-full accent-accent-cyan cursor-pointer"
            />
          </div>

          <div className="space-y-2 bg-dark-700/40 p-4 rounded-xl border border-dark-600">
            <div className="flex justify-between text-xs">
              <span className="font-medium text-gray-300">Material Availability</span>
              <span className="font-bold text-accent-purple">{material}%</span>
            </div>
            <input
              type="range"
              min="0"
              max="100"
              value={material}
              onChange={(e) => setMaterial(Number(e.target.value))}
              className="w-full accent-accent-purple cursor-pointer"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button
            onClick={handleSimulate}
            disabled={simulating || !selectedProjectId}
            className="btn-primary flex items-center gap-2"
          >
            <SlidersHorizontal size={16} />
            <span>{simulating ? 'Simulating Impact...' : 'Run Simulation'}</span>
          </button>
        </div>
      </div>

      {/* Comparison Results */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Original Card */}
          <div className="card border-dark-600">
            <span className="text-xs uppercase tracking-wider text-gray-400 font-semibold">Baseline State</span>
            <div className="mt-3">
              <span className="text-4xl font-extrabold text-gray-200">
                {result.original_delay?.toFixed(1) ?? '-'}
              </span>
              <span className="text-gray-500 text-sm ml-2">days delay</span>
            </div>
            <div className="mt-4 pt-3 border-t border-dark-600">
              <span className="text-xs text-gray-400 block mb-1">Risk Level</span>
              <RiskBadge risk={result.original_risk || 'Medium'} />
            </div>
          </div>

          {/* Simulated Card */}
          <div className="card border-accent-blue/40 bg-accent-blue/5">
            <div className="flex justify-between items-start">
              <span className="text-xs uppercase tracking-wider text-accent-blue font-bold">Simulated State</span>
              <div className={`flex items-center gap-1 text-xs font-bold px-2 py-0.5 rounded-full ${
                delayDelta < 0 ? 'bg-emerald-950 text-emerald-400' : delayDelta > 0 ? 'bg-red-950 text-red-400' : 'bg-dark-700 text-gray-300'
              }`}>
                {delayDelta < 0 ? <ArrowDown size={14} /> : delayDelta > 0 ? <ArrowUp size={14} /> : null}
                <span>{Math.abs(delayDelta).toFixed(1)} days {delayDelta <= 0 ? 'reduction' : 'increase'}</span>
              </div>
            </div>

            <div className="mt-3">
              <span className="text-4xl font-extrabold text-gray-100">
                {result.simulated_delay?.toFixed(1) ?? '-'}
              </span>
              <span className="text-gray-400 text-sm ml-2">days delay</span>
            </div>
            <div className="mt-4 pt-3 border-t border-dark-600">
              <span className="text-xs text-gray-400 block mb-1">Simulated Risk</span>
              <RiskBadge risk={result.simulated_risk || 'Medium'} />
            </div>
          </div>

          {/* Bar Chart Comparison */}
          <div className="card">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">Delay Comparison</h4>
            <div className="h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonChartData} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" />
                  <XAxis dataKey="scenario" stroke="#6b7280" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#6b7280" tick={{ fontSize: 11 }} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="delay" name="Delay Days" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* History Table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-dark-600">
          <h4 className="text-sm font-semibold text-gray-200">Simulation Logs</h4>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
              <tr>
                <th className="py-2.5 px-4">Timestamp</th>
                <th className="py-2.5 px-4">Original Delay</th>
                <th className="py-2.5 px-4">Simulated Delay</th>
                <th className="py-2.5 px-4">Risk Shift</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-600">
              {history.slice(0, 10).map((h) => (
                <tr key={h.id} className="hover:bg-dark-700/20">
                  <td className="py-2.5 px-4 text-gray-400">{new Date(h.created_at).toLocaleString()}</td>
                  <td className="py-2.5 px-4 text-gray-300">{h.original_delay?.toFixed(1)} days</td>
                  <td className="py-2.5 px-4 font-semibold text-accent-blue">{h.simulated_delay?.toFixed(1)} days</td>
                  <td className="py-2.5 px-4">
                    <span className="text-gray-400">{h.original_risk}</span>
                    <span className="mx-1 text-gray-600">→</span>
                    <RiskBadge risk={h.simulated_risk} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
