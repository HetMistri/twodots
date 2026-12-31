import { MoneyText } from '../../components/ui/MoneyText'
import { formatDateTime, adminApi } from './shared'
import type { AdminPayment } from './shared'
import { CommerceTable, StatusBadge } from './CommerceTable'

export default function Payments() {
  return (
    <CommerceTable<AdminPayment>
      title="Payments"
      description="Read-only Razorpay payment records across the platform. Provider signatures and webhook payloads are not exposed."
      permission="view_payments"
      queryKey="payments"
      searchLabel="Search payments"
      searchPlaceholder="Payment ID, order ID, or employer…"
      fetchPage={(params) => adminApi.payments(params)}
      columns={[
        { label: 'Payment', render: (payment) => <><b>#{payment.id}</b><span className="small mut" style={{ display: 'block' }}>{payment.razorpay_payment_id || 'No provider ID'}</span></> },
        { label: 'Order', render: (payment) => `#${payment.order_id}` },
        { label: 'Employer', render: (payment) => payment.employer_company || payment.employer_name },
        { label: 'Amount', align: 'right', render: (payment) => <span className="num"><MoneyText paise={payment.amount_paise} /> {payment.currency}</span> },
        { label: 'Status', render: (payment) => <StatusBadge value={payment.status} /> },
        { label: 'Verified', align: 'right', render: (payment) => payment.verified_at ? formatDateTime(payment.verified_at) : '—' },
      ]}
    />
  )
}
