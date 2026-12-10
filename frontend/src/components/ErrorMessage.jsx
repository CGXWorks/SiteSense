import { AlertCircle, RotateCcw } from 'lucide-react'

export default function ErrorMessage({
  message = 'An unexpected error occurred.',
  onRetry = null
}) {
  return (
    <div className="card border-red-900/50 bg-red-950/20 p-6 flex flex-col items-center text-center space-y-3">
      <div className="p-3 bg-red-900/30 text-red-400 rounded-full">
        <AlertCircle size={28} />
      </div>
      <p className="text-gray-200 font-medium">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="btn-secondary btn-sm flex items-center gap-2 mt-2"
        >
          <RotateCcw size={14} />
          <span>Try Again</span>
        </button>
      )}
    </div>
  )
}
