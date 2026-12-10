export default function RiskBadge({ risk }) {
  const normRisk = (risk || 'Medium').toString()
  const cls = {
    Low: 'badge-low',
    Medium: 'badge-medium',
    High: 'badge-high',
    low: 'badge-low',
    medium: 'badge-medium',
    high: 'badge-high'
  }[normRisk] || 'badge-medium'

  return <span className={cls}>{normRisk}</span>
}
