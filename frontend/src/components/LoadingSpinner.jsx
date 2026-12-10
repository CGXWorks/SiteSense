import { Loader2 } from 'lucide-react'

export default function LoadingSpinner({ message = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center p-12 space-y-4">
      <Loader2 className="w-8 h-8 text-accent-blue animate-spin" />
      {message && <p className="text-sm text-gray-400 font-medium">{message}</p>}
    </div>
  )
}
