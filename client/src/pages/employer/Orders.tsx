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
    return <div className="page" aria-busy="true"><div className="pagehead"><div><h1>Orders &amp; payments</h1></div></div><LoadingState /></div>
  }
  if (ordersQ.isError || !ordersQ.data) {
    return (
      <div className="page">
        <div className="pagehead"><div><h1>Orders &amp; payments</h1></div></div>
        <ErrorState message="Your orders could not be loaded." />
        <Button onClick={() => void ordersQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const orders = ordersQ.data.results
  const totalPages = Math.max(1, Math.ceil(ordersQ.data.count / PAGE_SIZE))

  return (
    <div className="page">
      <div className="pagehead"><div><h1>Orders &amp; payments</h1></div></div>

      {orders.length === 0 ? (
        <div>
          <EmptyState />
          <p>No orders yet. <Link to="/employer/search">Search candidates</Link> to make your first purchase.</p>
        </div>
      ) : (
        <>
          <div className="tblwrap">
            <table>
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Total</th>
                  <th>Payment</th>
                  <th>Placed</th>
                  <th className="r">Receipt</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((o) => (
                  <tr key={o.id}>
                    <td><b>Order #{o.id}</b></td>
                    <td className="num"><MoneyText paise={o.total_paise} /> {o.currency}</td>
                    <td><span className={`badge ${['paid', 'success', 'completed'].includes(o.status.toLowerCase()) ? 'b-ok' : o.status.toLowerCase() === 'pending' ? 'b-warn' : 'b-neu'}`}>{o.status}</span></td>
                    <td className="small mut">{formatDateTime(o.created_at)}</td>
                    <td className="r"><Link className="btn sec sm" to={`/employer/orders/${o.id}`}>View receipt</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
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
