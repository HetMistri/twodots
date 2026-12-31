import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { EmptyState, ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  formatDateTime,
  normalizePage,
  type BackendDownload,
} from './shared'

const PAGE_SIZE = 20

export default function Downloads() {
  const [page, setPage] = useState(1)
  const downloadsQ = useQuery({
    queryKey: ['payments', 'downloads', page],
    queryFn: async () =>
      normalizePage<BackendDownload>(
        await apiClient.get<unknown>(`/v1/payments/downloads?page=${page}&page_size=${PAGE_SIZE}`),
      ),
  })

  return (
    <div className="page">
      <div className="pagehead"><div><h1>CV download history</h1></div></div>

      {downloadsQ.isLoading ? (
        <div aria-busy="true"><LoadingState /></div>
      ) : downloadsQ.isError || !downloadsQ.data ? (
        <div>
          <ErrorState message="Your downloads could not be loaded." />
          <Button onClick={() => void downloadsQ.refetch()}>Retry</Button>
        </div>
      ) : downloadsQ.data.results.length === 0 ? (
        <div className="empty">
          <EmptyState />
          <p className="mut">No CV downloads yet. Open a purchased profile to download its CV.</p>
        </div>
      ) : (
        <>
          <div className="tblwrap">
            <table>
              <thead><tr><th>Candidate</th><th>CV version</th><th>Downloaded</th><th>Access</th><th className="r">Re-download</th></tr></thead>
              <tbody>
                {downloadsQ.data.results.map((d) => (
                  <tr key={d.id}>
                    <td><b>Candidate #{d.employee_id}</b></td>
                    <td>{d.cv_version}</td>
                    <td>{formatDateTime(d.downloaded_at)}</td>
                    <td><span className="badge b-ok">Purchased</span></td>
                    <td className="r"><Link to={`/employer/candidates/${d.employee_id}`} className="btn sec sm">Open purchased profile</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="small mut" style={{ marginTop: 10 }}>Each row records the exact CV version downloaded. Open the purchased profile to request another logged download.</p>
          <nav aria-label="Pagination" className="row">
            {Array.from({ length: Math.max(1, Math.ceil(downloadsQ.data.count / PAGE_SIZE)) }, (_, i) => i + 1).map((n) => (
              <Button key={n} variant={n === page ? 'primary' : 'secondary'} size="sm" disabled={n === page} onClick={() => setPage(n)}>
                {n}
              </Button>
            ))}
            <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
              Previous
            </Button>
            <Button variant="secondary" size="sm" disabled={page >= Math.max(1, Math.ceil(downloadsQ.data.count / PAGE_SIZE))} onClick={() => setPage((p) => p + 1)}>
              Next
            </Button>
          </nav>
        </>
      )}
    </div>
  )
}
