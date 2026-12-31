import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { EmptyState, ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  formatDateTime,
  normalizePage,
  type BackendOrderListItem,
} from './shared'

const PAGE_SIZE = 20

export default function Orders() {
  const [page, setPage] = useState(1)
  const ordersQ = useQuery({
    queryKey: ['payments', 'orders', page],
    queryFn: async () =>
      normalizePage<BackendOrderListItem>(
        await apiClient.get<unknown>(`/v1/payments/orders?page=${page}&page_size=${PAGE_SIZE}`),
      ),
  })

  if (ordersQ.isLoading) {
    return <div className="page" aria-busy="true"><h1>Orders</h1><LoadingState /></div>
  }
  if (ordersQ.isError || !ordersQ.data) {
    return (
      <div className="page">
        <h1>Orders</h1>
        <ErrorState message="Your orders could not be loaded." />
        <Button onClick={() => void ordersQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const orders = ordersQ.data.results
  const totalPages = Math.max(1, Math.ceil(ordersQ.data.count / PAGE_SIZE))

  return (
    <div className="page">
      <h1>Orders</h1>

      {orders.length === 0 ? (
        <div>
          <EmptyState />
          <p>No orders yet. <Link to="/employer/search">Search candidates</Link> to make your first purchase.</p>
        </div>
      ) : (
        <>
          <ul>
            {orders.map((o) => (
              <li key={o.id} className="card">
                <Link to={`/employer/orders/${o.id}`}>Order #{o.id}</Link> — {o.status} —{' '}
                <MoneyText paise={o.total_paise} /> {o.currency} —{' '}
                <span className="small mut">{formatDateTime(o.created_at)}</span>
              </li>
            ))}
          </ul>
          <nav aria-label="Pagination" className="row">
            <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
              Previous
            </Button>
            <span>Page {page} of {totalPages} ({ordersQ.data.count} total)</span>
            <Button variant="secondary" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
              Next
            </Button>
          </nav>
        </>
      )}
    </div>
  )
}
