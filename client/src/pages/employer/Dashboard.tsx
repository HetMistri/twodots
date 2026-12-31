import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { CreditCard, Download, Eye, Search, Shield, ShoppingCart } from 'lucide-react'
import { discoveryApi } from '../../features/discovery/api'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import { normalizePage, type BackendCart, type BackendOrderListItem, type BackendPurchase } from './shared'

async function fetchPage<T>(path: string, pageSize = 50): Promise<{ items: T[]; count: number }> {
  const data = await apiClient.get<unknown>(`${path}?page=1&page_size=${pageSize}`)
  const page = normalizePage<T>(data)
  return { items: page.results, count: page.count }
}

export default function Dashboard() {
  const profileQ = useQuery({
    queryKey: ['me-profile'],
    queryFn: () => apiClient.get<{ company_name?: string }>('/v1/auth/me/profile'),
  })
  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const purchasesQ = useQuery({
    queryKey: ['payments', 'purchases', 'list'],
    queryFn: () => fetchPage<BackendPurchase>('/v1/payments/purchases', 50),
  })
  const ordersQ = useQuery({
    queryKey: ['payments', 'orders', 'list'],
    queryFn: () => fetchPage<BackendOrderListItem>('/v1/payments/orders', 100),
  })
  const downloadsQ = useQuery({
    queryKey: ['payments', 'downloads', 'count'],
    queryFn: async () => {
      const data = await apiClient.get<unknown>('/v1/payments/downloads?page=1&page_size=1')
      return normalizePage<unknown>(data).count
    },
  })

  const isLoading = cartQ.isLoading || purchasesQ.isLoading || ordersQ.isLoading || downloadsQ.isLoading
  const anyError = cartQ.isError || purchasesQ.isError || ordersQ.isError || downloadsQ.isError
  if (isLoading) return <div className="page" aria-busy="true"><LoadingState label="Loading your overview…" /></div>
  if (anyError) {
    return <div className="page"><ErrorState message="Some dashboard figures could not be loaded. Nothing has been changed." /><Button onClick={() => { void cartQ.refetch(); void purchasesQ.refetch(); void ordersQ.refetch(); void downloadsQ.refetch() }}>Retry</Button></div>
  }

  const cart = cartQ.data
  const cartCount = cart?.items?.length ?? 0
  const purchases = purchasesQ.data?.items ?? []
  const purchasesCount = purchasesQ.data?.count ?? purchases.length
  const orders = ordersQ.data?.items ?? []
  const paidOrders = orders.filter((order) => ['paid', 'success', 'completed'].includes(order.status.toLowerCase()))
  const totalSpent = paidOrders.reduce((sum, order) => sum + (order.total_paise || 0), 0)
  const downloadsCount = downloadsQ.data ?? 0
  const recentMonths = Array.from({ length: 6 }, (_, index) => {
    const date = new Date()
    date.setDate(1)
    date.setMonth(date.getMonth() - (5 - index))
    return { key: `${date.getFullYear()}-${date.getMonth()}`, label: date.toLocaleDateString(undefined, { month: 'short' }), total: 0 }
  })
  paidOrders.forEach((order) => {
    const date = new Date(order.created_at)
    const month = recentMonths.find((item) => item.key === `${date.getFullYear()}-${date.getMonth()}`)
    if (month) month.total += order.total_paise
  })
  const maxMonthlySpend = Math.max(1, ...recentMonths.map((month) => month.total))

  return (
    <div className="page">
      <article>
        <div className="alert a-info" style={{ marginBottom: 16 }}>
          <Eye className="ic" aria-hidden="true" />
          <p className="small"><b>Overview:</b> counts are composed from your purchases, cart, verified orders, and download history.</p>
        </div>
        <div className="pagehead">
          <div><h1>{profileQ.data?.company_name || 'Employer'} — overview</h1></div>
          <div className="acts">
            <Link className="btn sec" to="/employer/downloads"><Download className="ic sm" />Download history</Link>
            <Link className="btn pri" to="/employer/search"><Search className="ic sm" />Find candidates</Link>
          </div>
        </div>

        <div className="kpi-grid">
          <div className="kpi heroK"><p className="lab"><Shield className="ic sm" />Purchased profiles</p><p className="val">{purchasesCount}</p><p className="d" style={{ color: 'var(--mist)' }}>Lifetime access</p></div>
          <div className="kpi"><span className="icchip"><ShoppingCart className="ic" /></span><p className="lab">In cart</p><p className="val">{cartCount}</p><p className="d mut">{cart?.total_paise != null ? <><MoneyText paise={cart.total_paise} /> · re-checked at checkout</> : 'Prices re-checked at checkout'}</p></div>
          <div className="kpi"><span className="icchip"><CreditCard className="ic" /></span><p className="lab">Paid order total</p><p className="val"><MoneyText paise={totalSpent} /></p><p className="d mut">Latest 100 orders</p></div>
          <div className="kpi"><span className="icchip"><Download className="ic" /></span><p className="lab">CV downloads</p><p className="val">{downloadsCount}</p><p className="d mut">Each download is logged with version</p></div>
        </div>

        <div className="grid g32">
          <div className="stack">
            <section className="card" aria-labelledby="spend-title">
              <div className="hd"><h3 id="spend-title">Spend by month</h3><span className="badge b-brand">Last 6 months</span></div>
              {paidOrders.length === 0 ? <p className="small mut">Verified order spend will appear here.</p> : (
                <div className="bars" role="img" aria-label={`Verified monthly spend: ${recentMonths.map((month) => `${month.label} ${month.total} paise`).join(', ')}`}>
                  {recentMonths.map((month) => <div className="col" key={month.key}><span className="v"><MoneyText paise={month.total} /></span><div className="cb"><span className="bar" style={{ height: `${month.total ? Math.max(4, month.total / maxMonthlySpend * 100) : 0}%` }} /></div><span className="x">{month.label}</span></div>)}
                </div>
              )}
              <p className="cap small mut" style={{ marginTop: 8 }}>Based on paid orders in the latest 100 orders response.</p>
            </section>

            <section className="card" aria-labelledby="recent-purchases-title">
              <div className="hd"><h3 id="recent-purchases-title">Recently purchased</h3><Link className="btn ghost sm" to="/employer/purchases">View all</Link></div>
              {purchases.length === 0 ? <div className="empty"><span className="eic" aria-hidden="true">∅</span><p>No purchased profiles yet.</p><Link className="btn pri" to="/employer/search">Find candidates</Link></div> : (
                <div className="stack" style={{ gap: 10 }}>{purchases.slice(0, 5).map((purchase) => <div className="row" key={purchase.id}>
                  <span className="minia">{purchase.employee_name?.slice(0, 2)?.toUpperCase() || '??'}</span>
                  <div className="trunc" style={{ flex: 1, minWidth: 170 }}><b style={{ color: 'var(--ink-900)' }}>{purchase.employee_name || `Candidate #${purchase.employee_id}`}</b><p className="cap">Purchased {new Date(purchase.created_at).toLocaleDateString()} · Order #{purchase.order_id ?? '—'}</p></div>
                  <span className="badge b-ok">Access granted</span>
                  <Link className="btn sec sm" to={`/employer/candidates/${purchase.employee_id}`}>View profile</Link>
                </div>)}</div>
              )}
            </section>
          </div>

          <div className="stack">
            <section className="card" aria-labelledby="activity-title">
              <div className="hd"><h3 id="activity-title">Purchase activity</h3><Link className="btn ghost sm" to="/employer/orders">View orders</Link></div>
              <div className="stack small" style={{ gap: 12 }}>
                <div className="spread"><span>Purchased profiles</span><b>{purchasesCount}</b></div>
                <div className="spread"><span>Orders</span><b>{ordersQ.data?.count ?? orders.length}</b></div>
                <div className="spread"><span>CV downloads</span><b>{downloadsCount}</b></div>
                <div className="div" />
                <p className="small mut">Category totals are not available from the current purchase response.</p>
              </div>
            </section>
            <section className="card" aria-labelledby="cart-title">
              <h3 id="cart-title">Cart</h3>
              <p className="small mut" style={{ margin: '8px 0 14px' }}>{cartCount} item{cartCount !== 1 ? 's' : ''} in your cart</p>
              {cartCount > 0 ? <Link className="btn pri w" to="/employer/cart">Review cart</Link> : <><p className="small mut">Your cart is empty.</p><Link className="btn sec" to="/employer/search">Find candidates</Link></>}
            </section>
          </div>
        </div>
      </article>
    </div>
  )
}
