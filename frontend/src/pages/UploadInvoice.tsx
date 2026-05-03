import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { invoicesApi } from '../api/client'
import UploadBox from '../components/UploadBox'
import type { CSVImportResult, InvoiceRead } from '../types'
import { formatMoney } from '../utils/formatters'

type UploadState = 'idle' | 'uploading' | 'done' | 'error'

export default function UploadInvoice() {
  const nav = useNavigate()
  const [state, setState] = useState<UploadState>('idle')
  const [result, setResult] = useState<InvoiceRead | CSVImportResult | null>(null)
  const [errMsg, setErrMsg] = useState('')

  const isCSVResult = (r: any): r is CSVImportResult =>
    r && typeof r.created_invoices === 'number'

  const handleFile = async (file: File) => {
    setState('uploading')
    setResult(null); setErrMsg('')
    try {
      const res = await invoicesApi.upload(file)
      setResult(res)
      setState('done')
    } catch (e: any) {
      const msg = e?.response?.data?.error?.message ?? 'Upload failed. Please check the file and try again.'
      setErrMsg(msg)
      setState('error')
    }
  }

  return (
    <div style={{ maxWidth: 640 }}>
      <div className="page-header">
        <h1 className="page-title">Upload Invoice</h1>
        <p className="page-subtitle">PDF, PNG, JPG or CSV. Up to 10 MB.</p>
      </div>

      <UploadBox onFile={handleFile} disabled={state === 'uploading'} />

      {state === 'uploading' && (
        <div className="upload-progress">
          <div className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} />
          Extracting invoice data…
        </div>
      )}

      {state === 'error' && (
        <div className="upload-result error">{errMsg}</div>
      )}

      {state === 'done' && result && !isCSVResult(result) && (
        <div>
          <div className="upload-result success">
            Invoice <strong>{(result as InvoiceRead).invoice_number}</strong> extracted and saved successfully.
          </div>
          <div className="card" style={{ marginTop: 16 }}>
            <div className="card-header">
              <span className="card-title">Extracted Data Preview</span>
            </div>
            <div className="card-body" style={{ padding: '8px 20px' }}>
              {([
                ['Invoice Number', (result as InvoiceRead).invoice_number],
                ['Vendor', (result as InvoiceRead).vendor.name],
                ['Date', (result as InvoiceRead).invoice_date ?? '—'],
                ['Total', formatMoney((result as InvoiceRead).total_amount, (result as InvoiceRead).currency)],
                ['Status', (result as InvoiceRead).payment_status],
                ['Category', (result as InvoiceRead).category ?? '—'],
                ['Confidence', `${Math.round(((result as InvoiceRead).extraction_confidence ?? 0) * 100)}%`],
              ] as [string, string][]).map(([k, v]) => (
                <div className="detail-row" key={k}>
                  <span className="detail-key">{k}</span>
                  <span className="detail-val">{v}</span>
                </div>
              ))}
            </div>
            <div style={{ padding: '12px 20px', borderTop: '1px solid var(--border)', display: 'flex', gap: 8 }}>
              <button className="btn btn-primary"
                onClick={() => nav(`/invoices/${(result as InvoiceRead).id}`)}>
                View Invoice →
              </button>
              <button className="btn btn-secondary" onClick={() => setState('idle')}>
                Upload Another
              </button>
            </div>
          </div>
        </div>
      )}

      {state === 'done' && result && isCSVResult(result) && (
        <div>
          <div className="upload-result success">
            CSV import complete.
          </div>
          <div className="card" style={{ marginTop: 16 }}>
            <div className="card-header"><span className="card-title">Import Summary</span></div>
            <div className="card-body" style={{ padding: '8px 20px' }}>
              {([
                ['Invoices Created', String((result as CSVImportResult).created_invoices)],
                ['Duplicates Skipped', String((result as CSVImportResult).skipped_duplicates)],
              ] as [string, string][]).map(([k, v]) => (
                <div className="detail-row" key={k}>
                  <span className="detail-key">{k}</span>
                  <span className="detail-val">{v}</span>
                </div>
              ))}
              {(result as CSVImportResult).errors.length > 0 && (
                <div style={{ marginTop: 8 }}>
                  <div className="section-label" style={{ color: 'var(--danger)' }}>Errors</div>
                  {(result as CSVImportResult).errors.map((e, i) => (
                    <div key={i} className="text-sm" style={{ color: 'var(--danger)', padding: '2px 0' }}>{e}</div>
                  ))}
                </div>
              )}
            </div>
            <div style={{ padding: '12px 20px', borderTop: '1px solid var(--border)', display: 'flex', gap: 8 }}>
              <button className="btn btn-primary" onClick={() => nav('/invoices')}>View Invoices →</button>
              <button className="btn btn-secondary" onClick={() => setState('idle')}>Upload Another</button>
            </div>
          </div>
        </div>
      )}

      {state === 'idle' && (
        <div className="card" style={{ marginTop: 24, padding: '16px 20px' }}>
          <div className="section-label" style={{ marginBottom: 12 }}>Supported Formats</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px 24px', fontSize: '0.82rem', color: 'var(--ink-3)' }}>
            <div><span className="text-mono" style={{ color: 'var(--ink-2)' }}>PDF</span> — text-based invoices</div>
            <div><span className="text-mono" style={{ color: 'var(--ink-2)' }}>PNG / JPG</span> — image invoices (OCR optional)</div>
            <div><span className="text-mono" style={{ color: 'var(--ink-2)' }}>CSV</span> — batch import of many invoices</div>
            <div><span className="text-mono" style={{ color: 'var(--ink-4)' }}>DOCX / XLSX</span> — not yet supported</div>
          </div>
        </div>
      )}
    </div>
  )
}
