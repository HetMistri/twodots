import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Search, ShoppingCart, Shield, Download } from 'lucide-react'
import { discoveryApi } from '../../features/discovery/api'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  normalizePage,
  type BackendCart,
  type BackendDownload,
  type BackendOrderListItem,
  type BackendPurchase,
} from './shared'

async function countOf<T>(path: string): Promise<number> {
  const data = await apiClient.get<unknown>(`${path}?page=1&page_size=1`)
  return normalizePage<T>(data).count
}

export default function Dashboard() {
  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const purchasesQ = useQuery({
    queryKey: ['payments', 'purchases', 'count'],
    queryFn: () => countOf<BackendPurchase>('/v1/payments/purchases'),
  })
  const ordersQ = useQuery({
    queryKey: ['payments', 'orders', 'count'],
    queryFn: () => countOf<BackendOrderListItem>('/v1/payments/orders'),
  })
  const downloadsQ = useQuery({
    queryKey: ['payments', 'downloads', 'count'],
    queryFn: () => countOf<BackendDownload>('/v1/payments/downloads'),
  })

  const isLoading = cartQ.isLoading || purchasesQ.isLoading || ordersQ.isLoading || downloadsQ.isLoading
  const anyError = cartQ.isError || purchasesQ.isError || ordersQ.isError || downloadsQ.isError

  if (isLoading) {
    return (
      <div className="page" aria-busy="true"><LoadingState label="Loading your overview…" /></div>
    )
  }

  if (anyError) {
    return (
      <div className="page">
        <article>
          <ErrorState message="Some dashboard figures could not be loaded. Nothing has been changed." />
          <Button
            onClick={() => {
              void cartQ.refetch()
              void purchasesQ.refetch()
              void ordersQ.refetch()
              void downloadsQ.refetch()
            }}
          >
            Retry
          </Button>
        </article>
      </div>
    )
  }

  const cart = cartQ.data
  const cartCount = cart?.items?.length ?? 0
  const cartTotal = cart?.total_paise ?? 0
  const purchasesCount = purchasesQ.data ?? 0
  const ordersCount = ordersQ.data ?? 0
  const downloadsCount = downloadsQ.data ?? 0
  return (
    <div className="page">
      <article>
        <div className="pagehead">
          <div>
            <h1>Overview</h1>
          </div>
          <div className="acts">
            <Link className="btn sec" to="/employer/downloads">
              <Download className="ic sm" />
              Download history
            </Link>
            <Link className="btn pri" to="/employer/search">
              <Search className="ic sm" />
              Find candidates
            </Link>
          </div>
        </div>

        <div className="kpi-grid">
          <div className="kpi heroK">
            <p className="lab">
              <Shield className="ic sm" /> Purchased profiles
            </p>
            <p className="val">{purchasesCount}</p>
            <p className="d" style={{ color: 'var(--mist)' }}>
              <span className="up" style={{ color: 'var(--frost)' }}>+{purchasesCount}</span> total
            </p>
          </div>
          <div className="kpi">
            <span className="icchip">
              <ShoppingCart className="ic" />
            </span>
            <p className="lab">In cart</p>
            <p className="val">{cartCount}</p>
            <p className="d mut">
              <MoneyText paise={cartTotal} /> — prices re-checked at checkout
            </p>
          </div>
          <div className="kpi">
            <span className="icchip"><ShoppingCart className="ic" /></span>
            <p className="lab">Orders placed</p>
            <p className="val">{ordersCount}</p>
            <p className="d mut">All time</p>
          </div>
          <div className="kpi">
            <span className="icchip">
              <Download className="ic" />
            </span>
            <p className="lab">CV downloads</p>
            <p className="val">{downloadsCount}</p>
            <p className="d mut">Every download logged w/ version</p>
          </div>
        </div>

        <div className="grid g32">
          <div className="stack">
            <div className="card">
              <div className="hd">
                <div>
                  <h3>Purchased profiles</h3>
                </div>
                <Link className="btn ghost sm" to="/employer/purchases">
                  View all
                </Link>
              </div>
              <div className="stack" style={{ gap: '10px' }}>
                {purchasesCount === 0 ? (
                  <div className="empty">
                    <span className="eic" aria-hidden="true">
                      ∅
                    </span>
                    <p>Nothing here yet — search for candidates to get started.</p>
                    <Link className="btn pri" to="/employer/search">
                      Search candidates
                    </Link>
                  </div>
                ) : (
                  <p className="small mut">
                    {purchasesCount} profile{purchasesCount !== 1 ? 's' : ''} unlocked — view in{' '}
                    <Link to="/employer/purchases">My purchases</Link>.
                  </p>
                )}
              </div>
            </div>
          </div>

          <div className="stack">
            <div className="card">
              <h3>Cart</h3>
              <p className="small mut" style={{ margin: '8px 0 14px' }}>
                {cartCount} item{cartCount !== 1 ? 's' : ''} in your cart
              </p>
              {cartCount > 0 ? (
                <Link className="btn pri w" to="/employer/cart">
                  Review cart
                </Link>
              ) : (
                <p className="small mut">Your cart is empty.</p>
              )}
            </div>
          </div>
        </div>

      </article>
    </div>
  )
}
