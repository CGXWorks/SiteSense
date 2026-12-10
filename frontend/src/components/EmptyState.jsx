import { Inbox } from 'lucide-react'

export default function EmptyState({
  icon: Icon = Inbox,
  title = 'No data available',
  description = 'There are no items to display at this moment.',
  action = null
}) {
  return (
    <div className="card flex flex-col items-center justify-center p-12 text-center">
      <div className="p-4 rounded-full bg-dark-700 text-gray-400 mb-4">
        <Icon size={32} />
      </div>
      <h4 className="text-lg font-semibold text-gray-200 mb-1">{title}</h4>
      <p className="text-sm text-gray-400 max-w-sm mb-6">{description}</p>
      {action && <div>{action}</div>}
    </div>
  )
}
