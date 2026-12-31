import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
  errorMessage,
  formatDateTime,
  LockedBlock,
  PageHead,
  priorityBadgeClass,
  statusBadgeClass,
  ticketsApi,
  TICKET_STATUSES,
} from './shared'
import Thread from '../tickets/Thread'

export default function Tickets() {
  const auth = useAuth()
  const params = useParams()
  const isSuper = auth.hasRole('superadmin')
  const canViewStaff = isSuper || auth.can('view_tickets') || auth.can('manage_tickets')

  const [statusFilter, setStatusFilter] = useState('')
  const [page, setPage] = useState(1)

  const listQ = useQuery({
    queryKey: ['tickets', 'admin-list', page],
    queryFn: () => ticketsApi.list(page),
    enabled: !params.id,
  })

  const allOnPage = listQ.data?.results ?? []
  const tickets = useMemo(
    () => (statusFilter ? allOnPage.filter((t) => t.status === statusFilter) : allOnPage),
    [allOnPage, statusFilter],
  )
  const totalPages = Math.max(1, Math.ceil((listQ.data?.count ?? 0) / 20))

  if (params.id) {
    return <Thread staff />
  }

  return (
    <div className="page">
      <PageHead
        title="Support tickets"
        sub="All support tickets visible to staff. The backend scopes this list: staff see every ticket, others only their own."
      />

      {!canViewStaff ? (
        <div style={{ marginBottom: 16 }}>
          <LockedBlock perm="view_tickets" />
          <p className="small mut" style={{ marginTop: 8 }}>
            The list below is still loaded; the backend will return only tickets you are allowed to see. A 403
            here means your account cannot view tickets.
          </p>
        </div>
      ) : null}

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="row" style={{ alignItems: 'end' }}>
          <div className="field" style={{ minWidth: 220, marginBottom: 0 }}>
            <Label htmlFor="admin-tickets-status">Status (this page)</Label>
            <select id="admin-tickets-status" className="inp" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All statuses</option>
              {TICKET_STATUSES.map((s) => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
            </select>
          </div>
          <p className="small mut">Status filtering applies to the current page only. Use pagination to browse older tickets.</p>
        </div>
      </div>

      {listQ.isLoading ? (
        <LoadingState />
      ) : listQ.isError ? (
        <ErrorState message={errorMessage(listQ.error)} />
      ) : tickets.length === 0 ? (
        <EmptyState />
      ) : (
        <>
          <div className="tblwrap">
            <table>
              <caption>Support tickets</caption>
              <thead>
                <tr>
                  <th>Subject</th>
                  <th>Requester</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Assignee</th>
                  <th>Updated</th>
                  <th aria-label="Open" />
                </tr>
              </thead>
              <tbody>
                {tickets.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <Link to={`/admin/tickets/${t.id}`}>{t.subject}</Link>
                    </td>
                    <td>{t.user_email}</td>
                    <td>{t.category || '—'}</td>
                    <td><span className={priorityBadgeClass(t.priority)}>{t.priority}</span></td>
                    <td><span className={statusBadgeClass(t.status)}>{t.status.replace('_', ' ')}</span></td>
                    <td>{t.assigned_to_email || 'Unassigned'}</td>
                    <td>{formatDateTime(t.updated_at)}</td>
                    <td>
                      <Link className="btn ghost sm" to={`/admin/tickets/${t.id}`}>Open</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="spread" style={{ marginTop: 12 }}>
            <p className="small mut">
              Page {page} of {totalPages} · {listQ.data?.count ?? 0} tickets
              {statusFilter ? ` · ${tickets.length} matching this status on this page` : ''}
            </p>
            <div className="row">
              <Button variant="secondary" disabled={page <= 1 || listQ.isFetching} onClick={() => setPage((p) => Math.max(1, p - 1))}>Previous</Button>
              <Button variant="secondary" disabled={page >= totalPages || listQ.isFetching} onClick={() => setPage((p) => p + 1)}>Next</Button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
