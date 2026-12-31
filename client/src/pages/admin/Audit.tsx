import { useState } from 'react'
import type { FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import { adminApi, errorMessage, formatDateTime, LockedBlock, PageHead } from './shared'

const PAGE_SIZE = 20

export default function Audit() {
  const auth = useAuth()
  const canView = auth.can('view_audit_logs')
  const [actionInput, setActionInput] = useState('')
  const [action, setAction] = useState('')
  const [page, setPage] = useState(1)

  const q = useQuery({
    queryKey: ['admin', 'audit-logs', action, page],
    queryFn: () => adminApi.auditLogs({ action: action || undefined, page, page_size: PAGE_SIZE }),
    enabled: canView,
  })

  const onApply = (e: FormEvent) => {
    e.preventDefault()
    setAction(actionInput.trim())
    setPage(1)
  }

  const count = q.data?.count ?? 0
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE))

  return (
    <div className="page">
      <PageHead
        title="Audit log"
        sub="Append-only record of administrative actions. Filter by action code, for example user.banned."
      >
        <Button variant="secondary" disabled title="Audit export endpoint not available yet">
          Export CSV (unavailable)
        </Button>
      </PageHead>

      {!canView ? (
        <LockedBlock perm="view_audit_logs" />
      ) : (
        <>
          <form onSubmit={onApply} className="card" style={{ marginBottom: 16 }}>
            <div className="row" style={{ alignItems: 'end' }}>
              <div className="field" style={{ flex: 1, minWidth: 220, marginBottom: 0 }}>
                <Label htmlFor="audit-action">Action code</Label>
                <Input
                  id="audit-action"
                  value={actionInput}
                  onChange={(e) => setActionInput(e.target.value)}
                  placeholder="Exact action code, e.g. user.banned"
                />
              </div>
              <Button type="submit">Apply filter</Button>
              {(action || actionInput) && (
                <Button
                  variant="ghost"
                  type="button"
                  onClick={() => {
                    setActionInput('')
                    setAction('')
                    setPage(1)
                  }}
                >
                  Clear
                </Button>
              )}
            </div>
            {action ? <p className="small mut" style={{ marginTop: 10 }}>Filtering by <span className="pcode">{action}</span></p> : null}
          </form>

          {q.isLoading ? (
            <LoadingState />
          ) : q.isError ? (
            <ErrorState message={errorMessage(q.error)} />
          ) : !q.data || q.data.results.length === 0 ? (
            <EmptyState />
          ) : (
            <>
              <div className="tblwrap">
                <table>
                  <caption>Audit log entries</caption>
                  <thead>
                    <tr>
                      <th>When</th>
                      <th>Action</th>
                      <th>Actor</th>
                      <th>Target</th>
                      <th>Metadata</th>
                    </tr>
                  </thead>
                  <tbody>
                    {q.data.results.map((row) => (
                      <tr key={row.id}>
                        <td>{formatDateTime(row.created_at)}</td>
                        <td>
                          <span className="pcode">{row.action_code}</span>
                        </td>
                        <td className="num">{row.actor_id ?? '—'}</td>
                        <td>
                          {row.target_type}
                          {row.target_id !== null && row.target_id !== '' ? `#${row.target_id}` : ''}
                        </td>
                        <td>
                          <details>
                            <summary className="small">View JSON</summary>
                            <pre style={{ marginTop: 8, fontSize: 12, overflowX: 'auto' }}>
                              {JSON.stringify(row.metadata ?? {}, null, 2)}
                            </pre>
                          </details>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="spread" style={{ marginTop: 14 }}>
                <p className="small mut">
                  Page {page} · {count} {count === 1 ? 'entry' : 'entries'}
                </p>
                <div className="row">
                  <Button variant="secondary" disabled={page <= 1 || q.isFetching} onClick={() => setPage((p) => Math.max(1, p - 1))}>
                    Previous
                  </Button>
                  <Button
                    variant="secondary"
                    disabled={page >= totalPages || q.isFetching}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next
                  </Button>
                </div>
              </div>
            </>
          )}
        </>
      )}
    </div>
  )
}
