import { useState, useEffect } from 'react'

export default function ProjectForm({ initialData, onSubmit, onCancel, loading }) {
  const [formData, setFormData] = useState({
    name: '',
    location: '',
    project_manager: '',
    planned_start: new Date().toISOString().split('T')[0],
    planned_completion: new Date(Date.now() + 180 * 24 * 3600 * 1000).toISOString().split('T')[0],
    actual_progress: 0,
    planned_progress: 0,
    total_workforce: 50,
    available_workforce: 45,
    equipment_availability: 90,
    material_availability: 85,
    weather_condition: 'Good',
    budget: 1000000,
    status: 'Active',
    risk_level: 'Low'
  })

  useEffect(() => {
    if (initialData) {
      setFormData({
        name: initialData.name || '',
        location: initialData.location || '',
        project_manager: initialData.project_manager || '',
        planned_start: initialData.planned_start || '',
        planned_completion: initialData.planned_completion || '',
        actual_progress: initialData.actual_progress ?? 0,
        planned_progress: initialData.planned_progress ?? 0,
        total_workforce: initialData.total_workforce ?? 50,
        available_workforce: initialData.available_workforce ?? 45,
        equipment_availability: initialData.equipment_availability ?? 90,
        material_availability: initialData.material_availability ?? 85,
        weather_condition: initialData.weather_condition || 'Good',
        budget: initialData.budget ?? 1000000,
        status: initialData.status || 'Active',
        risk_level: initialData.risk_level || 'Low'
      })
    }
  }, [initialData])

  const handleChange = (e) => {
    const { name, value, type } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: type === 'number' ? (value === '' ? '' : Number(value)) : value
    }))
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    onSubmit(formData)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Project Name *</label>
          <input
            type="text"
            name="name"
            required
            value={formData.name}
            onChange={handleChange}
            className="input-field"
            placeholder="e.g. Apex Commercial Plaza"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Location *</label>
          <input
            type="text"
            name="location"
            required
            value={formData.location}
            onChange={handleChange}
            className="input-field"
            placeholder="e.g. Seattle, WA"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Project Manager</label>
          <input
            type="text"
            name="project_manager"
            value={formData.project_manager}
            onChange={handleChange}
            className="input-field"
            placeholder="e.g. Jane Doe"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Budget ($)</label>
          <input
            type="number"
            name="budget"
            min="0"
            value={formData.budget}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Planned Start</label>
          <input
            type="date"
            name="planned_start"
            value={formData.planned_start}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Planned Completion</label>
          <input
            type="date"
            name="planned_completion"
            value={formData.planned_completion}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Planned Progress (%)</label>
          <input
            type="number"
            name="planned_progress"
            min="0"
            max="100"
            step="0.1"
            value={formData.planned_progress}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Actual Progress (%)</label>
          <input
            type="number"
            name="actual_progress"
            min="0"
            max="100"
            step="0.1"
            value={formData.actual_progress}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Total Workforce</label>
          <input
            type="number"
            name="total_workforce"
            min="1"
            value={formData.total_workforce}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Available Workforce</label>
          <input
            type="number"
            name="available_workforce"
            min="0"
            value={formData.available_workforce}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Equipment Availability (%)</label>
          <input
            type="number"
            name="equipment_availability"
            min="0"
            max="100"
            step="0.1"
            value={formData.equipment_availability}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Material Availability (%)</label>
          <input
            type="number"
            name="material_availability"
            min="0"
            max="100"
            step="0.1"
            value={formData.material_availability}
            onChange={handleChange}
            className="input-field"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Weather Condition</label>
          <select
            name="weather_condition"
            value={formData.weather_condition}
            onChange={handleChange}
            className="select-field"
          >
            <option value="Good">Good</option>
            <option value="Fair">Fair</option>
            <option value="Poor">Poor</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Status</label>
          <select
            name="status"
            value={formData.status}
            onChange={handleChange}
            className="select-field"
          >
            <option value="Active">Active</option>
            <option value="At Risk">At Risk</option>
            <option value="Completed">Completed</option>
            <option value="On Hold">On Hold</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-400 mb-1">Risk Level</label>
          <select
            name="risk_level"
            value={formData.risk_level}
            onChange={handleChange}
            className="select-field"
          >
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
          </select>
        </div>
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-dark-600">
        <button
          type="button"
          onClick={onCancel}
          disabled={loading}
          className="btn-secondary btn-sm"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={loading}
          className="btn-primary btn-sm flex items-center gap-2"
        >
          {loading ? 'Saving...' : initialData ? 'Save Changes' : 'Create Project'}
        </button>
      </div>
    </form>
  )
}
