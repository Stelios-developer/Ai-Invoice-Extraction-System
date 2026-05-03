import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { aiApi, invoicesApi } from '../api/client'
import ErrorState from '../components/ErrorState'
import LoadingState from '../components/LoadingState'
import StatusBadge from '../components/StatusBadge'
import type { InvoiceRead, InvoiceSummaryResponse } from '../types'
import { CATEGORIES, PAYMENT_STATUSES } from '../utils/constants'
import { formatConfidence, formatDate, formatMoney } from '../utils/formatters'

export default function InvoiceDetails() {
  const { id } = useParams<{ id: string }>()
  const nav = useNavigate()
  const [invoice, setInvoice]   = useState<InvoiceRead | null>(null)
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState('')
  const [editing, setEditing]   = useState(false)
  const [saving, setSaving]     = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [summary, setSummary]   = useState<InvoiceSummaryResponse | null>(null)
  const [sumLoading, setSumLoading] = useState(false)
  const [editValues, setEditValues] = useState({
    payment_status: '', category: '', due_date: '',
  })

  useEffect(() => {
    if (!id) return
    invoicesApi.get(Number(id))
      .then(inv => {
        setInvoice(inv)
        setEditValues({
          payment_status: inv.payment_status,
          category: inv.category ?? '',
          due_date: inv.due_date ?? '',
        })
      })
      .catch(() => setError('Invoice not found.'))
      .finally(() => setLoading(false))
  }, [id])

  const save = async () => {
    if (!invoice) return
    setSaving(true)
    try {
      const updated = await invoicesApi.update(invoice.id, {
        payment_status: editValues.payment_status as any,
        category: editValues.category || undefined,
        due_date: editValues.due_date || undefined,
      })
      setInvoice(updated)
      setEditing(false)
    } catch {
      alert('Failed to save changes.')
    } finally {
      setSaving(false)
    }
  }

  const remove = async () => {
    if (!invoice || !confirm('Delete this invoice? This cannot be undone.')) return
    setDeleting(true)
    try {
      await invoicesApi.delete(invoice.id)
      nav('/invoices')
    } catch {
      alert('Failed to delete invoice.')
      setDeleting(false)
    }
  }

  const getSummary = async () => {
    if (!invoice) return
    setSumLoading(true)
    try {
      const res = await aiApi.summarize(invoice.id)
      setSummary(res)
    } catch {
      alert('Failed to fetch AI summary.')
    } finally {
      setSumLoading(false)
    }
  }

  if (loading) return <LoadingState />
  if (error || !invoice) return <ErrorState message={error || 'Invoice not found.'} />

  return (
    <div>
      <button className="back-link" onClick={() => nav(-1)}>
        ← Back
      </button>

      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 className="page-title">{invoice.invoice_number}</h1>
          <p className="page-subtitle">{invoice.vendor.name} · {formatDate(invoice.invoice_date)}</p>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <StatusBadge status={invoice.payment_status} />
          <button className="btn btn-secondary btn-sm" onClick={() => setEditing(e => !e)}>
            {editing ? 'Cancel' : 'Edit'}
          </button>
          <button className="btn btn-danger btn-sm" onClick={remove} disabled={deleting}>
            {deleting ? '…' : 'Delete'}
          </button>
        </div>
      </div>

      {/* AI Summary */}
      {summary && (
        <div className="summary-box">
          <div className="summary-mode">AI Summary · {summary.mode.replace('_', '-')}</div>
          {summary.summary}
        </div>
      )}

      {/* Edit form */}
      {editing && (
        <div className="card" style={{ marginBottom: 24, padding: 20 }}>
          <div className="card-title" style={{ marginBottom: 16 }}>Edit Invoice</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 }}>
            <div className="field">
              <label className="field-label">Payment Status</label>
              <select className="input" value={editValues.payment_status}
                onChange={e => setEditValues(v => ({ ...v, payment_status: e.target.value }))}>
                {PAYMENT_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label">Category</label>
              <select className="input" value={editValues.category}
                onChange={e => setEditValues(v => ({ ...v, category: e.target.value }))}>
                <option value="">—</option>
                {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="field">
              <label className="field-label">Due Date</label>
              <input type="date" className="input" value={editValues.due_date}
                onChange={e => setEditValues(v => ({ ...v, due_date: e.target.value }))} />
            </div>
          </div>
          <div style={{ marginTop: 16, display: 'flex', gap: 8 }}>
            <button className="btn btn-primary" onClick={save} disabled={saving}>
              {saving ? 'Saving…' : 'Save changes'}
            </button>
          </div>
        </div>
      )}

      <div className="detail-grid">
        {/* Left column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {/* Invoice metadata */}
          <div className="card">
            <div className="card-header"><span className="card-title">Invoice Details</span></div>
            <div className="card-body" style={{ padding: '8px 20px' }}>
              {[
                ['Invoice Number', <span className="text-mono text-accent">{invoice.invoice_number}</span>],
                ['Vendor', invoice.vendor.name],
                ['Tax ID', invoice.vendor.tax_id ?? '—'],
                ['Invoice Date', formatDate(invoice.invoice_date)],
                ['Due Date', formatDate(invoice.due_date)],
                ['Currency', invoice.currency],
                ['Category', invoice.category ?? '—'],
                ['File Type', invoice.file_type ?? '—'],
                ['Source File', invoice.source_filename ?? '—'],
              ].map(([k, v]) => (
                <div className="detail-row" key={String(k)}>
                  <span className="detail-key">{k}</span>
                  <span className="detail-val">{v}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Line items */}
          {invoice.line_items.length > 0 && (
            <div className="card">
              <div className="card-header"><span className="card-title">Line Items</span></div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Description</th>
                      <th className="r">Qty</th>
                      <th className="r">Unit Price</th>
                      <th className="r">VAT %</th>
                      <th className="r">Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {invoice.line_items.map(li => (
                      <tr key={li.id}>
                        <td>{li.description}</td>
                        <td className="r">{li.quantity}</td>
                        <td className="r">{formatMoney(li.unit_price, invoice.currency)}</td>
                        <td className="r">{li.vat_rate}%</td>
                        <td className="r">{formatMoney(li.line_total, invoice.currency)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Raw text */}
          {invoice.raw_text && (
            <div className="card">
              <div className="card-header">
                <span className="card-title">Extracted Text</span>
              </div>
              <div className="card-body">
                <pre className="raw-text">{invoice.raw_text}</pre>
              </div>
            </div>
          )}
        </div>

        {/* Right column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {/* Amounts */}
          <div className="card">
            <div className="card-header"><span className="card-title">Amounts</span></div>
            <div className="card-body" style={{ padding: '8px 20px' }}>
              {[
                ['Subtotal', formatMoney(invoice.subtotal_amount, invoice.currency)],
                ['VAT', formatMoney(invoice.vat_amount, invoice.currency)],
              ].map(([k, v]) => (
                <div className="detail-row" key={k}>
                  <span className="detail-key">{k}</span>
                  <span className="detail-val mono">{v}</span>
                </div>
              ))}
              <div className="detail-row" style={{ borderBottom: 'none' }}>
                <span className="detail-key" style={{ fontWeight: 600, color: 'var(--ink-2)' }}>Total</span>
                <span style={{ fontFamily: 'var(--font-mono)', fontSize: '1.15rem', fontWeight: 600, color: 'var(--ink)' }}>
                  {formatMoney(invoice.total_amount, invoice.currency)}
                </span>
              </div>
            </div>
          </div>

          {/* Extraction quality */}
          <div className="card">
            <div className="card-header"><span className="card-title">Extraction Quality</span></div>
            <div className="card-body" style={{ padding: '8px 20px' }}>
              <div className="detail-row">
                <span className="detail-key">Confidence</span>
                <span className="detail-val">{formatConfidence(invoice.extraction_confidence)}</span>
              </div>
              {invoice.extraction_confidence != null && (
                <div className="confidence-bar" style={{ margin: '4px 0 12px' }}>
                  <div className="confidence-fill" style={{ width: `${invoice.extraction_confidence * 100}%` }} />
                </div>
              )}
              <div className="detail-row" style={{ borderBottom: 'none' }}>
                <span className="detail-key">Method</span>
                <span className="detail-val mono">{invoice.file_type ?? '—'}</span>
              </div>
            </div>
          </div>

          {/* AI assistant */}
          <div className="card">
            <div className="card-header"><span className="card-title">AI Assistant</span></div>
            <div className="card-body">
              <p className="text-muted text-sm" style={{ marginBottom: 12 }}>
                Generate an executive summary of this invoice.
              </p>
              <button
                className="btn btn-primary"
                onClick={getSummary}
                disabled={sumLoading}
                style={{ width: '100%', justifyContent: 'center' }}
              >
                {sumLoading ? (
                  <><span className="spinner" style={{ width: 14, height: 14, borderWidth: 2 }} /> Generating…</>
                ) : 'Generate AI Summary'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
