import { useSearchParams } from 'react-router-dom'
import { adminApi, formatDateTime } from './shared'
import type { AdminDownload } from './shared'
import { CommerceTable } from './CommerceTable'

export default function Downloads() {
  const [searchParams] = useSearchParams()
  return (
    <CommerceTable<AdminDownload>
      title="CV download history"
      description="Audit view of successful employer downloads. Each row records the exact generated-CV version served."
      permission="view_downloads"
      queryKey="downloads"
      searchLabel="Search downloads"
      searchPlaceholder="Candidate ID, entitlement ID, order ID, or employer…"
      initialSearch={searchParams.get('search') ?? ''}
      fetchPage={(params) => adminApi.downloads(params)}
      columns={[
        { label: 'Candidate', render: (download) => `Candidate #${download.employee_id}` },
        { label: 'Downloaded by', render: (download) => download.employer_company || download.employer_name },
        { label: 'Order', render: (download) => `#${download.order_id}` },
        { label: 'CV version', render: (download) => `v${download.cv_version}` },
        { label: 'Downloaded', align: 'right', render: (download) => formatDateTime(download.created_at) },
      ]}
    />
  )
}
