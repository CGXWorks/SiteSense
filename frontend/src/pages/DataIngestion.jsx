import { useState, useRef } from 'react'
import { ingestionAPI } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import {
  UploadCloud, FileSpreadsheet, CheckCircle2,
  AlertTriangle, ArrowRight, Download, RefreshCw
} from 'lucide-react'

const STANDARD_COLUMNS = [
  { key: 'project_name', label: 'Project Name (Required)', required: true },
  { key: 'location', label: 'Location' },
  { key: 'planned_progress', label: 'Planned Progress (%)' },
  { key: 'actual_progress', label: 'Actual Progress (%)' },
  { key: 'workforce_total', label: 'Workforce Total' },
  { key: 'workforce_available', label: 'Workforce Available' },
  { key: 'equipment_availability', label: 'Equipment Availability (%)' },
  { key: 'material_availability', label: 'Material Availability (%)' },
  { key: 'weather_condition', label: 'Weather Condition' },
  { key: 'delay_days', label: 'Delay Days' },
]

export default function DataIngestion() {
  const [step, setStep] = useState(1)
  const [file, setFile] = useState(null)
  const [uploadResult, setUploadResult] = useState(null)
  const [mappings, setMappings] = useState({})
  const [validationResult, setValidationResult] = useState(null)
  const [importResult, setImportResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [isDragOver, setIsDragOver] = useState(false)

  const fileInputRef = useRef(null)

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0])
      setError(null)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragOver(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0])
      setError(null)
    }
  }

  // Step 1: Upload & Analyze
  const handleUpload = async () => {
    if (!file) return
    try {
      setLoading(true)
      setError(null)
      const formData = new FormData()
      formData.append('file', file)
      const res = await ingestionAPI.upload(formData)
      setUploadResult(res.data)

      // Invert backend {uploaded_col: internal_field} to {internal_field: uploaded_col}
      const initialMappings = {}
      const suggested = res.data.suggested_mappings || {}
      Object.entries(suggested).forEach(([uploadedCol, internalField]) => {
        if (internalField && internalField !== 'ignore') {
          initialMappings[internalField] = uploadedCol
        }
      })
      setMappings(initialMappings)
      setStep(2)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload and analyze file.')
    } finally {
      setLoading(false)
    }
  }

  // Step 2: Validate
  const handleValidate = async () => {
    try {
      setLoading(true)
      setError(null)
      const payload = {
        upload_id: uploadResult.upload_id,
        mappings: mappings,
      }
      const res = await ingestionAPI.validate(payload)
      setValidationResult(res.data)
      setStep(3)
    } catch (err) {
      setError(err.response?.data?.detail || 'Validation failed.')
    } finally {
      setLoading(false)
    }
  }

  // Step 3: Import
  const handleImport = async () => {
    try {
      setLoading(true)
      setError(null)
      const payload = {
        upload_id: uploadResult.upload_id,
        mappings: mappings,
      }
      const res = await ingestionAPI.importData(payload)
      setImportResult(res.data)
      setStep(4)
    } catch (err) {
      setError(err.response?.data?.detail || 'Import failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setStep(1)
    setFile(null)
    setUploadResult(null)
    setMappings({})
    setValidationResult(null)
    setImportResult(null)
    setError(null)
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Wizard Header Steps */}
      <div className="card">
        <div className="flex items-center justify-between">
          {[
            { num: 1, title: 'Upload File' },
            { num: 2, title: 'Map Columns' },
            { num: 3, title: 'Validate' },
            { num: 4, title: 'Summary' },
          ].map((s, idx) => (
            <div key={s.num} className="flex items-center flex-1 last:flex-none">
              <div className="flex items-center gap-3">
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs transition-colors
                    ${step === s.num
                      ? 'bg-accent-blue text-white ring-4 ring-accent-blue/20'
                      : step > s.num
                      ? 'bg-accent-green text-white'
                      : 'bg-dark-700 text-gray-500 border border-dark-600'
                    }`}
                >
                  {step > s.num ? <CheckCircle2 size={16} /> : s.num}
                </div>
                <span className={`text-xs font-medium hidden sm:inline ${step >= s.num ? 'text-gray-200' : 'text-gray-500'}`}>
                  {s.title}
                </span>
              </div>
              {idx < 3 && <div className="flex-1 h-0.5 bg-dark-600 mx-4 hidden sm:block"></div>}
            </div>
          ))}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-950/40 border border-red-800/50 text-red-400 text-sm flex items-center gap-3">
          <AlertTriangle size={18} className="flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Step 1: Upload */}
      {step === 1 && (
        <div className="card space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-dark-600 gap-3">
            <div>
              <h3 className="text-base font-semibold text-gray-100">Upload Dataset</h3>
              <p className="text-xs text-gray-400">Upload CSV or Excel files containing construction records or daily logs</p>
            </div>
            <div className="flex items-center gap-2">
              <a
                href="/api/ingestion/large-scale-template"
                download="construction_large_scale_dataset.csv"
                className="btn-secondary btn-sm flex items-center gap-2 text-xs"
                title="Download 3,200-row synthetic demonstration dataset"
              >
                <Download size={14} />
                <span>Large-Scale Dataset (3.2k)</span>
              </a>
              <a
                href="/api/ingestion/sample-template"
                download="construction_template.csv"
                className="btn-secondary btn-sm flex items-center gap-2 text-xs"
              >
                <Download size={14} />
                <span>Sample Template</span>
              </a>
            </div>
          </div>

          <div
            onDragOver={(e) => { e.preventDefault(); setIsDragOver(true) }}
            onDragLeave={() => setIsDragOver(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-xl p-10 flex flex-col items-center justify-center cursor-pointer transition-colors
              ${isDragOver ? 'border-accent-blue bg-accent-blue/10' : 'border-dark-500 hover:border-dark-400 bg-dark-700/20'}`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx,.xls"
              className="hidden"
              onChange={handleFileChange}
            />
            <div className="p-4 rounded-full bg-dark-700 text-accent-blue mb-3">
              <UploadCloud size={32} />
            </div>
            <p className="text-sm font-medium text-gray-200 mb-1">
              {file ? file.name : 'Click to upload or drag and drop'}
            </p>
            <p className="text-xs text-gray-500">CSV or XLSX (Max 15MB)</p>
          </div>

          <div className="flex justify-end">
            <button
              onClick={handleUpload}
              disabled={!file || loading}
              className="btn-primary flex items-center gap-2"
            >
              {loading ? 'Analyzing...' : 'Analyze & Map Columns'}
              <ArrowRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Step 2: Mapping & Preview */}
      {step === 2 && uploadResult && (
        <div className="card space-y-6">
          <div>
            <h3 className="text-base font-semibold text-gray-100">Column Mapping</h3>
            <p className="text-xs text-gray-400">Match your uploaded file columns to SiteSense data models</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {STANDARD_COLUMNS.map((col) => (
              <div key={col.key} className="p-3 bg-dark-700/40 rounded-lg border border-dark-600 flex flex-col gap-1.5">
                <span className="text-xs font-semibold text-gray-300">{col.label}</span>
                <select
                  value={mappings[col.key] || ''}
                  onChange={(e) => setMappings({ ...mappings, [col.key]: e.target.value })}
                  className="select-field text-xs py-1.5"
                >
                  <option value="">-- Unmapped --</option>
                  {(uploadResult.columns || []).map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
            ))}
          </div>

          {/* Preview Table */}
          {uploadResult.preview && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-gray-400">Dataset Preview (First 5 Rows)</h4>
              <div className="overflow-x-auto border border-dark-600 rounded-lg max-h-56">
                <table className="w-full text-left text-xs">
                  <thead className="bg-dark-700 text-gray-400">
                    <tr>
                      {(uploadResult.columns || []).map((c) => (
                        <th key={c} className="py-2 px-3 whitespace-nowrap">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-dark-600">
                    {(uploadResult.preview || []).map((row, i) => (
                      <tr key={i} className="hover:bg-dark-700/20">
                        {(uploadResult.columns || []).map((c) => (
                          <td key={c} className="py-2 px-3 text-gray-300 whitespace-nowrap">{row[c] !== undefined ? String(row[c]) : '-'}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="flex justify-between pt-4 border-t border-dark-600">
            <button onClick={() => setStep(1)} className="btn-secondary btn-sm">Back</button>
            <button onClick={handleValidate} disabled={loading} className="btn-primary btn-sm flex items-center gap-2">
              {loading ? 'Validating...' : 'Validate Dataset'}
              <ArrowRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Validation */}
      {step === 3 && validationResult && (
        <div className="card space-y-6">
          <div>
            <h3 className="text-base font-semibold text-gray-100">Validation Results</h3>
            <p className="text-xs text-gray-400">Review data quality before importing into database</p>
          </div>

          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="p-4 bg-dark-700 rounded-xl">
              <p className="text-xs text-gray-400">Total Rows</p>
              <p className="text-2xl font-bold text-gray-100 mt-1">{validationResult.total_rows || 0}</p>
            </div>
            <div className="p-4 bg-emerald-950/30 border border-emerald-800/40 rounded-xl">
              <p className="text-xs text-emerald-400">Valid Rows</p>
              <p className="text-2xl font-bold text-emerald-400 mt-1">{validationResult.valid_rows || 0}</p>
            </div>
            <div className="p-4 bg-red-950/30 border border-red-800/40 rounded-xl">
              <p className="text-xs text-red-400">Invalid Rows</p>
              <p className="text-2xl font-bold text-red-400 mt-1">{validationResult.invalid_rows || 0}</p>
            </div>
          </div>

          {validationResult.errors && validationResult.errors.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-xs font-semibold text-amber-400">Errors Detected</h4>
              <ul className="text-xs text-gray-400 space-y-1 bg-dark-700/60 p-3 rounded-lg max-h-40 overflow-y-auto">
                {validationResult.errors.map((err, i) => (
                  <li key={i} className="text-red-400">• {err}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex justify-between pt-4 border-t border-dark-600">
            <button onClick={() => setStep(2)} className="btn-secondary btn-sm">Back</button>
            <button
              onClick={handleImport}
              disabled={loading || validationResult.valid_rows === 0}
              className="btn-primary btn-sm flex items-center gap-2"
            >
              {loading ? 'Importing...' : 'Confirm & Import Data'}
              <ArrowRight size={16} />
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Summary */}
      {step === 4 && importResult && (
        <div className="card text-center py-10 space-y-4">
          <div className="w-14 h-14 bg-emerald-900/30 text-accent-green rounded-full flex items-center justify-center mx-auto border border-emerald-600/40">
            <CheckCircle2 size={32} />
          </div>
          <h3 className="text-xl font-bold text-gray-100">Import Completed Successfully</h3>
          <p className="text-sm text-gray-400 max-w-md mx-auto">
            {importResult.imported_records ?? importResult.imported_count ?? 0} records have been imported into the platform.
          </p>
          <div className="pt-4 flex justify-center gap-4">
            <button onClick={handleReset} className="btn-secondary btn-sm flex items-center gap-2">
              <RefreshCw size={14} />
              <span>Import Another File</span>
            </button>
            <a href="/projects" className="btn-primary btn-sm">
              View Projects
            </a>
          </div>
        </div>
      )}
    </div>
  )
}
