import { useEffect, useState } from 'react'
import { invoicesApi } from '../api/client'
import ErrorState from '../components/ErrorState'
import InvoiceTable from '../components/InvoiceTable'
import LoadingState from '../components/LoadingState'
import type { InvoiceListItem, PaginationMeta } from '../types'
import { CATEGORIES, PAYMENT_STATUSES } from '../utils/constants'

export default function Invoices() {
  const [items, setItems]         = useState<InvoiceListItem[]>([])
  const [meta, setMeta]           = useState<PaginationMeta | null>(null)
  const [loading, setLoading]     = useState(true)
  const [error, setError]         = useState('')
  const [page, setPage]           = useState(1)
  const [search, setSearch]       = useState('')
  const [status, setStatus]       = useState('')
  const [category, setCategory]   = useState('')
  const [dateFrom, setDateFrom]   = useState('')
  const [dateTo, setDateTo]       = useState('')

  const PAGE_SIZE = 15

  const load = (p = page) => {
    setLoading(true); setError('')
    invoicesApi.list({
      page: p, page_size: PAGE_SIZE,
      search: search || undefined,
      payment_status: status || undefined,
      category: category || undefined,
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
      sort: 'invoice_date', order: 'desc',
    })
      .then(r => { setItems(r.items); setMeta(r.pagination) })
      .catch(() => setError('Failed to load invoices.'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load(1); setPage(1) }, [search, status, category, dateFrom, dateTo])
  useEffect(() => { load(page) }, [page])

  const totalPages = meta?.total_pages ?? 1

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Invoices</h1>
        <p className="page-subtitle">{meta ? `${meta.total} total` : ''}</p>
      </div>

      <div className="filter-row">
        <input
          className="input input-search"
          placeholder="Search invoice # or vendor…"
          value={search}
          onChange={e => setSearch(e.target.value)}
          style={{ width: 240 }}
        />
        <select className="input" value={status} onChange={e => setStatus(e.target.value)} style={{ width: 140 }}>
          <option value="">All statuses</option>
          {PAYMENT_STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <select className="input" value={category} onChange={e => setCategory(e.target.value)} style={{ width: 160 }}>
          <option value="">All categories</option>
          {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <input type="date" className="input" value={dateFrom} onChange={e => setDateFrom(e.target.value)}
          style={{ width: 148 }} title="From date" />
        <input type="date" className="input" value={dateTo} onChange={e => setDateTo(e.target.value)}
          style={{ width: 148 }} title="To date" />
        {(search || status || category || dateFrom || dateTo) && (
          <button className="btn btn-ghost btn-sm" onClick={() => {
            setSearch(''); setStatus(''); setCategory(''); setDateFrom(''); setDateTo('')
          }}>Clear</button>
        )}
      </div>

      <div className="card">
        {loading ? (
          <LoadingState />
        ) : error ? (
          <ErrorState message={error} />
        ) : (
          <>
            <InvoiceTable invoices={items} />
            {meta && meta.total > PAGE_SIZE && (
              <div className="pagination">
                <span>{meta.total} invoices — page {page} of {totalPages}</span>
                <div className="pagination-controls">
                  <button className="page-btn" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>‹</button>
                  {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => {
                    const n = i + 1
                    return (
                      <button key={n} className={`page-btn${n === page ? ' active' : ''}`} onClick={() => setPage(n)}>
                        {n}
                      </button>
                    )
                  })}
                  <button className="page-btn" disabled={page >= totalPages} onClick={() => setPage(p => p + 1)}>›</button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
