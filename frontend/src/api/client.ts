import axios from 'axios'
import type {
  AgingReport,
  AIAnswerResponse,
  AnomalyAlert,
  ConcentrationRisk,
  ForecastResponse,
  CategoryAnalytics,
  CSVImportResult,
  InvoiceListItem,
  InvoiceRead,
  InvoiceSummaryResponse,
  InvoiceUpdate,
  KPIs,
  MonthlyExpense,
  PaginatedResponse,
  PaymentStatusAnalytics,
  RecentInvoice,
  VATSummary,
  VendorAnalytics,
  VendorWithStats,
} from '../types'

const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api'

const http = axios.create({ baseURL: BASE })

// ─── Invoices ────────────────────────────────────────────────────────────────

export interface ListInvoicesParams {
  page?: number
  page_size?: number
  search?: string
  vendor_id?: number
  payment_status?: string
  category?: string
  date_from?: string
  date_to?: string
  sort?: string
  order?: 'asc' | 'desc'
}

export const invoicesApi = {
  list: (params: ListInvoicesParams = {}) =>
    http.get<PaginatedResponse<InvoiceListItem>>('/invoices', { params }).then(r => r.data),

  get: (id: number) =>
    http.get<InvoiceRead>(`/invoices/${id}`).then(r => r.data),

  update: (id: number, data: InvoiceUpdate) =>
    http.put<InvoiceRead>(`/invoices/${id}`, data).then(r => r.data),

  delete: (id: number) =>
    http.delete(`/invoices/${id}`),

  upload: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return http.post<InvoiceRead | CSVImportResult>('/invoices/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(r => r.data)
  },

  exportUrl: (params: {
    search?: string
    vendor_id?: number
    payment_status?: string
    category?: string
    date_from?: string
    date_to?: string
  } = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => { if (v) qs.set(k, String(v)) })
    const base = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api'
    return `${base}/invoices/export?${qs.toString()}`
  },

  rawText: (id: number) =>
    http.get<{ invoice_id: number; raw_text: string | null }>(`/invoices/${id}/raw-text`).then(r => r.data),

  summary: (id: number) =>
    http.post<InvoiceSummaryResponse>(`/invoices/${id}/summary`).then(r => r.data),
}

// ─── Vendors ─────────────────────────────────────────────────────────────────

export const vendorsApi = {
  list: () =>
    http.get<VendorWithStats[]>('/vendors').then(r => r.data),

  get: (id: number) =>
    http.get(`/vendors/${id}`).then(r => r.data),

  invoices: (id: number) =>
    http.get<InvoiceListItem[]>(`/vendors/${id}/invoices`).then(r => r.data),
}

// ─── Analytics ───────────────────────────────────────────────────────────────

export interface DateFilter { date_from?: string; date_to?: string }

export const analyticsApi = {
  kpis: (f?: DateFilter) =>
    http.get<KPIs>('/analytics/kpis', { params: f }).then(r => r.data),

  monthly: (f?: DateFilter) =>
    http.get<MonthlyExpense[]>('/analytics/monthly-expenses', { params: f }).then(r => r.data),

  vendors: (f?: DateFilter & { limit?: number }) =>
    http.get<VendorAnalytics[]>('/analytics/vendors', { params: f }).then(r => r.data),

  categories: (f?: DateFilter) =>
    http.get<CategoryAnalytics[]>('/analytics/categories', { params: f }).then(r => r.data),

  paymentStatus: (f?: DateFilter) =>
    http.get<PaymentStatusAnalytics[]>('/analytics/payment-status', { params: f }).then(r => r.data),

  vatSummary: (f?: DateFilter) =>
    http.get<VATSummary>('/analytics/vat-summary', { params: f }).then(r => r.data),

  recent: (limit = 8) =>
    http.get<RecentInvoice[]>('/analytics/recent-invoices', { params: { limit } }).then(r => r.data),

  anomalies: (params?: { z_threshold?: number; min_invoices?: number }) =>
    http.get<AnomalyAlert[]>('/analytics/anomalies', { params }).then(r => r.data),

  forecast: (months = 3) =>
    http.get<ForecastResponse>('/analytics/forecast', { params: { months } }).then(r => r.data),

  concentrationRisk: (f?: DateFilter) =>
    http.get<ConcentrationRisk>('/analytics/concentration-risk', { params: f }).then(r => r.data),

  aging: () =>
    http.get<AgingReport>('/analytics/aging').then(r => r.data),
}

// ─── AI ───────────────────────────────────────────────────────────────────────

export const aiApi = {
  ask: (question: string) =>
    http.post<AIAnswerResponse>('/ai/ask', { question }).then(r => r.data),

  summarize: (invoice_id: number) =>
    http.post<InvoiceSummaryResponse>(`/ai/summarize-invoice/${invoice_id}`).then(r => r.data),
}
