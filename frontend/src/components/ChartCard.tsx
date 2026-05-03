import type { ReactNode } from 'react'

interface Props {
  title: string
  children: ReactNode
  action?: ReactNode
  height?: number
}

export default function ChartCard({ title, children, action, height = 260 }: Props) {
  return (
    <div className="card">
      <div className="card-header">
        <span className="card-title">{title}</span>
        {action}
      </div>
      <div className="card-body" style={{ height, padding: '12px 8px 8px' }}>
        {children}
      </div>
    </div>
  )
}
