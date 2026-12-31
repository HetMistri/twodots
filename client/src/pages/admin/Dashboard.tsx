import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { MoneyText } from '../../components/ui/MoneyText'
import { adminApi, errorMessage, formatDateTime, isForbidden } from './shared'

function formatCount(value: number): string {
  return new Intl.NumberFormat('en-IN').format(value)
}

function StatusCounts({ title, counts }: { title: string; counts: Record<string, number> }) {
  const entries = Object.entries(counts).filter(([, count]) => count > 0)
  return (
    <section className="card" aria-label={title}>
      <h2>{title}</h2>
      {entries.length === 0 ? (
        <p className="small mut" style={{ marginTop: 12 }}>No records yet.</p>
      ) : (
        <dl className="stack" style={{ marginTop: 12, gap: 8 }}>
          {entries.map(([status, count]) => (
            <div className="spread" key={status}>
              <dt className="small">{status.replaceAll('_', ' ')}</dt>
              <dd className="num" style={{ margin: 0 }}>{formatCount(count)}</dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  )
}

export default function Dashboard() {
  const auth = useAuth()
  const isSuperadmin = auth.hasRole('superadmin')
  const q = useQuery({ queryKey: ['admin', 'dashboard-summary'], queryFn: () => adminApi.dashboardSummary(), enabled: isSuperadmin })

  if (!isSuperadmin) {
    return (
      <div className="page">
        <article>
          <header className="pagehead">
            <div><h1>Admin workspace</h1><p className="sub">Your assigned sections are listed in the navigation.</p></div>
          </header>
          <section className="card">
            <h2>Review your access</h2>
            <p className="small mut" style={{ marginTop: 8 }}>Your available actions come from your permission groups. Contact a superadmin if a section you need is locked.</p>
            <Link className="btn sec" to="/admin/access" style={{ marginTop: 14 }}>View permissions</Link>
          </section>
        </article>
      </div>
    )
  }

  if (q.isLoading) return <LoadingState />
  if (q.isError && isForbidden(q.error)) {
    return (
      <div className="page"><div className="card">
        <h1>Summary unavailable for this account</h1>
        <p className="small" style={{ marginTop: 8 }}>Ask a superadmin to check your groups and permissions.</p>
        <p className="small mut" style={{ marginTop: 8 }}>Signed in as {auth.user?.email ?? 'unknown'}.</p>
      </div></div>
    )
  }
  if (q.isError) return <div className="page"><ErrorState message={errorMessage(q.error)} onRetry={() => void q.refetch()} /></div>
  if (!q.data) return null

  const counts = q.data.counts ?? {
    employees: 0,
    employers: 0,
    orders: 0,
    payments: 0,
    refunds: 0,
    entitlements: 0,
  }
  const order_status_counts = q.data.order_status_counts ?? {}
  const payment_status_counts = q.data.payment_status_counts ?? {}
  const refund_status_counts = q.data.refund_status_counts ?? {}
  const recent_activity = q.data.recent_activity ?? []
  const kpis = [
    { label: 'Employees', value: counts.employees, href: '/admin/employees' },
    { label: 'Employers', value: counts.employers, href: '/admin/employers' },
    { label: 'Orders', value: counts.orders, href: '/admin/orders' },
    { label: 'Payments', value: counts.payments, href: '/admin/payments' },
    { label: 'Purchases', value: counts.entitlements, href: '/admin/purchases' },
    { label: 'Refunds', value: counts.refunds, href: '/admin/refunds' },
  ]

  return (
    <div className="page">
      <article>
        <header className="pagehead">
          <div>
            <h1>Platform at a glance</h1>
            <p className="sub">Live totals and recent activity from the platform summary.</p>
          </div>
          <p className="cap">Updated {formatDateTime(q.data.generated_at)}</p>
        </header>

        <div className="kpi-grid">
          {kpis.map((item, index) => (
            <Link className={`kpi${index === 0 ? ' heroK' : ''}`} to={item.href} key={item.label} style={{ textDecoration: 'none' }}>
              <p className="lab">{item.label}</p>
              <p className="val">{formatCount(item.value)}</p>
              <p className="d mut">All time</p>
            </Link>
          ))}
        </div>

        <div className="grid g3" style={{ marginBottom: 16 }}>
          <StatusCounts title="Orders by status" counts={order_status_counts} />
          <StatusCounts title="Payments by status" counts={payment_status_counts} />
          <section className="card" aria-label="Refund summary">
            <h2>Refund status</h2>
            {Object.entries(refund_status_counts).filter(([, count]) => count > 0).length === 0 ? (
              <p className="small mut" style={{ marginTop: 12 }}>No refund records yet.</p>
            ) : (
              <dl className="stack" style={{ marginTop: 12, gap: 8 }}>
                {Object.entries(refund_status_counts).filter(([, count]) => count > 0).map(([status, count]) => (
                  <div className="spread" key={status}>
                    <dt className="small">{status.replaceAll('_', ' ')}</dt>
                    <dd className="num" style={{ margin: 0 }}>{formatCount(count)}</dd>
                  </div>
                ))}
              </dl>
            )}
            <p className="small" style={{ marginTop: 12 }}>Refunded amount: <MoneyText paise={q.data.refunded_amount_paise} /></p>
          </section>
        </div>

        <section className="card">
          <div className="hd"><div><h2>Recent activity</h2><p className="sub">Latest orders, payments and refunds.</p></div></div>
          {recent_activity.length === 0 ? (
            <p className="small mut">No recent activity yet.</p>
          ) : (
            <div className="tblwrap" tabIndex={0} aria-label="Recent activity table, scrollable">
              <table>
                <thead><tr><th>Type</th><th>ID</th><th>Status</th><th className="r">Amount</th><th>Date</th></tr></thead>
                <tbody>{recent_activity.map((item) => (
                  <tr key={`${item.type}-${item.id}`}>
                    <td>{item.type}</td><td className="num">#{item.id}</td><td>{item.status.replaceAll('_', ' ')}</td>
                    <td className="r"><MoneyText paise={item.amount_paise} /></td><td>{formatDateTime(item.created_at)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
        </section>
      </article>
    </div>
  )
}
