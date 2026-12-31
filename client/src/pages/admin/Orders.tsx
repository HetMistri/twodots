import { useState } from 'react'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { formatDateTime, adminApi, Modal } from './shared'
import type { AdminOrder } from './shared'
import { CommerceTable, StatusBadge } from './CommerceTable'

export default function Orders() {
  const [selected, setSelected] = useState<AdminOrder | null>(null)
  return (
    <>
      <CommerceTable<AdminOrder>
        title="Orders & payments"
        description="Platform order history. Payment verification and entitlement fulfillment remain backend-controlled."
        permission="view_orders"
        queryKey="orders"
        searchLabel="Search orders"
        searchPlaceholder="Order ID, Razorpay ID, or employer…"
        fetchPage={(params) => adminApi.orders(params)}
        columns={[
          { label: 'Order', render: (order) => <><b>#{order.id}</b><span className="small mut" style={{ display: 'block' }}>{order.razorpay_order_id || 'No Razorpay order ID'}</span></> },
          { label: 'Employer', render: (order) => <>{order.employer_company || order.employer_name}<span className="small mut" style={{ display: 'block' }}>{order.employer_name}</span></> },
          { label: 'Items', render: (order) => <>{order.item_count}<span className="small mut" style={{ display: 'block' }}>{order.items.slice(0, 2).map((item) => `Candidate #${item.employee_id}`).join(', ')}{order.item_count > 2 ? '…' : ''}</span></> },
          { label: 'Total', align: 'right', render: (order) => <span className="num"><MoneyText paise={order.total_paise} /> {order.currency}</span> },
          { label: 'Payment', render: (order) => <StatusBadge value={order.payment_status ?? order.status} /> },
          { label: 'Date', align: 'right', render: (order) => formatDateTime(order.created_at) },
          { label: 'Actions', render: (order) => <Button size="sm" variant="ghost" onClick={() => setSelected(order)}>View</Button> },
        ]}
      />
      <Modal title={`Order #${selected?.id ?? ''}`} open={selected !== null} onClose={() => setSelected(null)} wide>
        {selected ? (
          <>
            <dl className="kv">
              <dt>Employer</dt><dd>{selected.employer_company || selected.employer_name}</dd>
              <dt>Total</dt><dd><MoneyText paise={selected.total_paise} /> {selected.currency}</dd>
              <dt>Order status</dt><dd><StatusBadge value={selected.status} /></dd>
              <dt>Payment</dt><dd><StatusBadge value={selected.payment_status ?? 'Not recorded'} /></dd>
              <dt>Razorpay order</dt><dd className="num">{selected.razorpay_order_id || '—'}</dd>
              <dt>Razorpay payment</dt><dd className="num">{selected.razorpay_payment_id || '—'}</dd>
              <dt>Created</dt><dd>{formatDateTime(selected.created_at)}</dd>
            </dl>
            <div className="div" />
            <div className="tblwrap">
              <table>
                <caption>Order items</caption>
                <thead><tr><th>Candidate</th><th>Category snapshot</th><th>Price version</th><th className="r">Amount</th></tr></thead>
                <tbody>{selected.items.map((item) => (
                  <tr key={item.employee_id}>
                    <td>Candidate #{item.employee_id}</td>
                    <td>{[item.category_label, item.subcategory_label].filter(Boolean).join(' · ')}</td>
                    <td>v{item.price_version}</td>
                    <td className="r"><MoneyText paise={item.unit_price_paise} /> {item.currency}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
            <p className="small mut" style={{ marginTop: 12 }}>Order snapshots are immutable. This view cannot change payment state or entitlements.</p>
          </>
        ) : null}
      </Modal>
    </>
  )
}
