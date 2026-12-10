import { useState, useEffect } from 'react'
import { projectsAPI, shapAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell
} from 'recharts'
import { FlaskConical, AlertCircle, Info, Sparkles } from 'lucide-react'

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const d = payload[0]
  return (
    <div className="bg-dark-700 border border-dark-500 rounded-lg p-2.5 text-xs shadow-xl">
      <p className="text-gray-200 font-semibold">{d.payload.feature}</p>
      <p className="text-accent-blue mt-1">Impact: {typeof d.value === 'number' ? d.value.toFixed(3) : d.value}</p>
    </div>
  )
}

export default function ExplainableAI() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [loading, setLoading] = useState(true)
  const [explaining, setExplaining] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    const fetchProjects = async () => {
      try {
        setLoading(true)
        const res = await projectsAPI.getAll()
        const list = res.data || []
        setProjects(list)
        if (list.length > 0) {
          setSelectedProjectId(list[0].id)
        }
      } catch (err) {
        setError('Failed to load project list.')
      } finally {
        setLoading(false)
      }
    }
    fetchProjects()
  }, [])

  const handleExplain = async () => {
    if (!selectedProjectId) return
    try {
      setExplaining(true)
      setError(null)
      const res = await shapAPI.getExplanation(selectedProjectId)
      setResult(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to compute feature attribution.')
    } finally {
      setExplaining(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading Explainable AI engine..." />
  if (error && !projects.length) return <ErrorMessage message={error} />

  // Process data for horizontal bar chart
  const chartData = (result?.features || result?.feature_importance || result?.shap_values || [])
    .map((item) => ({
      feature: item.feature || item.name || 'Factor',
      value: Math.abs(item.value ?? item.importance ?? item.shap_value ?? 0),
      raw_value: item.value ?? item.importance ?? item.shap_value ?? 0,
      direction: (item.value ?? item.importance ?? 0) >= 0 ? 'increases delay' : 'reduces delay'
    }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 8)

  return (
    <div className="space-y-6">
      {/* Top selector */}
      <div className="card space-y-4">
        <div>
          <h3 className="text-base font-semibold text-gray-100">Model Interpretability & SHAP Attributions</h3>
          <p className="text-xs text-gray-400">Discover which variables most heavily influenced the machine learning model's delay forecast</p>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <select
            value={selectedProjectId}
            onChange={(e) => {
              setSelectedProjectId(e.target.value)
              setResult(null)
            }}
            className="select-field sm:max-w-md"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} - {p.location}
              </option>
            ))}
          </select>

          <button
            onClick={handleExplain}
            disabled={explaining || !selectedProjectId}
            className="btn-primary flex items-center justify-center gap-2"
          >
            <FlaskConical size={16} />
            <span>{explaining ? 'Analyzing...' : 'Explain Forecast'}</span>
          </button>
        </div>
      </div>

      {result && (
        <div className="space-y-6">
          {/* Fallback Warning if SHAP is unavailable */}
          {!result.available && (
            <div className="p-4 rounded-xl bg-amber-950/30 border border-amber-800/40 text-amber-300 text-xs flex items-center gap-3">
              <AlertCircle size={20} className="flex-shrink-0 text-amber-400" />
              <span>
                ⚠️ SHAP library not installed – showing XGBoost feature importance (rule-based fallback)
              </span>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Feature Impact Chart */}
            <div className="card lg:col-span-2">
              <div className="flex items-center justify-between mb-4">
                <h4 className="text-sm font-semibold text-gray-200">
                  {result.available ? 'SHAP Impact Magnitude (|Impact|)' : 'Global Feature Importance'}
                </h4>
                <span className="text-xs text-gray-500">Higher = Greater impact on timeline</span>
              </div>

              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={chartData}
                    layout="vertical"
                    margin={{ top: 5, right: 20, left: 60, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" horizontal={false} />
                    <XAxis type="number" stroke="#6b7280" tick={{ fontSize: 11 }} />
                    <YAxis
                      dataKey="feature"
                      type="category"
                      stroke="#6b7280"
                      tick={{ fontSize: 11 }}
                      width={120}
                    />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                      {chartData.map((entry, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={entry.raw_value >= 0 ? '#ef4444' : '#10b981'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Natural Language Explanation */}
            <div className="card space-y-4">
              <div className="flex items-center gap-2 text-accent-blue">
                <Sparkles size={18} />
                <h4 className="text-sm font-semibold text-gray-200">AI Narrative</h4>
              </div>

              <div className="text-xs leading-relaxed text-gray-300 space-y-3">
                {result.explanation ? (
                  <p>{result.explanation}</p>
                ) : (
                  <>
                    <p>
                      The delay prediction for this project was primarily influenced by{' '}
                      <span className="text-white font-medium">
                        {chartData[0]?.feature || 'schedule variance'}
                      </span>
                      , which accounted for the largest deviation from the baseline schedule.
                    </p>
                    <p>
                      Secondary factors include{' '}
                      <span className="text-white font-medium">
                        {chartData[1]?.feature || 'material shortages'}
                      </span>{' '}
                      and resource distribution limits at the job site.
                    </p>
                  </>
                )}
              </div>

              <div className="pt-3 border-t border-dark-600">
                <div className="flex items-center gap-2 text-xs text-gray-400">
                  <div className="w-3 h-3 rounded bg-red-500"></div>
                  <span>Increases predicted delay</span>
                </div>
                <div className="flex items-center gap-2 text-xs text-gray-400 mt-1">
                  <div className="w-3 h-3 rounded bg-emerald-500"></div>
                  <span>Protects / reduces delay</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
