import { useState, useEffect } from 'react'
import { projectsAPI, predictionsAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import RiskBadge from '../components/RiskBadge'
import { Brain, Sliders, CheckCircle2, AlertTriangle, Clock, RefreshCw } from 'lucide-react'

export default function Predictions() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [selectedProject, setSelectedProject] = useState(null)
  const [customizing, setCustomizing] = useState(false)

  // Override inputs
  const [overrides, setOverrides] = useState({
    actual_progress: '',
    planned_progress: '',
    workforce_availability: '',
    equipment_availability: '',
    material_availability: '',
    weather_condition: '',
  })

  const [loadingProjects, setLoadingProjects] = useState(true)
  const [predicting, setPredicting] = useState(false)
  const [predictionResult, setPredictionResult] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState(null)

  const fetchInitial = async () => {
    try {
      setLoadingProjects(true)
      const [projRes, histRes] = await Promise.all([
        projectsAPI.getAll(),
        predictionsAPI.getHistory().catch(() => ({ data: [] }))
      ])
      const projList = projRes.data || []
      setProjects(projList)
      setHistory(histRes.data || [])

      if (projList.length > 0) {
        setSelectedProjectId(projList[0].id)
        setSelectedProject(projList[0])
      }
    } catch (err) {
      setError('Failed to load initial prediction data.')
    } finally {
      setLoadingProjects(false)
    }
  }

  useEffect(() => {
    fetchInitial()
  }, [])

  const handleSelectProject = (id) => {
    setSelectedProjectId(id)
    const p = projects.find((proj) => String(proj.id) === String(id))
    setSelectedProject(p || null)
    setPredictionResult(null)
    if (p) {
      setOverrides({
        actual_progress: p.actual_progress ?? '',
        planned_progress: p.planned_progress ?? '',
        workforce_availability: p.total_workforce ? ((p.available_workforce / p.total_workforce) * 100).toFixed(0) : '80',
        equipment_availability: p.equipment_availability ?? '',
        material_availability: p.material_availability ?? '',
        weather_condition: p.weather_condition || 'Good',
      })
    }
  }

  const handlePredict = async () => {
    if (!selectedProjectId) return
    try {
      setPredicting(true)
      setError(null)

      const payload = {
        project_id: Number(selectedProjectId)
      }
      if (customizing) {
        payload.custom_inputs = {
          actual_progress: Number(overrides.actual_progress),
          planned_progress: Number(overrides.planned_progress),
          workforce_availability: Number(overrides.workforce_availability),
          equipment_availability: Number(overrides.equipment_availability),
          material_availability: Number(overrides.material_availability),
          weather_condition: overrides.weather_condition,
        }
      }

      const res = await predictionsAPI.predict(payload)
      setPredictionResult(res.data)

      // Refresh history
      const histRes = await predictionsAPI.getHistory()
      setHistory(histRes.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Prediction failed to compute.')
    } finally {
      setPredicting(false)
    }
  }

  if (loadingProjects) return <LoadingSpinner message="Loading prediction engine..." />
  if (error && !selectedProject) return <ErrorMessage message={error} onRetry={fetchInitial} />

  return (
    <div className="space-y-6">
      {/* Configuration Card */}
      <div className="card space-y-4">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3">
          <div>
            <h3 className="text-base font-semibold text-gray-100">Project Delay Inference</h3>
            <p className="text-xs text-gray-400">Run machine learning models to forecast schedule slippage and delay risks</p>
          </div>
          <button
            onClick={() => setCustomizing(!customizing)}
            className="btn-secondary btn-sm flex items-center gap-2 self-start"
          >
            <Sliders size={14} />
            <span>{customizing ? 'Use Project Defaults' : 'Customize Inputs'}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Target Project</label>
            <select
              value={selectedProjectId}
              onChange={(e) => handleSelectProject(e.target.value)}
              className="select-field"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.location})
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={handlePredict}
              disabled={predicting || !selectedProjectId}
              className="btn-primary w-full py-2.5 flex items-center justify-center gap-2"
            >
              <Brain size={18} />
              <span>{predicting ? 'Computing Forecast...' : 'Run Prediction'}</span>
            </button>
          </div>
        </div>

        {/* Custom Input Fields Accordion */}
        {customizing && (
          <div className="pt-4 border-t border-dark-600 grid grid-cols-2 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Actual Progress %</label>
              <input
                type="number"
                value={overrides.actual_progress}
                onChange={(e) => setOverrides({ ...overrides, actual_progress: e.target.value })}
                className="input-field text-xs"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Planned Progress %</label>
              <input
                type="number"
                value={overrides.planned_progress}
                onChange={(e) => setOverrides({ ...overrides, planned_progress: e.target.value })}
                className="input-field text-xs"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Workforce %</label>
              <input
                type="number"
                value={overrides.workforce_availability}
                onChange={(e) => setOverrides({ ...overrides, workforce_availability: e.target.value })}
                className="input-field text-xs"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Equipment %</label>
              <input
                type="number"
                value={overrides.equipment_availability}
                onChange={(e) => setOverrides({ ...overrides, equipment_availability: e.target.value })}
                className="input-field text-xs"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Material %</label>
              <input
                type="number"
                value={overrides.material_availability}
                onChange={(e) => setOverrides({ ...overrides, material_availability: e.target.value })}
                className="input-field text-xs"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Weather</label>
              <select
                value={overrides.weather_condition}
                onChange={(e) => setOverrides({ ...overrides, weather_condition: e.target.value })}
                className="select-field text-xs"
              >
                <option value="Good">Good</option>
                <option value="Fair">Fair</option>
                <option value="Poor">Poor</option>
              </select>
            </div>
          </div>
        )}
      </div>

      {/* Prediction Output Results Panel */}
      {predictionResult && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main KPI Result */}
          <div className="card bg-dark-800 border-accent-blue/50 flex flex-col justify-between">
            <div>
              <span className="text-xs uppercase tracking-wider text-accent-blue font-bold">Prediction Result</span>
              <div className="mt-3">
                <span className="text-5xl font-black text-gray-100">
                  {predictionResult.predicted_delay_days !== undefined
                    ? predictionResult.predicted_delay_days.toFixed(1)
                    : (predictionResult.delay_days?.toFixed(1) || '0.0')}
                </span>
                <span className="text-gray-400 text-lg ml-2">days delay</span>
              </div>
            </div>

            <div className="pt-6 border-t border-dark-600 flex items-center justify-between">
              <div>
                <p className="text-xs text-gray-400 mb-1">Risk Category</p>
                <RiskBadge risk={predictionResult.risk_category || predictionResult.risk_level || 'Medium'} />
              </div>
              <div className="text-right">
                <p className="text-xs text-gray-400 mb-1">Confidence</p>
                <span className="text-xs font-semibold px-2 py-1 rounded bg-dark-700 text-gray-200 border border-dark-600">
                  {predictionResult.confidence || 'Medium'}
                </span>
              </div>
            </div>
          </div>

          {/* Factor Contributions */}
          <div className="card">
            <h4 className="text-sm font-semibold text-gray-200 mb-3">Key Influencing Factors</h4>
            <div className="space-y-2 text-xs">
              {(predictionResult.contributions || [
                { factor: 'Schedule Variance (Delay)', impact: '+3.2 days' },
                { factor: 'Material Shortage', impact: '+2.1 days' },
                { factor: 'Workforce Deficit', impact: '+1.4 days' }
              ]).map((c, i) => (
                <div key={i} className="flex justify-between items-center py-1.5 border-b border-dark-600 last:border-0">
                  <span className="text-gray-300">{c.factor || c.feature || c.name}</span>
                  <span className="font-semibold text-accent-amber">{c.impact || c.value || '+'}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Recommended Actions */}
          <div className="card">
            <h4 className="text-sm font-semibold text-gray-200 mb-3">Recommended Actions</h4>
            <ul className="space-y-2 text-xs text-gray-300">
              {(predictionResult.recommendations || [
                'Reallocate priority workforce to critical path tasks.',
                'Expedite pending material delivery to prevent idle days.',
                'Adjust sub-contractor timeline milestones.'
              ]).map((rec, i) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 size={14} className="text-accent-green flex-shrink-0 mt-0.5" />
                  <span>{typeof rec === 'string' ? rec : rec.action || JSON.stringify(rec)}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Global History Table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-dark-600">
          <h4 className="text-sm font-semibold text-gray-200">Recent Prediction Logs</h4>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600">
              <tr>
                <th className="py-2.5 px-4">Project</th>
                <th className="py-2.5 px-4">Timestamp</th>
                <th className="py-2.5 px-4">Delay Estimate</th>
                <th className="py-2.5 px-4">Risk Category</th>
                <th className="py-2.5 px-4">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-600">
              {history.slice(0, 10).map((h) => (
                <tr key={h.id} className="hover:bg-dark-700/20">
                  <td className="py-2.5 px-4 font-medium text-gray-200">{h.project_name || `Project #${h.project_id}`}</td>
                  <td className="py-2.5 px-4 text-gray-400">{new Date(h.created_at).toLocaleString()}</td>
                  <td className="py-2.5 px-4 font-semibold text-accent-amber">{h.predicted_delay_days?.toFixed(1)} days</td>
                  <td className="py-2.5 px-4"><RiskBadge risk={h.risk_category} /></td>
                  <td className="py-2.5 px-4 text-gray-400">{h.confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
