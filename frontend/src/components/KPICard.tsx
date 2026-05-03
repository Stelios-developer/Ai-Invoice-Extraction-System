interface Props {
  label: string
  value: string
  sub?: string
  accent?: boolean
}

export default function KPICard({ label, value, sub, accent }: Props) {
  return (
    <div className="kpi-card">
      <div className="kpi-label">{label}</div>
      <div className={`kpi-value${accent ? ' accent' : ''}`}>{value}</div>
      {sub && <div className="kpi-subtext">{sub}</div>}
    </div>
  )
}
