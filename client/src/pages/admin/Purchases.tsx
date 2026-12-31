import { Link } from 'react-router-dom'
import { MoneyText } from '../../components/ui/MoneyText'
import { adminApi, formatDateTime } from './shared'
import type { AdminPurchase } from './shared'
import { CommerceTable, StatusBadge } from './CommerceTable'

export default function Purchases() {
  return (
    <CommerceTable<AdminPurchase>
      title="Purchased profiles & CV downloads"
      description="One-time purchase records and logged generated-CV versions. Staff access shows purchase metadata and download history, never CV files."
      permission="view_purchases"
      queryKey="purchases"
      searchLabel="Search purchases"
      searchPlaceholder="Candidate ID, order ID, category, or employer…"
      fetchPage={(params) => adminApi.purchases(params)}
      columns={[
        { label: 'Candidate', render: (purchase) => <><b>Candidate #{purchase.employee_id}</b><span className="small mut" style={{ display: 'block' }}>{[purchase.category_label, purchase.subcategory_label].filter(Boolean).join(' · ')}</span></> },
        { label: 'Purchased by', render: (purchase) => purchase.employer_company || purchase.employer_name },
        { label: 'Price paid', align: 'right', render: (purchase) => <span className="num"><MoneyText paise={purchase.price_paise} /></span> },
        { label: 'CV version', render: (purchase) => purchase.latest_downloaded_cv_version ? `v${purchase.latest_downloaded_cv_version}` : 'Not downloaded' },
        { label: 'Downloaded', align: 'right', render: (purchase) => purchase.download_count },
        { label: 'Purchased', render: (purchase) => formatDateTime(purchase.created_at) },
        { label: 'Access', render: (purchase) => <StatusBadge value={purchase.status} /> },
        { label: 'Actions', render: (purchase) => <Link className="btn ghost sm" to={`/admin/downloads?search=${purchase.employee_id}`}>View downloads</Link> },
      ]}
    />
  )
}
