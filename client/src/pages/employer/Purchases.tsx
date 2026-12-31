import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { EntitlementBadge } from '../../components/ui/EntitlementBadge'
import { EmptyState, ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  formatDateTime,
  normalizePage,
  type BackendDownload,
  type BackendOrderListItem,
  type BackendPurchase,
} from './shared'

type Tab = 'profiles' | 'orders' | 'downloads'
const PAGE_SIZE = 20

export default function Purchases() {
  const [tab, setTab] = useState<Tab>('profiles')
  const [page, setPage] = useState(1)

  const selectTab = (next: Tab) => {
    setTab(next)
    setPage(1)
  }

  const purchasesQ = useQuery({
    queryKey: ['payments', 'purchases', page],
    queryFn: async () =>
      normalizePage<BackendPurchase>(
        await apiClient.get<unknown>(`/v1/payments/purchases?page=${page}&page_size=${PAGE_SIZE}`),
      ),
    enabled: tab === 'profiles',
  })
  const ordersQ = useQuery({
    queryKey: ['payments', 'orders', page],
    queryFn: async () =>
      normalizePage<BackendOrderListItem>(
        await apiClient.get<unknown>(`/v1/payments/orders?page=${page}&page_size=${PAGE_SIZE}`),
      ),
    enabled: tab === 'orders',
  })
  const downloadsQ = useQuery({
    queryKey: ['payments', 'downloads', page],
    queryFn: async () =>
      normalizePage<BackendDownload>(
        await apiClient.get<unknown>(`/v1/payments/downloads?page=${page}&page_size=${PAGE_SIZE}`),
      ),
    enabled: tab === 'downloads',
  })

  const active = tab === 'profiles' ? purchasesQ : tab === 'orders' ? ordersQ : downloadsQ
  const activeCount = active.data?.count ?? 0
  const totalPages = Math.max(1, Math.ceil(activeCount / PAGE_SIZE))

  const tabs: { id: Tab; label: string }[] = [
    { id: 'profiles', label: 'Purchased profiles' },
    { id: 'orders', label: 'Orders & payments' },
    { id: 'downloads', label: 'Downloads' },
  ]

  return (
    <div className="page">
      <h1>Purchases</h1>

      <div role="tablist" aria-label="Purchases sections">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={tab === t.id ? 'btn pri' : 'btn sec'}
            onClick={() => selectTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {active.isLoading ? (
        <div aria-busy="true"><LoadingState /></div>
      ) : active.isError ? (
        <div>
          <ErrorState message="This list could not be loaded." />
          <Button onClick={() => void active.refetch()}>Retry</Button>
        </div>
      ) : tab === 'profiles' && (purchasesQ.data?.results.length ?? 0) === 0 ? (
        <div>
          <EmptyState />
          <p>No purchased profiles yet. <Link to="/employer/search">Search candidates</Link> to buy access.</p>
        </div>
      ) : tab === 'orders' && (ordersQ.data?.results.length ?? 0) === 0 ? (
        <div>
          <EmptyState />
          <p>No orders yet.</p>
        </div>
      ) : tab === 'downloads' && (downloadsQ.data?.results.length ?? 0) === 0 ? (
        <div>
          <EmptyState />
          <p>No CV downloads yet. Open a purchased profile to download its CV.</p>
        </div>
      ) : (
        <>
          {tab === 'profiles' && (
            <ul>
              {(purchasesQ.data?.results ?? []).map((p) => (
                <li key={p.id} className="card">
                  <strong>{p.employee_name}</strong>{' '}
                  <EntitlementBadge entitled={p.status === 'active'} />{' '}
                  <MoneyText paise={p.price_paise} />{' '}
                  <span className="small mut">{formatDateTime(p.created_at)}</span>{' '}
                  {p.order_id != null && <Link to={`/employer/orders/${p.order_id}`}>Order #{p.order_id}</Link>}{' '}
                  <Link to={`/employer/candidates/${p.employee_id}`}>View profile</Link>
                </li>
              ))}
            </ul>
          )}

          {tab === 'orders' && (
            <ul>
              {(ordersQ.data?.results ?? []).map((o) => (
                <li key={o.id} className="card">
                  <Link to={`/employer/orders/${o.id}`}>Order #{o.id}</Link> — {o.status} —{' '}
                  <MoneyText paise={o.total_paise} /> {o.currency} —{' '}
                  <span className="small mut">{formatDateTime(o.created_at)}</span>
                </li>
              ))}
            </ul>
          )}

          {tab === 'downloads' && (
            <ul>
              {(downloadsQ.data?.results ?? []).map((d) => (
                <li key={d.id} className="card">
                  <Link to={`/employer/candidates/${d.employee_id}`}>View profile</Link>{' '}
                  <span className="small mut">
                    CV version {d.cv_version} · Downloaded {formatDateTime(d.downloaded_at)}
                  </span>
                </li>
              ))}
            </ul>
          )}

          <nav aria-label="Pagination" className="row">
            <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
              Previous
            </Button>
            <span>Page {page} of {totalPages} ({activeCount} total)</span>
            <Button
              variant="secondary"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </nav>
        </>
      )}
    </div>
  )
}
