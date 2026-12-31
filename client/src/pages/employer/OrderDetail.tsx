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
      <div className="pagehead"><div><h1>Order #{order.id}</h1><p className="small mut">Receipt and payment status</p></div><div className="acts"><Link className="btn sec" to="/employer/orders">← Back to orders</Link></div></div>

      <section className="card" aria-labelledby="order-payment-title">
        <div className="hd"><h2 id="order-payment-title">Order &amp; payment</h2><span className={`badge ${['paid', 'success', 'completed'].includes(order.status.toLowerCase()) ? 'b-ok' : order.status.toLowerCase() === 'pending' ? 'b-warn' : 'b-neu'}`} role="status">{order.status}</span></div>
        <dl className="kv" style={{ marginTop: 12 }}><dt>Total</dt><dd className="num"><MoneyText paise={order.total_paise} /> {order.currency || 'INR'}</dd><dt>Placed</dt><dd>{formatDateTime(order.created_at)}</dd>
          {order.updated_at && order.updated_at !== order.created_at && <><dt>Last updated</dt><dd>{formatDateTime(order.updated_at)}</dd></>}
          {order.razorpay_order_id && <><dt>Razorpay order</dt><dd><code>{order.razorpay_order_id}</code></dd></>}
          {order.razorpay_payment_id && <><dt>Razorpay payment</dt><dd><code>{order.razorpay_payment_id}</code></dd></>}
        </dl>
        {!['paid', 'success', 'completed'].includes(order.status.toLowerCase()) && <p className="small mut" style={{ marginTop: 12 }}>Access is not granted until payment is verified by the server.</p>}
      </section>

      <section className="card" aria-labelledby="order-items-title" style={{ marginTop: 16 }}>
        <div className="hd"><h2 id="order-items-title">Items purchased</h2><span className="badge b-neu">{order.items?.length ?? 0} profiles</span></div>
        {(order.items?.length ?? 0) === 0 ? (
          <p className="mut">No items on this order.</p>
        ) : (
          <div className="tblwrap"><table><thead><tr><th>Candidate</th><th>Category</th><th className="r">Price</th><th className="r">Profile</th></tr></thead><tbody>
            {(order.items ?? []).map((item) => (
              <tr key={item.id}><td><b>{item.employee_name}</b></td><td>{[item.category_label, item.subcategory_label].filter(Boolean).join(' · ') || '—'}</td><td className="r num"><MoneyText paise={item.unit_price_paise} /></td><td className="r"><Link className="btn sec sm" to={`/employer/candidates/${item.employee_id}`}>View profile</Link></td></tr>
            ))}
          </tbody></table></div>
        )}
        <p className="small mut" style={{ marginTop: 12 }}>Prices on this receipt are the order snapshots and do not change.</p>
      </section>
      {['paid', 'success', 'completed'].includes(order.status.toLowerCase()) && <div className="entitlement" style={{ marginTop: 16 }}><span className="badge b-ok">Entitlement granted</span><p className="small mut">Access was granted after Razorpay payment verification on the server.</p></div>}
    </div>
  )
}
