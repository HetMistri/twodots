import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { paymentsApi } from '../../features/payments/api'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  errorInfo,
  formatDateTime,
} from './shared'

export default function OrderDetail() {
  const { id } = useParams()
  const numId = Number(id)
  const orderQ = useQuery({
    queryKey: ['payments', 'order', numId],
    queryFn: () => paymentsApi.orderDetail(numId),
    enabled: !!numId,
    retry: false,
  })

  if (orderQ.isLoading) {
    return <div className="page" aria-busy="true"><LoadingState /></div>
  }

  if (orderQ.isError) {
    const info = errorInfo(orderQ.error)
    if (info.status === 404) {
      return (
        <div className="page">
          <div className="empty">
            <span className="eic" aria-hidden="true">∅</span>
            <h1>Order not found</h1>
            <p>This order could not be found.</p>
            <Link className="btn pri" to="/employer/orders">View orders</Link>
          </div>
        </div>
      )
    }
    return (
      <div className="page">
        <ErrorState message="This order could not be loaded." />
        <Button onClick={() => void orderQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const order = orderQ.data
  if (!order) return <div className="page"><ErrorState message="Order not found." /></div>

  return (
    <div className="page">
      <Link to="/employer/orders">← Back to orders</Link>
      <h1>Order #{order.id}</h1>

      <div className="card">
        <div className="row">
          <span className="badge b-neu" role="status">Status: {order.status}</span>
          <span className="price">Total: <MoneyText paise={order.total_paise} /> {order.currency || 'INR'}</span>
        </div>
        <p className="small mut">
          Created {formatDateTime(order.created_at)}
          {order.updated_at && order.updated_at !== order.created_at
            ? ` · Updated ${formatDateTime(order.updated_at)}`
            : ''}
        </p>
        {(order.razorpay_order_id || order.razorpay_payment_id) && (
          <dl className="small">
            {order.razorpay_order_id && (
              <>
                <dt>Razorpay order</dt>
                <dd><code>{order.razorpay_order_id}</code></dd>
              </>
            )}
            {order.razorpay_payment_id && (
              <>
                <dt>Razorpay payment</dt>
                <dd><code>{order.razorpay_payment_id}</code></dd>
              </>
            )}
          </dl>
        )}
      </div>

      <div className="card">
        <h2>Items</h2>
        {(order.items?.length ?? 0) === 0 ? (
          <p className="mut">No items on this order.</p>
        ) : (
          <ul>
            {(order.items ?? []).map((item) => (
              <li key={item.id} className="row">
                <span>
                  <Link to={`/employer/candidates/${item.employee_id}`}>{item.employee_name}</Link>
                  <span className="small mut">
                    {[item.category_label, item.subcategory_label].filter(Boolean).join(' · ')}
                  </span>
                </span>
                <MoneyText paise={item.unit_price_paise} />
              </li>
            ))}
          </ul>
        )}
        <p className="small mut">Prices on this receipt never change.</p>
      </div>
    </div>
  )
}
