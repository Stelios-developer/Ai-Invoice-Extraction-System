import type { PaymentStatus } from '../types'

interface Props { status: string }

export default function StatusBadge({ status }: Props) {
  const cls = `badge badge-${status}`
  return <span className={cls}>{status}</span>
}
