import { Construction } from 'lucide-react'

export default function PlaceholderPage({ title, milestone, description }) {
  return (
    <div className="max-w-2xl mx-auto mt-8 card border-dark-500 text-center py-12 space-y-4">
      <div className="w-12 h-12 rounded-full bg-dark-700 border border-dark-500 text-accent-amber flex items-center justify-center mx-auto">
        <Construction size={24} />
      </div>
      <div className="space-y-1">
        <span className="inline-block text-xs font-mono px-2.5 py-0.5 rounded-full bg-dark-700 text-accent-amber border border-dark-500">
          Planned: {milestone}
        </span>
        <h2 className="text-xl font-bold text-gray-100 pt-2">{title}</h2>
      </div>
      <p className="text-sm text-gray-400 max-w-md mx-auto leading-relaxed">{description}</p>
    </div>
  )
}
