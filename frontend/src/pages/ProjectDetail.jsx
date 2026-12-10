import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { projectsAPI, predictionsAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import ProgressBar from '../components/ProgressBar'
import StatusBadge from '../components/StatusBadge'
import RiskBadge from '../components/RiskBadge'
import StatCard from '../components/StatCard'
import {
  ArrowLeft, Brain, SlidersHorizontal, Users,
  Wrench, Package, CloudSun, Calendar, DollarSign
} from 'lucide-react'

export default function ProjectDetail() {
  const { id } = useParams()
  const navigate = useNavigate()

  const [project, setProject] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [predicting, setPredicting] = useState(false)

  const fetchData = async () => {
    try {
      setLoading(true)
      setError(null)
      const [projRes, histRes] = await Promise.all([
        projectsAPI.getById(id),
        predictionsAPI.getProjectHistory(id).catch(() => ({ data: [] }))
      ])
      setProject(projRes.data)
      setHistory(histRes.data || [])
    } catch (err) {
      setError('Failed to load project details.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [id])

  const handleRunPrediction = async () => {
    try {
      setPredicting(true)
      await predictionsAPI.predict({ project_id: Number(id) })
      await fetchData()
    } catch (err) {
      alert(err.response?.data?.detail || 'Prediction failed')
    } finally {
      setPredicting(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading project details..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchData} />
  if (!project) return null

  const latestPrediction = history[0] || null

  return (
    <div className="space-y-6">
      {/* Top Bar Navigation */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="flex items-center gap-3">
          <Link
            to="/projects"
            className="p-2 rounded-lg bg-dark-800 hover:bg-dark-700 text-gray-400 hover:text-gray-200 transition-colors border border-dark-600"
          >
            <ArrowLeft size={18} />
          </Link>
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-xl font-bold text-gray-100">{project.name}</h2>
              <StatusBadge status={project.status} />
              <RiskBadge risk={project.risk_level} />
            </div>
            <p className="text-xs text-gray-400 mt-0.5">{project.location} • Manager: {project.project_manager}</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate(`/simulation?projectId=${project.id}`)}
            className="btn-secondary btn-sm flex items-center gap-2"
          >
            <SlidersHorizontal size={14} />
            <span>Simulate Resources</span>
          </button>
          <button
            onClick={handleRunPrediction}
            disabled={predicting}
            className="btn-primary btn-sm flex items-center gap-2"
          >
            <Brain size={14} />
            <span>{predicting ? 'Predicting...' : 'Run New Prediction'}</span>
          </button>
        </div>
      </div>

      {/* Progress & Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card md:col-span-2">
          <h4 className="text-sm font-semibold text-gray-300 mb-2">Overall Schedule Progress</h4>
          <ProgressBar value={project.actual_progress} planned={project.planned_progress} label="Actual vs Planned" />
          <div className="flex justify-between items-center text-xs text-gray-400 mt-4 pt-3 border-t border-dark-600">
            <span>Planned Start: {project.planned_start}</span>
            <span>Target End: {project.planned_completion}</span>
          </div>
        </div>

        <StatCard
          title="Budget"
          value={`$${(project.budget || 0).toLocaleString()}`}
          Icon={DollarSign}
          colorClass="text-accent-green"
        />

        <StatCard
          title="Weather Impact"
          value={project.weather_condition || 'Good'}
          Icon={CloudSun}
          colorClass="text-accent-amber"
        />
      </div>

      {/* Resource Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Users size={18} className="text-accent-blue" />
              <span className="text-sm font-medium text-gray-300">Workforce</span>
            </div>
            <span className="text-sm font-bold text-gray-200">
              {project.available_workforce} / {project.total_workforce}
            </span>
          </div>
          <ProgressBar
            value={(project.available_workforce / (project.total_workforce || 1)) * 100}
            colorClass="bg-accent-blue"
          />
        </div>

        <div className="card">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Wrench size={18} className="text-accent-cyan" />
              <span className="text-sm font-medium text-gray-300">Equipment Availability</span>
            </div>
            <span className="text-sm font-bold text-gray-200">{project.equipment_availability}%</span>
          </div>
          <ProgressBar value={project.equipment_availability} colorClass="bg-accent-cyan" />
        </div>

        <div className="card">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Package size={18} className="text-accent-purple" />
              <span className="text-sm font-medium text-gray-300">Material Availability</span>
            </div>
            <span className="text-sm font-bold text-gray-200">{project.material_availability}%</span>
          </div>
          <ProgressBar value={project.material_availability} colorClass="bg-accent-purple" />
        </div>
      </div>

      {/* Latest Prediction Spotlight */}
      {latestPrediction && (
        <div className="card border-accent-blue/40 bg-accent-blue/5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-dark-600 gap-2">
            <div>
              <span className="text-xs uppercase tracking-wider text-accent-blue font-bold">Latest ML Forecast</span>
              <p className="text-xs text-gray-400">{new Date(latestPrediction.created_at).toLocaleString()}</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-400">Confidence:</span>
              <span className="text-xs font-semibold px-2 py-0.5 rounded bg-dark-700 text-gray-300">
                {latestPrediction.confidence}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4">
            <div>
              <p className="text-xs text-gray-400">Predicted Delay</p>
              <p className="text-3xl font-extrabold text-accent-amber mt-1">
                {latestPrediction.predicted_delay_days?.toFixed(1)} <span className="text-sm text-gray-400">days</span>
              </p>
              <div className="mt-2">
                <RiskBadge risk={latestPrediction.risk_category} />
              </div>
            </div>

            <div className="md:col-span-2">
              <p className="text-xs text-gray-400 mb-2">Automated Recommendations</p>
              <ul className="text-xs space-y-1.5 text-gray-300">
                {(() => {
                  try {
                    const recs = typeof latestPrediction.recommendations_json === 'string'
                      ? JSON.parse(latestPrediction.recommendations_json)
                      : latestPrediction.recommendations_json
                    if (Array.isArray(recs) && recs.length > 0) {
                      return recs.map((r, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span className="text-accent-blue">•</span>
                          <span>{typeof r === 'string' ? r : r.action || JSON.stringify(r)}</span>
                        </li>
                      ))
                    }
                  } catch (e) {}
                  return <li className="text-gray-500">No specific mitigations recorded.</li>
                })()}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Prediction History Table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-dark-600 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-gray-200">Historical AI Predictions</h3>
          <span className="text-xs text-gray-500">{history.length} records</span>
        </div>
        {history.length === 0 ? (
          <div className="p-6 text-center text-sm text-gray-500">No predictions made yet for this project.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-700/50 text-gray-400 border-b border-dark-600">
                <tr>
                  <th className="py-2.5 px-4">Date</th>
                  <th className="py-2.5 px-4">Predicted Delay</th>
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
        )}
      </div>
    </div>
  )
}
