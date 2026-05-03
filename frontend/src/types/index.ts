// ─── Vendor ──────────────────────────────────────────────────────────────────

export interface Vendor {
  id: number
  name: string
  normalized_name: string
  tax_id: string | null
  country: string | null
  created_at: string
  updated_at: string
}

export interface VendorWithStats extends Vendor {
  total_spent: number
  invoice_count: number
  average_invoice_amount: number
}

// ─── Invoice ─────────────────────────────────────────────────────────────────

export type PaymentStatus = 'paid' | 'unpaid' | 'overdue' | 'pending'

export interface InvoiceLineItem {
  id: number
  description: string
  quantity: number
  unit_price: number
  vat_rate: number
  line_total: number
}

export interface InvoiceRead {
  id: number
  invoice_number: string
  vendor: Vendor
  invoice_date: string | null
  due_date: string | null
  currency: string
  subtotal_amount: number | null
  vat_amount: number | null
  total_amount: number
  payment_status: PaymentStatus
  category: string | null
  line_items: InvoiceLineItem[]
  source_filename: string | null
  file_type: string | null
  extraction_confidence: number | null
  raw_text?: string | null
  created_at: string
  updated_at: string
}

export interface InvoiceListItem {
  id: number
  invoice_number: string
  vendor: Vendor
  invoice_date: string | null
  due_date: string | null
  currency: string
  total_amount: number
  payment_status: PaymentStatus
  category: string | null
  created_at: string
}

export interface InvoiceUpdate {
  invoice_number?: string
  invoice_date?: string
  due_date?: string
  currency?: string
  subtotal_amount?: number
  vat_amount?: number
  total_amount?: number
  payment_status?: PaymentStatus
  category?: string
}

export interface CSVImportResult {
  created_invoices: number
  skipped_duplicates: number
  errors: string[]
  invoice_ids: number[]
}

// ─── Pagination ───────────────────────────────────────────────────────────────

export interface PaginationMeta {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface PaginatedResponse<T> {
  items: T[]
  pagination: PaginationMeta
}

// ─── Analytics ────────────────────────────────────────────────────────────────

export interface KPIs {
  total_expenses: number
  total_vat: number
  number_of_invoices: number
  average_invoice_amount: number
  paid_amount: number
  unpaid_amount: number
  overdue_amount: number
  top_vendor: string | null
  largest_invoice: number | null
  current_month_total: number | null
  prev_month_total: number | null
  mom_change_pct: number | null
}

export interface MonthlyExpense {
  month: string
  total: number
  vat: number
  invoice_count: number
}

export interface VendorAnalytics {
  vendor_id: number
  vendor_name: string
  total_spent: number
  invoice_count: number
  average_invoice_amount: number
}

export interface CategoryAnalytics {
  category: string
  total: number
  invoice_count: number
}

export interface PaymentStatusAnalytics {
  status: string
  count: number
  total: number
}

export interface RecentInvoice {
  id: number
  invoice_number: string
  vendor_name: string
  invoice_date: string | null
  total_amount: number
  payment_status: string
}

export interface VATSummary {
  total_vat: number
  total_subtotal: number
  total_with_vat: number
  by_rate: Record<string, unknown>[]
}

// ─── AI ───────────────────────────────────────────────────────────────────────

export interface AISource {
  invoice_id: number
  invoice_number: string
}

export interface AIAnswerResponse {
  question: string
  answer: string
  mode: 'rule_based' | 'llm'
  confidence: number
  sources: AISource[]
}

export interface InvoiceSummaryResponse {
  invoice_id: number
  summary: string
  mode: 'rule_based' | 'llm'
  confidence: number | null
}

// ─── Anomaly Detection ────────────────────────────────────────────────────────

export interface AnomalyAlert {
  invoice_id: number
  invoice_number: string
  vendor_id: number
  vendor_name: string
  invoice_date: string | null
  amount: number
  vendor_mean: number
  vendor_stddev: number
  z_score: number
  deviation_pct: number
  severity: 'warning' | 'critical'
  reason: string
}

// ─── Forecast ─────────────────────────────────────────────────────────────────

export interface ForecastPoint {
  month: string
  total: number
  is_forecast: boolean
  lower_bound: number
  upper_bound: number
}

export interface ForecastResponse {
  points: ForecastPoint[]
  slope_per_month: number
  r_squared: number
  trend: 'growing' | 'declining' | 'stable'
}

// ─── Concentration Risk ───────────────────────────────────────────────────────

export interface ConcentrationRisk {
  top3_vendors: string[]
  top3_spend: number
  total_spend: number
  concentration_ratio: number
  hhi: number
  risk_level: 'low' | 'medium' | 'high' | 'critical'
  risk_label: string
}

// ─── Invoice Aging ────────────────────────────────────────────────────────────

export interface AgingBucket {
  label: string
  days_min: number
  days_max: number | null
  count: number
  total_amount: number
}

export interface AgingReport {
  buckets: AgingBucket[]
  total_outstanding: number
  most_overdue_vendor: string | null
  most_overdue_amount: number | null
}
