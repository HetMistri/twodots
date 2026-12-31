import { useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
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
  const [view, setView] = useState<'board' | 'table'>(isSuper ? 'board' : 'table')

  const listQ = useQuery({
    queryKey: ['tickets', 'admin-list', page],
    queryFn: () => ticketsApi.list(page),
    enabled: !params.id && canViewStaff,
  })

  const allOnPage = useMemo(() => listQ.data?.results ?? [], [listQ.data?.results])
  const tickets = useMemo(
    () => (statusFilter ? allOnPage.filter((t) => t.status === statusFilter) : allOnPage),
    [allOnPage, statusFilter],
  )
  const totalPages = Math.max(1, Math.ceil((listQ.data?.count ?? 0) / 20))

  if (params.id) {
    return canViewStaff ? <Thread staff /> : (
      <div className="page">
        <PageHead title="Support tickets" />
        <LockedBlock perm="view_tickets" />
      </div>
    )
  }

  return (
    <div className="page">
      <PageHead
        title="Support tickets"
        sub="Refund, cancellation, payment and general support tickets. Tickets never auto-move money or access."
      />

      {!canViewStaff ? <LockedBlock perm="view_tickets" /> : null}

      {canViewStaff ? <div className="row" style={{ justifyContent: 'space-between', marginBottom: 16 }}>
        {isSuper ? <div className="row" role="group" aria-label="Ticket view">
          <Button variant={view === 'board' ? 'primary' : 'secondary'} aria-pressed={view === 'board'} onClick={() => setView('board')}>Board</Button>
          <Button variant={view === 'table' ? 'primary' : 'secondary'} aria-pressed={view === 'table'} onClick={() => setView('table')}>Table</Button>
        </div> : <span />}
        <div className="card" style={{ margin: 0, padding: 12 }}>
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
      </div> : null}

      {!canViewStaff ? null : listQ.isLoading ? (
        <LoadingState />
      ) : listQ.isError ? (
        <ErrorState message="We couldn’t load support tickets. Please try again." onRetry={() => void listQ.refetch()} />
      ) : tickets.length === 0 ? (
        <EmptyState
          title={statusFilter ? 'No tickets match this filter' : 'No support tickets yet'}
          message={statusFilter ? 'Clear the status filter to see all tickets.' : 'New tickets will appear here.'}
          actionLabel={statusFilter ? 'Clear filters' : undefined}
          onAction={statusFilter ? () => setStatusFilter('') : undefined}
        />
      ) : (
        <>
          {view === 'board' && isSuper ? (
            <div className="board">
              {([
                { key: 'open', label: 'Open', statuses: ['open'] },
                { key: 'progress', label: 'In progress', statuses: ['in_progress'] },
                { key: 'resolved', label: 'Resolved', statuses: ['resolved', 'closed', 'rejected'] },
              ] as const).map((column) => {
                const columnTickets = tickets.filter((ticket) => (column.statuses as readonly string[]).includes(ticket.status))
                return (
                  <section className="boardcol" key={column.key} aria-label={`${column.label}: ${columnTickets.length} tickets`}>
                    <h4>{column.label}<span className="cnt">{columnTickets.length}</span></h4>
                    {columnTickets.map((ticket) => (
                      <Link className="bcard" key={ticket.id} to={`/admin/tickets/${ticket.id}`}>
                        <div className="spread"><span className="small mut">#{ticket.id}</span><span className={statusBadgeClass(ticket.status)}>{ticket.status.replace('_', ' ')}</span></div>
                        <p style={{ marginTop: 8, color: 'var(--ink-900)', fontWeight: 650 }}>{ticket.subject}</p>
                        <p className="small mut" style={{ marginTop: 5 }}>{ticket.user_email} · {ticket.category || 'General'}</p>
                      </Link>
                    ))}
                    {columnTickets.length === 0 ? <p className="small mut" style={{ marginTop: 12 }}>No tickets in this lane.</p> : null}
                  </section>
                )
              })}
            </div>
          ) : <div className="tblwrap">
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
          </div>}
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
