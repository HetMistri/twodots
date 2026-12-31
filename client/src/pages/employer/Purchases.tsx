import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Download } from 'lucide-react'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { EmptyState, ErrorState, LoadingState } from '../../components/ui/StateViews'
import { useToast } from '../../components/ui/Toast'
import { formatDateTime, normalizePage, type BackendPurchase } from './shared'

const PAGE_SIZE = 20

export default function Purchases() {
  const [page, setPage] = useState(1)
  const toast = useToast()
  const qc = useQueryClient()
  const downloadMut = useMutation({
    mutationFn: (employeeId: number) => apiClient.post<{ download_url?: string }>(`/v1/discovery/candidates/${employeeId}/cv/download`, {}),
    onSuccess: (result) => {
      if (result.download_url) {
        window.open(result.download_url, '_blank', 'noopener,noreferrer')
        toast('CV download recorded')
        void qc.invalidateQueries({ queryKey: ['payments', 'downloads'] })
      } else toast('CV is not available for download')
    },
    onError: () => toast('CV download is unavailable right now'),
  })
  const purchasesQ = useQuery({
    queryKey: ['payments', 'purchases', page],
    queryFn: async () =>
      normalizePage<BackendPurchase>(
        await apiClient.get<unknown>(`/v1/payments/purchases?page=${page}&page_size=${PAGE_SIZE}`),
      ),
  })

  if (purchasesQ.isLoading) {
    return <div className="page" aria-busy="true"><div className="pagehead"><div><h1>Purchased profiles</h1></div></div><LoadingState label="Loading purchased profiles…" /></div>
  }
  if (purchasesQ.isError || !purchasesQ.data) {
    return (
      <div className="page">
        <div className="pagehead"><div><h1>Purchased profiles</h1></div></div>
        <ErrorState message="Your purchased profiles could not be loaded." />
        <Button onClick={() => void purchasesQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const purchases = purchasesQ.data.results
  const totalPages = Math.max(1, Math.ceil(purchasesQ.data.count / PAGE_SIZE))

  return (
    <div className="page">
      <div className="pagehead">
        <div><h1>Purchased profiles</h1></div>
        <div className="acts"><Link className="btn pri" to="/employer/search">Find more candidates</Link></div>
      </div>

      {purchases.length === 0 ? (
        <div className="empty">
          <EmptyState title="No purchased profiles yet" message="Profiles you buy appear here with lifetime access." />
          <Link className="btn pri" to="/employer/search">Find candidates</Link>
        </div>
      ) : (
        <>
          <div className="tblwrap" tabIndex={0} aria-label="Purchased profiles">
            <table>
              <thead>
                <tr><th>Candidate</th><th>Category</th><th>Purchased</th><th>Order</th><th>Access</th><th className="r">Actions</th></tr>
              </thead>
              <tbody>
                {purchases.map((purchase) => (
                  <tr key={purchase.id}>
                    <td><b style={{ color: 'var(--ink-900)' }}>{purchase.employee_name || `Candidate #${purchase.employee_id}`}</b></td>
                    <td><span className="mut">—</span></td>
                    <td>{formatDateTime(purchase.created_at)}</td>
                    <td className="num">{purchase.order_id == null ? '—' : `#${purchase.order_id}`}</td>
                    <td><span className={`badge ${purchase.status === 'active' ? 'b-ok' : 'b-neu'}`}>{purchase.status === 'active' ? 'Purchased · lifetime access' : purchase.status}</span></td>
                    <td className="r nowrap"><Link className="btn sec sm" to={`/employer/candidates/${purchase.employee_id}`}>View</Link> <Button variant="primary" size="sm" onClick={() => downloadMut.mutate(purchase.employee_id)} disabled={downloadMut.isPending}><Download className="ic sm" />CV</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="tbl-cap">
              <span>Lifetime access — no expiry and no repurchase needed for profiles you already own. Category is not included in this response.</span>
              <span>{purchasesQ.data.count} profiles total</span>
            </div>
          </div>
          <nav aria-label="Pagination" className="row">
            <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</Button>
            <span>Page {page} of {totalPages} ({purchasesQ.data.count} total)</span>
            <Button variant="secondary" disabled={page >= totalPages} onClick={() => setPage((value) => value + 1)}>Next</Button>
          </nav>
        </>
      )}
    </div>
  )
}
