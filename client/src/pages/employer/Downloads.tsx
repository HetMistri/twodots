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
      <h1>Downloads</h1>

      {downloadsQ.isLoading ? (
        <div aria-busy="true"><LoadingState /></div>
      ) : downloadsQ.isError || !downloadsQ.data ? (
        <div>
          <ErrorState message="Your downloads could not be loaded." />
          <Button onClick={() => void downloadsQ.refetch()}>Retry</Button>
        </div>
      ) : downloadsQ.data.results.length === 0 ? (
        <div>
          <EmptyState />
          <p>No CV downloads yet. Open a purchased profile to download its CV.</p>
        </div>
      ) : (
        <>
          <ul>
            {downloadsQ.data.results.map((d) => (
              <li key={d.id} className="card">
                <Link to={`/employer/candidates/${d.employee_id}`}>View profile</Link>{' '}
                <span className="small mut">
                  CV version {d.cv_version} · Downloaded {formatDateTime(d.downloaded_at)}
                </span>
              </li>
            ))}
          </ul>
          <nav aria-label="Pagination" className="row">
            <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>
              Previous
            </Button>
            <span>
              Page {page} of {Math.max(1, Math.ceil(downloadsQ.data.count / PAGE_SIZE))} ({downloadsQ.data.count} total)
            </span>
            <Button
              variant="secondary"
              disabled={page >= Math.max(1, Math.ceil(downloadsQ.data.count / PAGE_SIZE))}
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
