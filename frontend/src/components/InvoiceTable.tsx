import { useNavigate } from 'react-router-dom'
import type { InvoiceListItem } from '../types'
import { formatDate, formatMoney } from '../utils/formatters'
import StatusBadge from './StatusBadge'

interface Props { invoices: InvoiceListItem[] }

export default function InvoiceTable({ invoices }: Props) {
  const nav = useNavigate()
  if (!invoices.length) {
    return (
      <div className="empty-wrap">
        <div className="empty-title">No invoices found</div>
        <div className="empty-sub">Try adjusting your filters or upload an invoice.</div>
      </div>
    )
  }
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Invoice #</th>
            <th>Vendor</th>
            <th>Date</th>
            <th>Due</th>
            <th>Category</th>
            <th>Status</th>
            <th className="r">Total</th>
          </tr>
        </thead>
        <tbody>
          {invoices.map(inv => (
            <tr key={inv.id} className="clickable" onClick={() => nav(`/invoices/${inv.id}`)}>
              <td><span className="invoice-number">{inv.invoice_number}</span></td>
              <td>{inv.vendor.name}</td>
              <td className="dim">{formatDate(inv.invoice_date)}</td>
              <td className="dim">{formatDate(inv.due_date)}</td>
              <td className="dim">{inv.category ?? '—'}</td>
              <td><StatusBadge status={inv.payment_status} /></td>
              <td className="r">{formatMoney(inv.total_amount, inv.currency)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
