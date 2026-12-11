import { useState, useEffect, useCallback } from 'react'
import { adminAPI } from '../services/api'
import { useAuth } from '../context/useAuth'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import Modal from '../components/Modal'
import ConfirmDialog from '../components/ConfirmDialog'
import { UserPlus, Users, Shield, UserCheck, UserX } from 'lucide-react'

export default function AdminUsers() {
  const { user: currentUser } = useAuth()
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [actionError, setActionError] = useState(null)

  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [creating, setCreating] = useState(false)
  const [formState, setFormState] = useState({
    full_name: '',
    email: '',
    password: '',
    role: 'PROJECT_MANAGER',
  })

  const [deactivateTarget, setDeactivateTarget] = useState(null)

  const fetchUsers = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const res = await adminAPI.getUsers()
      setUsers(res.data || [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load organization users.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchUsers()
  }, [fetchUsers])

  const handleCreate = async (e) => {
    e.preventDefault()
    setActionError(null)
    try {
      setCreating(true)
      await adminAPI.createUser(formState)
      setIsCreateOpen(false)
      setFormState({ full_name: '', email: '', password: '', role: 'PROJECT_MANAGER' })
      await fetchUsers()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to create user account.')
    } finally {
      setCreating(false)
    }
  }

  const handleDeactivate = async () => {
    if (!deactivateTarget) return
    setActionError(null)
    try {
      await adminAPI.deactivateUser(deactivateTarget.id)
      setDeactivateTarget(null)
      await fetchUsers()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to deactivate user.')
    }
  }

  const handleReactivate = async (target) => {
    setActionError(null)
    try {
      await adminAPI.updateUser(target.id, { is_active: true })
      await fetchUsers()
    } catch (err) {
      setActionError(err.response?.data?.detail || 'Failed to activate user.')
    }
  }

  if (loading) return <LoadingSpinner message="Loading organization users..." />
  if (error) return <ErrorMessage message={error} onRetry={fetchUsers} />

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-gray-100 flex items-center gap-2">
            <Users size={20} className="text-accent-blue" />
            <span>Organization Users</span>
          </h2>
          <p className="text-xs text-gray-400">
            Create and manage Project Manager accounts within your organization
          </p>
        </div>

        <button
          onClick={() => {
            setActionError(null)
            setIsCreateOpen(true)
          }}
          className="btn-primary flex items-center gap-2 text-sm self-start sm:self-auto"
        >
          <UserPlus size={16} />
          <span>Add User</span>
        </button>
      </div>

      {actionError && (
        <div className="p-3 rounded-lg bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
          {actionError}
        </div>
      )}

      <div className="card overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="bg-dark-700/60 text-gray-400 border-b border-dark-600 text-xs uppercase tracking-wider">
            <tr>
              <th className="py-3 px-4">Full Name</th>
              <th className="py-3 px-4">Email</th>
              <th className="py-3 px-4">Role</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-dark-600">
            {users.map((u) => (
              <tr key={u.id} className="hover:bg-dark-700/30">
                <td className="py-3.5 px-4 font-semibold text-gray-200">{u.full_name}</td>
                <td className="py-3.5 px-4 text-gray-400">{u.email}</td>
                <td className="py-3.5 px-4">
                  <span
                    className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                      u.role === 'ADMIN'
                        ? 'bg-purple-950/50 text-purple-300 border-purple-700/50'
                        : 'bg-blue-950/50 text-blue-300 border-blue-700/50'
                    }`}
                  >
                    <Shield size={12} />
                    {u.role === 'ADMIN' ? 'Admin' : 'Project Manager'}
                  </span>
                </td>
                <td className="py-3.5 px-4">
                  <span className={u.is_active ? 'badge-completed' : 'badge-high'}>
                    {u.is_active ? 'Active' : 'Inactive'}
                  </span>
                </td>
                <td className="py-3.5 px-4 text-right">
                  {u.id !== currentUser?.id && (
                    u.is_active ? (
                      <button
                        onClick={() => setDeactivateTarget(u)}
                        className="btn-secondary btn-sm text-xs inline-flex items-center gap-1.5 text-red-400 hover:text-red-300"
                      >
                        <UserX size={14} />
                        <span>Deactivate</span>
                      </button>
                    ) : (
                      <button
                        onClick={() => handleReactivate(u)}
                        className="btn-secondary btn-sm text-xs inline-flex items-center gap-1.5 text-emerald-400 hover:text-emerald-300"
                      >
                        <UserCheck size={14} />
                        <span>Activate</span>
                      </button>
                    )
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} title="Create Organization User">
        <form onSubmit={handleCreate} className="space-y-4">
          {actionError && (
            <div className="p-2.5 rounded-lg bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
              {actionError}
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Full Name *</label>
            <input
              type="text"
              required
              value={formState.full_name}
              onChange={(e) => setFormState({ ...formState, full_name: e.target.value })}
              className="input-field text-sm"
              placeholder="e.g. Priya Sharma"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Email *</label>
            <input
              type="email"
              required
              value={formState.email}
              onChange={(e) => setFormState({ ...formState, email: e.target.value })}
              className="input-field text-sm"
              placeholder="priya@company.com"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Temporary Password (min 8 chars) *</label>
            <input
              type="password"
              required
              minLength={8}
              value={formState.password}
              onChange={(e) => setFormState({ ...formState, password: e.target.value })}
              className="input-field text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Role *</label>
            <select
              value={formState.role}
              onChange={(e) => setFormState({ ...formState, role: e.target.value })}
              className="select-field text-sm"
            >
              <option value="PROJECT_MANAGER">Project Manager</option>
              <option value="ADMIN">Administrator</option>
            </select>
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-dark-600">
            <button type="button" onClick={() => setIsCreateOpen(false)} className="btn-secondary btn-sm">
              Cancel
            </button>
            <button type="submit" disabled={creating} className="btn-primary btn-sm">
              {creating ? 'Creating...' : 'Create Account'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        isOpen={Boolean(deactivateTarget)}
        onClose={() => setDeactivateTarget(null)}
        onConfirm={handleDeactivate}
        title="Deactivate User"
        message={`Deactivate ${deactivateTarget?.full_name || 'this user'}? They will no longer be able to sign in and their active project assignments will be closed.`}
        confirmText="Deactivate"
        danger
      />
    </div>
  )
}
