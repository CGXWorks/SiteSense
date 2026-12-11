import { useState, useEffect, useCallback } from 'react'
import { adminAPI, projectsAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import { FolderKey, UserPlus, Trash2 } from 'lucide-react'

export default function AdminAssignments() {
  const [projects, setProjects] = useState([])
  const [users, setUsers] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [selectedUserId, setSelectedUserId] = useState('')
  const [assignments, setAssignments] = useState([])
  const [loading, setLoading] = useState(true)
  const [assigning, setAssigning] = useState(false)
  const [error, setError] = useState(null)
  const [actionError, setActionError] = useState(null)

  const loadAssignments = useCallback(async (projectId) => {
    if (!projectId) return
    try {
      const res = await adminAPI.getProjectAssignments(projectId)
      setAssignments(res.data || [])
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to load assignments.')
    }
  }, [])

  const loadInitial = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const [projRes, usersRes] = await Promise.all([
        projectsAPI.getAll(),
        adminAPI.getUsers({ is_active: true }),
      ])
      const projList = projRes.data || []
      const userList = (usersRes.data || []).filter((u) => u.role === 'PROJECT_MANAGER')
      setProjects(projList)
      setUsers(userList)

      if (projList.length > 0) {
        const firstProjId = String(projList[0].id)
        setSelectedProjectId(firstProjId)
        await loadAssignments(firstProjId)
      }
      if (userList.length > 0) {
        setSelectedUserId(String(userList[0].id))
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load assignment workspace.')
    } finally {
      setLoading(false)
    }
  }, [loadAssignments])

  useEffect(() => {
    loadInitial()
  }, [loadInitial])

  const handleProjectChange = async (projectId) => {
    setSelectedProjectId(projectId)
    setActionError(null)
    await loadAssignments(projectId)
  }

  const handleAssign = async (e) => {
    e.preventDefault()
    if (!selectedProjectId || !selectedUserId) return
    setActionError(null)
    try {
      setAssigning(true)
      await adminAPI.assignProjectUser(selectedProjectId, {
        user_id: Number(selectedUserId),
        assignment_role: 'PROJECT_MANAGER',
      })
      await loadAssignments(selectedProjectId)
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to assign Project Manager.')
    } finally {
      setAssigning(false)
    }
  }

  const handleRemove = async (assignmentId) => {
    setActionError(null)
    try {
      await adminAPI.removeProjectAssignment(selectedProjectId, assignmentId)
      await loadAssignments(selectedProjectId)
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to remove assignment.')
    }
  }

  if (loading) return <LoadingSpinner message="Loading project assignments..." />
  if (error) return <ErrorMessage message={error} onRetry={loadInitial} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-bold text-gray-100 flex items-center gap-2">
          <FolderKey size={20} className="text-accent-blue" />
          <span>Project Manager Assignments</span>
        </h2>
        <p className="text-xs text-gray-400">
          Assign active Project Managers within your organization to specific construction projects
        </p>
      </div>

      {actionError && (
        <div className="p-3 rounded-lg bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
          {actionError}
        </div>
      )}

      <div className="card space-y-4">
        <form onSubmit={handleAssign} className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Select Project</label>
            <select
              value={selectedProjectId}
              onChange={(e) => handleProjectChange(e.target.value)}
              className="select-field text-sm"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.location})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Active Project Manager</label>
            <select
              value={selectedUserId}
              onChange={(e) => setSelectedUserId(e.target.value)}
              className="select-field text-sm"
            >
              {users.length === 0 ? (
                <option value="">No active Project Managers found</option>
              ) : (
                users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.email})
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <button
              type="submit"
              disabled={assigning || !selectedProjectId || !selectedUserId}
              className="btn-primary w-full flex items-center justify-center gap-2 text-sm"
            >
              <UserPlus size={16} />
              <span>{assigning ? 'Assigning...' : 'Assign Manager'}</span>
            </button>
          </div>
        </form>
      </div>

      <div className="card overflow-x-auto p-0">
        <div className="px-5 py-4 border-b border-dark-600 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-gray-200">Project Assignment History</h3>
          <span className="text-xs text-gray-500">{assignments.length} records</span>
        </div>

        {assignments.length === 0 ? (
          <div className="p-6 text-center text-sm text-gray-500">
            No managers assigned to this project yet.
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600 text-xs uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Manager</th>
                <th className="py-3 px-4">Email</th>
                <th className="py-3 px-4">Role</th>
                <th className="py-3 px-4">Assigned At</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-600">
              {assignments.map((a) => (
                <tr key={a.id} className="hover:bg-dark-700/30">
                  <td className="py-3 px-4 font-semibold text-gray-200">{a.user_full_name}</td>
                  <td className="py-3 px-4 text-gray-400">{a.user_email}</td>
                  <td className="py-3 px-4 text-gray-300">{a.assignment_role}</td>
                  <td className="py-3 px-4 text-xs text-gray-400">
                    {new Date(a.assigned_at).toLocaleString()}
                  </td>
                  <td className="py-3 px-4">
                    <span className={a.is_active ? 'badge-completed' : 'badge-on-hold'}>
                      {a.is_active ? 'Active' : 'Removed'}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-right">
                    {a.is_active && (
                      <button
                        onClick={() => handleRemove(a.id)}
                        className="p-1.5 rounded-lg text-gray-400 hover:text-accent-red hover:bg-dark-600 transition-colors"
                        title="Remove Assignment"
                      >
                        <Trash2 size={16} />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
