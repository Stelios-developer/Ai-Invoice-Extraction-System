import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { vendorsApi } from '../api/client'
import ErrorState from '../components/ErrorState'
import LoadingState from '../components/LoadingState'
import type { VendorWithStats } from '../types'
import { formatMoney } from '../utils/formatters'

export default function Vendors() {
  const nav = useNavigate()
  const [vendors, setVendors] = useState<VendorWithStats[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState('')

  useEffect(() => {
    vendorsApi.list()
      .then(setVendors)
      .catch(() => setError('Failed to load vendors.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingState />
  if (error)   return <ErrorState message={error} />

  const maxSpend = vendors[0]?.total_spent ?? 1

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Vendors</h1>
        <p className="page-subtitle">{vendors.length} vendors · ranked by total spend</p>
      </div>

      {vendors.length === 0 ? (
        <div className="empty-wrap">
          <div className="empty-title">No vendors yet</div>
          <div className="empty-sub">Upload an invoice to get started.</div>
        </div>
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th style={{ width: 32 }}>#</th>
                  <th>Vendor</th>
                  <th>Tax ID</th>
                  <th className="r">Invoices</th>
                  <th className="r">Avg Invoice</th>
                  <th className="r">Total Spend</th>
                  <th style={{ width: 160 }}>Share</th>
                </tr>
              </thead>
              <tbody>
                {vendors.map((v, i) => {
                  const pct = maxSpend > 0 ? (v.total_spent / maxSpend) * 100 : 0
                  return (
                    <tr key={v.id} className="clickable" onClick={() => nav(`/invoices?vendor_id=${v.id}`)}>
                      <td className="dim">{i + 1}</td>
                      <td>
                        <div style={{ fontWeight: 500, color: 'var(--ink)' }}>{v.name}</div>
                        {v.country && <div className="text-sm text-muted">{v.country}</div>}
                      </td>
                      <td className="mono">{v.tax_id ?? '—'}</td>
                      <td className="r">{v.invoice_count}</td>
                      <td className="r">{formatMoney(v.average_invoice_amount)}</td>
                      <td className="r" style={{ fontWeight: 500 }}>{formatMoney(v.total_spent)}</td>
                      <td>
                        <div className="vendor-bar-wrap">
                          <div className="vendor-bar-track">
                            <div className="vendor-bar-fill" style={{ width: `${pct}%` }} />
                          </div>
                          <span className="text-sm text-muted" style={{ minWidth: 36, textAlign: 'right' }}>
                            {pct.toFixed(0)}%
                          </span>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
