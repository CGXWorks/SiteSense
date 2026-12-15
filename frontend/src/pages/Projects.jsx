import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { projectsAPI } from '../services/api'
import { useAuth } from '../context/useAuth'
import { formatCurrencyAmount } from '../utils/formatters'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import Modal from '../components/Modal'
import ConfirmDialog from '../components/ConfirmDialog'
import ProjectForm from '../components/ProjectForm'
import StatusBadge from '../components/StatusBadge'
import RiskBadge from '../components/RiskBadge'
import { Plus, Search, Edit2, Trash2, FolderKanban } from 'lucide-react'

export default function Projects() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const isAdmin = user?.role === 'ADMIN'
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Filtering
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('All')
  const [riskFilter, setRiskFilter] = useState('All')

  // Modals state
  const [isFormOpen, setIsFormOpen] = useState(false)
  const [editingProject, setEditingProject] = useState(null)
  const [formLoading, setFormLoading] = useState(false)

  const [deleteId, setDeleteId] = useState(null)

  const fetchProjects = async () => {
    try {
      setLoading(true)
      setError(null)
      const res = await projectsAPI.getAll()
      setProjects(res.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch projects. Please ensure backend is running.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchProjects()
  }, [])

  const filteredProjects = useMemo(() => {
    return projects.filter(p => {
      const q = search.toLowerCase()
      const matchSearch =
        (p.name || '').toLowerCase().includes(q) ||
        (p.project_code || '').toLowerCase().includes(q) ||
        (p.location || '').toLowerCase().includes(q) ||
        (p.project_manager || '').toLowerCase().includes(q)
      const effectiveStatus = p.lifecycle_status || p.status
      const matchStatus = statusFilter === 'All' || effectiveStatus === statusFilter || p.status === statusFilter
      const matchRisk =
        riskFilter === 'All' ||
        (p.has_genuine_risk && p.risk_level === riskFilter)
      return matchSearch && matchStatus && matchRisk
    })
  }, [projects, search, statusFilter, riskFilter])

  const handleOpenCreate = () => {
    setEditingProject(null)
    setIsFormOpen(true)
  }

  const handleOpenEdit = (project, e) => {
    e.stopPropagation()
    setEditingProject(project)
    setIsFormOpen(true)
  }

  const handleOpenDelete = (id, e) => {
    e.stopPropagation()
    setDeleteId(id)
  }

  const handleSave = async (data) => {
    try {
      setFormLoading(true)
      if (editingProject) {
        await projectsAPI.update(editingProject.id, data)
      } else {
        await projectsAPI.setup(data)
      }
      setIsFormOpen(false)
      fetchProjects()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to save project.')
    } finally {
      setFormLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!deleteId) return
    try {
      await projectsAPI.delete(deleteId)
      setDeleteId(null)
      fetchProjects()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete project.')
    }
  }

  if (loading) return <LoadingSpinner message="Loading projects..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchProjects} />

  return (
    <div className="space-y-6">
      {/* Top action row */}
      <div className="flex flex-col sm:flex-row gap-4 items-stretch sm:items-center justify-between">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          <div className="relative flex-1 min-w-[200px] max-w-md">
            <Search className="absolute left-3 top-2.5 text-gray-500" size={16} />
            <input
              type="text"
              placeholder="Search projects by name, location, PM..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input-field pl-9 text-sm"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="select-field w-auto text-sm"
          >
            <option value="All">All Statuses</option>
            <option value="Planning">Planning</option>
            <option value="Active">Active</option>
            <option value="On Hold">On Hold</option>
            <option value="Completed">Completed</option>
            <option value="Cancelled">Cancelled</option>
            <option value="At Risk">At Risk (Legacy)</option>
          </select>

          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="select-field w-auto text-sm"
          >
            <option value="All">All Risks</option>
            <option value="Low">Low Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="High">High Risk</option>
          </select>
        </div>

        {isAdmin && (
          <button
            onClick={handleOpenCreate}
            className="btn-primary flex items-center justify-center gap-2 text-sm"
          >
            <Plus size={16} />
            <span>New Project</span>
          </button>
        )}
      </div>

      {/* Projects Table */}
      {filteredProjects.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No projects found"
          description={
            isAdmin
              ? 'Try adjusting your search filters or create a new construction project.'
              : 'No projects are currently assigned to your account.'
          }
          action={
            isAdmin ? (
              <button onClick={handleOpenCreate} className="btn-primary btn-sm flex items-center gap-2">
                <Plus size={14} />
                <span>Create Project</span>
              </button>
            ) : null
          }
        />
      ) : (
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600 text-xs uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Project / Code</th>
                <th className="py-3 px-4">Location</th>
                <th className="py-3 px-4">Manager</th>
                <th className="py-3 px-4">Approved Budget</th>
                <th className="py-3 px-4">Planned Dates</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Risk</th>
                {isAdmin && <th className="py-3 px-4 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-600">
              {filteredProjects.map((p) => (
                <tr
                  key={p.id}
                  onClick={() => navigate(`/projects/${p.id}`)}
                  className="hover:bg-dark-700/40 cursor-pointer transition-colors"
                >
                  <td className="py-3.5 px-4">
                    <div className="font-semibold text-gray-200 hover:text-accent-blue transition-colors">
                      {p.name}
                    </div>
                    {p.project_code && (
                      <span className="text-[11px] font-mono text-gray-500">{p.project_code}</span>
                    )}
                  </td>
                  <td className="py-3.5 px-4 text-gray-400">{p.location || '-'}</td>
                  <td className="py-3.5 px-4 text-gray-400">{p.project_manager || 'Unassigned'}</td>
                  <td className="py-3.5 px-4 text-gray-200 font-medium whitespace-nowrap">
                    {formatCurrencyAmount(p.approved_budget_amount ?? p.budget, p.currency_code)}
                  </td>
                  <td className="py-3.5 px-4 text-xs text-gray-400 whitespace-nowrap">
                    {p.planned_start} → {p.planned_completion}
                  </td>
                  <td className="py-3.5 px-4">
                    <StatusBadge status={p.lifecycle_status || p.status} />
                  </td>
                  <td className="py-3.5 px-4">
                    {p.has_genuine_risk ? (
                      <RiskBadge risk={p.risk_level} />
                    ) : (
                      <span className="text-xs text-gray-500 italic">Not Evaluated</span>
                    )}
                  </td>
                  {isAdmin && (
                    <td className="py-3.5 px-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={(e) => handleOpenEdit(p, e)}
                          className="p-1.5 rounded-lg text-gray-400 hover:text-accent-blue hover:bg-dark-600 transition-colors"
                          title="Edit Project"
                        >
                          <Edit2 size={16} />
                        </button>
                        <button
                          onClick={(e) => handleOpenDelete(p.id, e)}
                          className="p-1.5 rounded-lg text-gray-400 hover:text-accent-red hover:bg-dark-600 transition-colors"
                          title="Delete Project"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Modal for create/edit */}
      <Modal
        isOpen={isFormOpen}
        onClose={() => setIsFormOpen(false)}
        title={editingProject ? `Edit Project — ${editingProject.name}` : 'New Construction Project Setup'}
        size="xl"
      >
        <ProjectForm
          initialData={editingProject}
          onSubmit={handleSave}
          onCancel={() => setIsFormOpen(false)}
          loading={formLoading}
        />
      </Modal>

      {/* Confirm Delete Dialog */}
      <ConfirmDialog
        isOpen={Boolean(deleteId)}
        onClose={() => setDeleteId(null)}
        onConfirm={handleDelete}
        title="Delete Project"
        message="Are you sure you want to delete this project? All associated predictions and history will also be removed."
        confirmText="Delete"
        danger
      />
    </div>
  )
}
