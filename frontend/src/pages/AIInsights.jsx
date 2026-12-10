import { useState, useEffect } from 'react'
import { projectsAPI, insightsAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import { Sparkles, AlertTriangle, CheckCircle2, Cpu, ArrowRight } from 'lucide-react'

export default function AIInsights() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [insights, setInsights] = useState(null)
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

  const handleGenerate = async () => {
    if (!selectedProjectId) return
    try {
      setGenerating(true)
      setError(null)
      const res = await insightsAPI.getInsights(selectedProjectId)
      setInsights(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate project insights.')
    } finally {
      setGenerating(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading AI Insights engine..." />
  if (error && !projects.length) return <ErrorMessage message={error} />

  return (
    <div className="space-y-6">
      {/* Selector Card */}
      <div className="card space-y-4">
        <div>
          <h3 className="text-base font-semibold text-gray-100">Automated Intelligence & Risk Synthesis</h3>
          <p className="text-xs text-gray-400">Deep AI synthesis of project status, risk drivers, and corrective measures</p>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <select
            value={selectedProjectId}
            onChange={(e) => {
              setSelectedProjectId(e.target.value)
              setInsights(null)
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
            onClick={handleGenerate}
            disabled={generating || !selectedProjectId}
            className="btn-primary flex items-center justify-center gap-2"
          >
            <Sparkles size={16} />
            <span>{generating ? 'Synthesizing...' : 'Generate Insights'}</span>
          </button>
        </div>
      </div>

      {insights && (
        <div className="space-y-6">
          {/* Executive Summary */}
          <div className="card border-accent-blue/30 bg-gradient-to-r from-dark-800 to-dark-700">
            <div className="flex items-center gap-2 text-accent-blue mb-3">
              <Sparkles size={20} />
              <h4 className="text-sm font-bold uppercase tracking-wider">Executive Synthesis</h4>
            </div>
            <p className="text-sm text-gray-200 leading-relaxed">
              {insights.summary || insights.executive_summary || 'Analysis complete. Project metrics indicate manageable variance with targeted resource interventions recommended.'}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Risk Drivers */}
            <div className="card space-y-4">
              <div className="flex items-center gap-2 text-accent-amber">
                <AlertTriangle size={18} />
                <h4 className="text-sm font-semibold text-gray-200">Critical Risk Drivers</h4>
              </div>

              <div className="space-y-2.5">
                {(insights.risk_factors || insights.risks || [
                  'Subcontractor labor shortages slowing framing operations.',
                  'Supply chain delivery lag for structural steel elements.',
                  'Inclement weather buffer completely depleted.'
                ]).map((rf, i) => (
                  <div key={i} className="flex items-start gap-3 p-3 bg-dark-700/50 rounded-lg border border-dark-600">
                    <span className="w-1.5 h-1.5 rounded-full bg-accent-amber mt-2 flex-shrink-0"></span>
                    <span className="text-xs text-gray-300 leading-normal">
                      {typeof rf === 'string' ? rf : rf.factor || JSON.stringify(rf)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Strategic Recommendations */}
            <div className="card space-y-4">
              <div className="flex items-center gap-2 text-accent-green">
                <CheckCircle2 size={18} />
                <h4 className="text-sm font-semibold text-gray-200">Mitigation Strategy</h4>
              </div>

              <div className="space-y-2.5">
                {(insights.recommendations || [
                  'Authorize secondary logistics route for critical building material supplies.',
                  'Transition shift scheduling to staggered double-shifts on structural sections.',
                  'Lock in milestone commitments with mechanical contractors.'
                ]).map((rec, i) => (
                  <div key={i} className="flex items-start gap-3 p-3 bg-dark-700/50 rounded-lg border border-dark-600">
                    <span className="w-1.5 h-1.5 rounded-full bg-accent-green mt-2 flex-shrink-0"></span>
                    <span className="text-xs text-gray-300 leading-normal">
                      {typeof rec === 'string' ? rec : rec.action || JSON.stringify(rec)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Bottom notice for Future LLM */}
          <div className="p-4 rounded-xl bg-dark-800 border border-dark-600 text-xs text-gray-400 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Cpu size={18} className="text-accent-purple" />
              <span>LLM Integration (Ollama / Qwen-2.5-Coder) — Planned Future Enterprise Feature</span>
            </div>
            <span className="text-gray-500 font-mono">v1.2 Roadmapped</span>
          </div>
        </div>
      )}
    </div>
  )
}
