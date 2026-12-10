export default function StatusBadge({ status }) {
  const normStatus = (status || 'Active').toString()
  const cls = {
    Active: 'badge-active',
    Completed: 'badge-completed',
    'On Hold': 'badge-on-hold',
    'At Risk': 'badge-at-risk',
    active: 'badge-active',
    completed: 'badge-completed',
    'on hold': 'badge-on-hold',
    'at risk': 'badge-at-risk'
  }[normStatus] || 'badge-on-hold'

  return <span className={cls}>{normStatus}</span>
}
