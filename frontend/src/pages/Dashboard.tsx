import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell,
  ComposedChart, Line, Pie, PieChart,
  ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { analyticsApi } from '../api/client'
import ChartCard from '../components/ChartCard'
import ErrorState from '../components/ErrorState'
import KPICard from '../components/KPICard'
import LoadingState from '../components/LoadingState'
import StatusBadge from '../components/StatusBadge'
import type {
  AgingReport, AnomalyAlert, CategoryAnalytics, ConcentrationRisk,
  ForecastResponse, KPIs, MonthlyExpense,
  PaymentStatusAnalytics, RecentInvoice, VendorAnalytics,
} from '../types'
import { CHART_COLORS } from '../utils/constants'
import { formatDate, formatMoney, formatMonthLabel } from '../utils/formatters'

const RISK_COLORS: Record<string, string> = {
  low: '#1A4A38', medium: '#D97706', high: '#EA580C', critical: '#B91C1C',
}
const AGING_COLORS = ['#1A4A38', '#D97706', '#EA580C', '#B91C1C']

export default function Dashboard() {
  const nav = useNavigate()
  const [kpis, setKpis]             = useState<KPIs | null>(null)
  const [monthly, setMonthly]       = useState<MonthlyExpense[]>([])
  const [vendors, setVendors]       = useState<VendorAnalytics[]>([])
  const [categories, setCategories] = useState<CategoryAnalytics[]>([])
  const [statuses, setStatuses]     = useState<PaymentStatusAnalytics[]>([])
  const [recent, setRecent]         = useState<RecentInvoice[]>([])
  const [anomalies, setAnomalies]   = useState<AnomalyAlert[]>([])
  const [forecast, setForecast]     = useState<ForecastResponse | null>(null)
  const [concentration, setConcentration] = useState<ConcentrationRisk | null>(null)
  const [aging, setAging]           = useState<AgingReport | null>(null)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState('')

  useEffect(() => {
    Promise.all([
      analyticsApi.kpis(),
      analyticsApi.monthly(),
      analyticsApi.vendors({ limit: 7 }),
      analyticsApi.categories(),
      analyticsApi.paymentStatus(),
      analyticsApi.recent(8),
      analyticsApi.anomalies({ z_threshold: 2.0, min_invoices: 2 }),
      analyticsApi.forecast(3),
      analyticsApi.concentrationRisk(),
      analyticsApi.aging(),
    ])
      .then(([k, m, v, c, s, r, a, f, cr, ag]) => {
        setKpis(k); setMonthly(m); setVendors(v)
        setCategories(c); setStatuses(s); setRecent(r)
        setAnomalies(a as AnomalyAlert[])
        setForecast(f as ForecastResponse)
        setConcentration(cr as ConcentrationRisk)
        setAging(ag as AgingReport)
      })
      .catch(() => setError('Failed to load dashboard data. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingState message="Loading dashboard..." />
  if (error)   return <ErrorState message={error} />

  const monthlyData = monthly.map(m => ({ ...m, label: formatMonthLabel(m.month) }))

  const forecastData = (forecast?.points ?? []).map(p => ({
    label: formatMonthLabel(p.month),
    actual:    p.is_forecast ? null : p.total,
    projected: p.is_forecast ? p.total : null,
    lower:     p.is_forecast ? p.lower_bound : null,
    upper:     p.is_forecast ? p.upper_bound : null,
  }))
  const splitLabel = forecastData.find(d => d.projected !== null)?.label

  const trendColor = forecast?.trend === 'growing' ? '#1A4A38'
    : forecast?.trend === 'declining' ? '#B91C1C' : '#D97706'

  const momColor = (kpis?.mom_change_pct ?? 0) >= 0 ? '#D97706' : '#1A4A38'

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Overview</h1>
        <p className="page-subtitle">Spending across all vendors and categories.</p>
      </div>

      {/* KPIs */}
      <div className="kpi-grid">
        <KPICard label="Total Expenses"  value={formatMoney(kpis?.total_expenses)}         accent />
        <KPICard label="Total VAT"       value={formatMoney(kpis?.total_vat)} />
        <KPICard label="Invoices"        value={String(kpis?.number_of_invoices ?? 0)} />
        <KPICard label="Avg Invoice"     value={formatMoney(kpis?.average_invoice_amount)} />
        <KPICard label="Paid"            value={formatMoney(kpis?.paid_amount)}            sub="collected" />
        <KPICard label="Unpaid"          value={formatMoney(kpis?.unpaid_amount)}          sub="outstanding" />
        <KPICard label="Overdue"         value={formatMoney(kpis?.overdue_amount)}         sub="past due" />
        <KPICard
          label="MoM Velocity"
          value={
            kpis?.mom_change_pct != null
              ? `${kpis.mom_change_pct >= 0 ? '+' : ''}${kpis.mom_change_pct.toFixed(1)}%`
              : '—'
          }
          sub={
            kpis?.current_month_total != null
              ? `${formatMoney(kpis.current_month_total)} vs ${formatMoney(kpis.prev_month_total ?? 0)}`
              : 'month-over-month'
          }
        />
      </div>

      {/* Concentration Risk + Anomaly Alerts */}
      <div style={{ display: 'grid', gridTemplateColumns: concentration ? '340px 1fr' : '1fr', gap: '1.25rem', marginBottom: '1.5rem' }}>

        {concentration && (
          <div className="card" style={{ alignSelf: 'start' }}>
            <div className="card-header">
              <span className="card-title">Vendor Concentration</span>
              <span style={{
                fontSize: '0.72rem', fontWeight: 700, padding: '2px 8px', borderRadius: 3,
                textTransform: 'uppercase', letterSpacing: '0.04em',
                background: `${RISK_COLORS[concentration.risk_level]}18`,
                color: RISK_COLORS[concentration.risk_level],
                border: `1px solid ${RISK_COLORS[concentration.risk_level]}33`,
              }}>
                {concentration.risk_level}
              </span>
            </div>
            <div className="card-body" style={{ padding: '12px 20px' }}>
              <div style={{ marginBottom: 12 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <span style={{ fontSize: '0.78rem', color: 'var(--ink-4)' }}>CR3 — Top-3 concentration</span>
                  <span style={{ fontSize: '0.78rem', fontWeight: 700, fontFamily: 'var(--font-mono)',
                    color: RISK_COLORS[concentration.risk_level] }}>
                    {(concentration.concentration_ratio * 100).toFixed(1)}%
                  </span>
                </div>
                <div style={{ height: 6, borderRadius: 3, background: 'var(--border)', overflow: 'hidden' }}>
                  <div style={{
                    height: '100%', borderRadius: 3,
                    width: `${concentration.concentration_ratio * 100}%`,
                    background: RISK_COLORS[concentration.risk_level],
                    transition: 'width 0.6s ease',
                  }} />
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 2 }}>
                  {['40%', '60%', '80%'].map(m => (
                    <span key={m} style={{ fontSize: '0.65rem', color: 'var(--ink-4)' }}>{m}</span>
                  ))}
                </div>
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--ink-3)', marginBottom: 10, lineHeight: 1.4 }}>
                {concentration.risk_label}
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--ink-4)', marginBottom: 4 }}>HHI index: {concentration.hhi.toFixed(0)}</div>
              {concentration.top3_vendors.map((v, i) => (
                <div key={v} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                  <span style={{ width: 6, height: 6, borderRadius: '50%', background: CHART_COLORS[i], flexShrink: 0 }} />
                  <span style={{ fontSize: '0.8rem', color: 'var(--ink-2)', flex: 1 }}>{v}</span>
                  <span style={{ fontSize: '0.75rem', color: 'var(--ink-4)', fontFamily: 'var(--font-mono)' }}>#{i + 1}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {anomalies.length > 0 && (
          <div className="card">
            <div className="card-header">
              <span className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{
                  display: 'inline-block', width: 8, height: 8, borderRadius: '50%',
                  background: anomalies.some(a => a.severity === 'critical') ? '#B91C1C' : '#D97706',
                  boxShadow: anomalies.some(a => a.severity === 'critical')
                    ? '0 0 0 3px rgba(185,28,28,0.15)' : '0 0 0 3px rgba(217,119,6,0.15)',
                }} />
                Spend Anomalies
              </span>
              <span style={{ fontSize: '0.75rem', color: 'var(--ink-4)' }}>
                {anomalies.length} invoice{anomalies.length !== 1 ? 's' : ''} flagged · z-score analysis
              </span>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Invoice</th><th>Vendor</th><th>Date</th>
                    <th className="r">Amount</th><th className="r">Avg</th>
                    <th className="r">+%</th><th className="r">Z</th><th>Sev.</th>
                  </tr>
                </thead>
                <tbody>
                  {anomalies.map(a => (
                    <tr key={a.invoice_id} className="clickable" onClick={() => nav(`/invoices/${a.invoice_id}`)}>
                      <td><span className="invoice-number">{a.invoice_number}</span></td>
                      <td>{a.vendor_name}</td>
                      <td className="dim">{formatDate(a.invoice_date)}</td>
                      <td className="r">{formatMoney(a.amount)}</td>
                      <td className="r dim">{formatMoney(a.vendor_mean)}</td>
                      <td className="r" style={{ color: a.severity === 'critical' ? '#B91C1C' : '#D97706', fontWeight: 600 }}>
                        +{a.deviation_pct.toFixed(0)}%
                      </td>
                      <td className="r" style={{ fontFamily: 'var(--font-mono)', fontSize: '0.82rem' }}>
                        {a.z_score.toFixed(1)}σ
                      </td>
                      <td>
                        <span style={{
                          display: 'inline-block', padding: '2px 7px', borderRadius: 3,
                          fontSize: '0.7rem', fontWeight: 700, letterSpacing: '0.04em', textTransform: 'uppercase',
                          background: a.severity === 'critical' ? 'rgba(185,28,28,0.08)' : 'rgba(217,119,6,0.08)',
                          color: a.severity === 'critical' ? '#B91C1C' : '#D97706',
                          border: `1px solid ${a.severity === 'critical' ? 'rgba(185,28,28,0.2)' : 'rgba(217,119,6,0.2)'}`,
                        }}>
                          {a.severity}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* Monthly + Payment status */}
      <div className="chart-grid">
        <ChartCard title="Monthly Expenses">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={monthlyData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="var(--chart-1)" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="var(--chart-1)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: 'var(--ink-4)' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: 'var(--ink-4)' }} axisLine={false} tickLine={false}
                tickFormatter={v => `€${(v / 1000).toFixed(0)}k`} />
              <Tooltip formatter={(v: number) => [formatMoney(v), 'Total']}
                contentStyle={{ border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }}
                labelStyle={{ color: 'var(--ink-2)' }} />
              <Area dataKey="total" stroke="var(--chart-1)" strokeWidth={2} fill="url(#grad)" dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Payment Status">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={statuses} dataKey="total" nameKey="status"
                cx="50%" cy="50%" innerRadius="55%" outerRadius="80%"
                paddingAngle={3} strokeWidth={0}>
                {statuses.map((s, i) => <Cell key={s.status} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
              </Pie>
              <Tooltip formatter={(v: number) => [formatMoney(v)]}
                contentStyle={{ border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Cash Flow Forecast */}
      {forecast && forecast.points.length > 0 && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <div className="card-header">
            <span className="card-title">Cash Flow Forecast</span>
            <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--ink-4)' }}>
                Linear regression · R²={forecast.r_squared.toFixed(2)}
              </span>
              <span style={{
                fontSize: '0.72rem', fontWeight: 700, padding: '2px 8px', borderRadius: 3,
                textTransform: 'uppercase', letterSpacing: '0.04em',
                background: `${trendColor}18`, color: trendColor,
                border: `1px solid ${trendColor}33`,
              }}>
                {forecast.trend === 'growing' ? '↑ Growing' : forecast.trend === 'declining' ? '↓ Declining' : '→ Stable'}
                {' '}{forecast.slope_per_month >= 0 ? '+' : ''}{formatMoney(forecast.slope_per_month)}/mo
              </span>
            </div>
          </div>
          <div style={{ height: 220, padding: '12px 20px 8px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={forecastData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="fgrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="var(--chart-1)" stopOpacity={0.15} />
                    <stop offset="95%" stopColor="var(--chart-1)" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="pgrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#D97706" stopOpacity={0.10} />
                    <stop offset="95%" stopColor="#D97706" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: 'var(--ink-4)' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: 'var(--ink-4)' }} axisLine={false} tickLine={false}
                  tickFormatter={v => `€${(v / 1000).toFixed(0)}k`} />
                <Tooltip
                  formatter={(v: number | null, name: string) => {
                    if (v == null) return [null, name]
                    const labels: Record<string, string> = { actual: 'Actual', projected: 'Forecast', upper: '80% Upper', lower: '80% Lower' }
                    return [formatMoney(v), labels[name] ?? name]
                  }}
                  contentStyle={{ border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }}
                />
                {splitLabel && (
                  <ReferenceLine x={splitLabel} stroke="var(--border-dark)" strokeDasharray="4 4"
                    label={{ value: 'Forecast →', position: 'insideTopRight', fontSize: 10, fill: 'var(--ink-4)' }} />
                )}
                <Area dataKey="actual" stroke="var(--chart-1)" strokeWidth={2} fill="url(#fgrad)" dot={false} connectNulls />
                <Area dataKey="projected" stroke="#D97706" strokeWidth={2} strokeDasharray="5 4"
                  fill="url(#pgrad)" dot={{ r: 3, fill: '#D97706', strokeWidth: 0 }} connectNulls />
                <Line dataKey="upper" stroke="#D97706" strokeWidth={1} strokeDasharray="2 3"
                  dot={false} strokeOpacity={0.5} connectNulls />
                <Line dataKey="lower" stroke="#D97706" strokeWidth={1} strokeDasharray="2 3"
                  dot={false} strokeOpacity={0.5} connectNulls />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div style={{ padding: '0 20px 12px', fontSize: '0.72rem', color: 'var(--ink-4)' }}>
            Shaded band = 80% prediction interval. Based on {forecast.points.filter(p => !p.is_forecast).length} months of data.
          </div>
        </div>
      )}

      {/* Invoice Aging Report */}
      {aging && aging.total_outstanding > 0 && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <div className="card-header">
            <span className="card-title">Invoice Aging</span>
            <div style={{ display: 'flex', gap: 16, alignItems: 'center' }}>
              <span style={{ fontSize: '0.75rem', color: 'var(--ink-4)' }}>
                Outstanding: <strong style={{ color: 'var(--ink-2)' }}>{formatMoney(aging.total_outstanding)}</strong>
              </span>
              {aging.most_overdue_vendor && (
                <span style={{ fontSize: '0.75rem', color: 'var(--ink-4)' }}>
                  Most overdue: <strong style={{ color: '#B91C1C' }}>{aging.most_overdue_vendor}</strong>
                  {' '}({formatMoney(aging.most_overdue_amount ?? 0)})
                </span>
              )}
            </div>
          </div>
          <div style={{ padding: '16px 20px' }}>
            <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
              {aging.buckets.map((b, i) => {
                const maxAmount = Math.max(...aging.buckets.map(x => x.total_amount), 1)
                return (
                  <div key={b.label} style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 6 }}>
                    <div style={{ fontSize: '0.7rem', color: 'var(--ink-4)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {b.label}
                    </div>
                    <div style={{ height: 80, background: 'var(--surface-2)', borderRadius: 4, display: 'flex', alignItems: 'flex-end', overflow: 'hidden' }}>
                      <div style={{
                        width: '100%',
                        height: `${(b.total_amount / maxAmount) * 100}%`,
                        minHeight: b.count > 0 ? 4 : 0,
                        background: AGING_COLORS[i],
                        borderRadius: '4px 4px 0 0',
                        opacity: b.count === 0 ? 0.15 : 1,
                        transition: 'height 0.5s ease',
                      }} />
                    </div>
                    <div style={{ textAlign: 'center' }}>
                      <div style={{
                        fontSize: '0.82rem', fontWeight: 700,
                        color: b.count > 0 ? AGING_COLORS[i] : 'var(--ink-4)',
                        fontFamily: 'var(--font-mono)',
                      }}>
                        {formatMoney(b.total_amount)}
                      </div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--ink-4)' }}>
                        {b.count} invoice{b.count !== 1 ? 's' : ''}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
            {/* Proportional strip */}
            <div style={{ display: 'flex', height: 6, borderRadius: 3, overflow: 'hidden', gap: 2 }}>
              {aging.buckets.map((b, i) =>
                b.total_amount > 0 ? (
                  <div
                    key={b.label}
                    title={`${b.label}: ${formatMoney(b.total_amount)}`}
                    style={{
                      flex: b.total_amount / aging.total_outstanding,
                      background: AGING_COLORS[i],
                      borderRadius: 2,
                    }}
                  />
                ) : null
              )}
            </div>
          </div>
        </div>
      )}

      {/* Vendor bar + Category donut */}
      <div className="chart-grid">
        <ChartCard title="Top Vendors by Spend">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={vendors} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 11, fill: 'var(--ink-4)' }} axisLine={false} tickLine={false}
                tickFormatter={v => `€${(v / 1000).toFixed(0)}k`} />
              <YAxis type="category" dataKey="vendor_name" width={110}
                tick={{ fontSize: 11, fill: 'var(--ink-2)' }} axisLine={false} tickLine={false} />
              <Tooltip formatter={(v: number) => [formatMoney(v), 'Spent']}
                contentStyle={{ border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }} />
              <Bar dataKey="total_spent" radius={[0, 3, 3, 0]}>
                {vendors.map((_, i) => <Cell key={i} fill={i === 0 ? 'var(--chart-1)' : 'var(--border-dark)'} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Spend by Category">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={categories} dataKey="total" nameKey="category"
                cx="50%" cy="50%" outerRadius="80%" paddingAngle={2} strokeWidth={0}>
                {categories.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
              </Pie>
              <Tooltip formatter={(v: number) => [formatMoney(v)]}
                contentStyle={{ border: '1px solid var(--border)', borderRadius: 4, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {/* Recent invoices */}
      <div className="card">
        <div className="card-header">
          <span className="card-title">Recent Invoices</span>
          <button className="btn btn-ghost btn-sm" onClick={() => nav('/invoices')}>View all →</button>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Invoice #</th><th>Vendor</th><th>Date</th><th>Status</th><th className="r">Total</th></tr>
            </thead>
            <tbody>
              {recent.length === 0 ? (
                <tr><td colSpan={5} style={{ textAlign: 'center', padding: '32px', color: 'var(--ink-4)' }}>
                  No invoices yet. Upload one to get started.
                </td></tr>
              ) : recent.map(inv => (
                <tr key={inv.id} className="clickable" onClick={() => nav(`/invoices/${inv.id}`)}>
                  <td><span className="invoice-number">{inv.invoice_number}</span></td>
                  <td>{inv.vendor_name}</td>
                  <td className="dim">{formatDate(inv.invoice_date)}</td>
                  <td><StatusBadge status={inv.payment_status} /></td>
                  <td className="r">{formatMoney(inv.total_amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
