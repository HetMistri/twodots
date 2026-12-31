import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import {
  adminApi,
  errorMessage,
  formatBytes,
  formatDateTime,
  pageResults,
  priorityBadgeClass,
  statusBadgeClass,
  ticketsApi,
  TICKET_PRIORITIES,
  TICKET_STATUSES,
  ToastView,
  useToast,
} from '../admin/shared'
import type { Subadmin, TicketEvent as TicketEventRow, TicketMessage, TicketAttachment } from '../admin/shared'

export default function Thread({ staff: staffProp }: { staff?: boolean } = {}) {
  const auth = useAuth()
  const qc = useQueryClient()
  const params = useParams()
  const { toast, show, showError } = useToast()

  const roleStaff = auth.hasRole('subadmin') || auth.hasRole('superadmin')
  const staff = staffProp ?? roleStaff
  const canInternal = staff && (auth.hasRole('superadmin') || auth.can('view_ticket_internal_notes'))
  const canManageTickets = auth.can('manage_tickets')
  const hasStaffDirectory = auth.hasRole('superadmin')
  const hasAssignPermission = auth.can('assign_tickets')
  const canAssign = hasAssignPermission && hasStaffDirectory

  const ticketId = params.id ? Number.parseInt(params.id, 10) : null

  const [body, setBody] = useState('')
  const [isInternal, setIsInternal] = useState(false)
  const [statusSel, setStatusSel] = useState('')
  const [prioritySel, setPrioritySel] = useState('')
  const [assigneeId, setAssigneeId] = useState('')
  const [localError, setLocalError] = useState<string | null>(null)

  const detailQ = useQuery({
    queryKey: ['tickets', 'detail', ticketId],
    queryFn: () => ticketsApi.detail(ticketId as number),
    enabled: ticketId !== null && !Number.isNaN(ticketId),
  })
  const messagesQ = useQuery({
    queryKey: ['tickets', 'messages', ticketId],
    queryFn: () => ticketsApi.messages(ticketId as number),
    enabled: ticketId !== null && !Number.isNaN(ticketId),
  })
  const attachmentsQ = useQuery({
    queryKey: ['tickets', 'attachments', ticketId],
    queryFn: () => ticketsApi.attachments(ticketId as number),
    enabled: ticketId !== null && !Number.isNaN(ticketId),
  })
  const eventsQ = useQuery({
    queryKey: ['tickets', 'events', ticketId],
    queryFn: () => ticketsApi.events(ticketId as number),
    enabled: ticketId !== null && !Number.isNaN(ticketId),
  })
  const staffQ = useQuery({
    queryKey: ['admin', 'subadmins'],
    queryFn: () => adminApi.subadmins(),
    enabled: staff && canAssign,
  })

  const ticket = detailQ.data
  useEffect(() => {
    if (ticket) {
      setStatusSel(ticket.status)
      setPrioritySel(ticket.priority)
      setAssigneeId(ticket.assigned_to ? String(ticket.assigned_to) : '')
    }
  }, [ticket])

  const messages = useMemo(() => pageResults<TicketMessage>(messagesQ.data), [messagesQ.data])
  const attachments = useMemo(() => pageResults<TicketAttachment>(attachmentsQ.data), [attachmentsQ.data])
  const events = useMemo(() => pageResults<TicketEventRow>(eventsQ.data), [eventsQ.data])
  const staffList: Subadmin[] = staffQ.data ?? []

  const invalidateThread = () => {
    void qc.invalidateQueries({ queryKey: ['tickets', 'detail', ticketId] })
    void qc.invalidateQueries({ queryKey: ['tickets', 'messages', ticketId] })
    void qc.invalidateQueries({ queryKey: ['tickets', 'attachments', ticketId] })
    void qc.invalidateQueries({ queryKey: ['tickets', 'events', ticketId] })
    void qc.invalidateQueries({ queryKey: ['tickets'] })
  }

  const replyMut = useMutation({
    mutationFn: () =>
      ticketsApi.createMessage(ticketId as number, { body: body.trim(), is_internal: canInternal ? isInternal : false }),
    onSuccess: () => {
      show(isInternal && canInternal ? 'Internal note added.' : 'Reply posted.')
      setBody('')
      setIsInternal(false)
      invalidateThread()
    },
    onError: (err) => showError(err),
  })

  const updateMut = useMutation({
    mutationFn: () => ticketsApi.update(ticketId as number, { status: statusSel, priority: prioritySel }),
    onSuccess: () => {
      show('Ticket updated.')
      invalidateThread()
    },
    onError: (err) => showError(err),
  })

  const assignMut = useMutation({
    mutationFn: () => ticketsApi.assign(ticketId as number, { staff_id: Number.parseInt(assigneeId, 10) }),
    onSuccess: () => {
      show('Ticket assigned.')
      invalidateThread()
    },
    onError: (err) => showError(err),
  })

  const onReply = (e: FormEvent) => {
    e.preventDefault()
    setLocalError(null)
    if (!body.trim()) { setLocalError('Write a message first.'); return }
    replyMut.mutate()
  }

  if (ticketId === null || Number.isNaN(ticketId)) {
    return (
      <div className="page">
        <ErrorState message="No ticket selected. Open a ticket from the list." />
        <p style={{ marginTop: 12 }}>
          <Link to={staff ? '/admin/tickets' : '/tickets/mine'}>Back to tickets</Link>
        </p>
      </div>
    )
  }

  const denied = detailQ.isError && !ticket

  return (
    <div className="page">
      <ToastView toast={toast} />
      {detailQ.isLoading ? (
        <LoadingState />
      ) : denied ? (
        <>
          <ErrorState message={errorMessage(detailQ.error)} />
          <p className="small mut" style={{ marginTop: 10 }}>
            You may not have access to this ticket, or it may not exist. Staff see all tickets; owners see only
            their own.
          </p>
          <p style={{ marginTop: 10 }}>
            <Link to={staff ? '/admin/tickets' : '/tickets/mine'}>Back to tickets</Link>
          </p>
        </>
      ) : ticket ? (
        <>
          <div className="card" style={{ marginBottom: 16 }}>
            <div className="spread">
              <div>
                <p className="crumb">
                  <Link to={staff ? '/admin/tickets' : '/tickets/mine'}>Tickets</Link> · #{ticket.id}
                </p>
                <h1 style={{ fontSize: 24 }}>{ticket.subject}</h1>
                <p className="small mut" style={{ marginTop: 6 }}>
                  Requester: {ticket.user_email} · Category: {ticket.category || '—'} · Opened {formatDateTime(ticket.created_at)}
                  {ticket.resolved_at ? ` · Resolved ${formatDateTime(ticket.resolved_at)}` : ''}
                </p>
              </div>
              <div className="row">
                <span className={statusBadgeClass(ticket.status)}>{ticket.status.replace('_', ' ')}</span>
                <span className={priorityBadgeClass(ticket.priority)}>{ticket.priority}</span>
              </div>
            </div>
            <div className="div" />
            <p style={{ whiteSpace: 'pre-wrap' }}>{ticket.description}</p>
            <p className="small mut" style={{ marginTop: 10 }}>
              Assignee: {ticket.assigned_to_email || 'Unassigned'} · Last updated {formatDateTime(ticket.updated_at)}
            </p>
          </div>

          {staff ? (
            <div className="card" style={{ marginBottom: 16 }}>
              <h3>Staff controls</h3>
              <p className="small mut">Status and priority updates and assignment are enforced by the backend.</p>
              <div className="grid g3" style={{ marginTop: 14, alignItems: 'end' }}>
                <div className="field" style={{ marginBottom: 0 }}>
                  <Label htmlFor="thread-status">Status</Label>
                  <select id="thread-status" className="inp" value={statusSel} onChange={(e) => setStatusSel(e.target.value)} disabled={!canManageTickets} title={!canManageTickets ? 'Requires manage_tickets permission' : undefined}>
                    {TICKET_STATUSES.map((s) => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
                  </select>
                </div>
                <div className="field" style={{ marginBottom: 0 }}>
                  <Label htmlFor="thread-priority">Priority</Label>
                  <select id="thread-priority" className="inp" value={prioritySel} onChange={(e) => setPrioritySel(e.target.value)} disabled={!canManageTickets} title={!canManageTickets ? 'Requires manage_tickets permission' : undefined}>
                    {TICKET_PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                  </select>
                </div>
                <div className="field" style={{ marginBottom: 0 }}>
                  <Label htmlFor="thread-assignee">Assign to</Label>
                  {hasAssignPermission && !hasStaffDirectory ? <p className="small mut">Staff assignment is unavailable because the staff directory is reserved for superadmins.</p> : null}
                  {staffQ.isError ? <ErrorState message={errorMessage(staffQ.error)} onRetry={() => void staffQ.refetch()} /> : null}
                  <div className="row">
                    <select id="thread-assignee" className="inp" style={{ flex: 1 }} value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)} disabled={!canAssign || staffQ.isLoading} title={!canAssign ? 'Requires assign_tickets permission' : undefined}>
                      <option value="">Select staff</option>
                      {staffList.map((s) => <option key={s.id} value={s.id}>{s.email} ({s.full_name || s.email})</option>)}
                    </select>
                    <Button variant="secondary" disabled={!canAssign || !assigneeId || assignMut.isPending} onClick={() => assignMut.mutate()}>
                      {assignMut.isPending ? 'Assigning…' : 'Assign'}
                    </Button>
                  </div>
                </div>
              </div>
              <div className="row" style={{ marginTop: 14 }}>
                <Button disabled={!canManageTickets || updateMut.isPending} title={!canManageTickets ? 'Requires manage_tickets permission' : undefined} onClick={() => updateMut.mutate()}>
                  {updateMut.isPending ? 'Saving…' : 'Save status & priority'}
                </Button>
                {!canManageTickets ? <span className="small mut">Requires <span className="pcode">manage_tickets</span> to update.</span> : null}
                {!hasAssignPermission ? <span className="small mut">Requires <span className="pcode">assign_tickets</span> to assign.</span> : hasAssignPermission && !hasStaffDirectory ? <span className="small mut">Staff assignment is reserved for superadmins.</span> : null}
              </div>
            </div>
          ) : null}

          <div className="card" style={{ marginBottom: 16 }}>
            <h3>Conversation</h3>
            {messagesQ.isLoading ? (
              <LoadingState />
            ) : messagesQ.isError ? (
              <ErrorState message={errorMessage(messagesQ.error)} onRetry={() => void messagesQ.refetch()} />
            ) : messages.length === 0 ? (
              <p className="small mut">No replies yet. The ticket description above is the opening message.</p>
            ) : (
              <div className="stack" style={{ marginTop: 14 }}>
                {messages.map((m) => (
                  <div key={m.id} style={{ borderTop: '1px solid var(--line-100)', paddingTop: 12 }}>
                    <div className="spread">
                      <p className="small">
                        <b>{m.author_email}</b>{' '}
                        <span className="mut">{formatDateTime(m.created_at)}</span>{' '}
                        {m.is_internal ? <span className="badge b-warn">Internal note</span> : null}
                      </p>
                    </div>
                    <p style={{ marginTop: 6, whiteSpace: 'pre-wrap' }}>{m.body}</p>
                  </div>
                ))}
              </div>
            )}

            <div className="div" />
            <form onSubmit={onReply} noValidate>
              <div className="field">
                <Label htmlFor="thread-reply">{staff ? 'Reply to ticket' : 'Reply'}</Label>
                <textarea id="thread-reply" className="inp" value={body} onChange={(e) => setBody(e.target.value)} placeholder="Write your message…" />
              </div>
              {canInternal ? (
                <label className="chk" style={{ marginBottom: 14 }}>
                  <input id="thread-internal-note" name="thread-internal-note" type="checkbox" checked={isInternal} onChange={(e) => setIsInternal(e.target.checked)} />
                  <span>Internal note (visible to staff only)</span>
                </label>
              ) : null}
              {localError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{localError}</span></div> : null}
              <Button type="submit" disabled={replyMut.isPending}>{replyMut.isPending ? 'Posting…' : isInternal && canInternal ? 'Add internal note' : 'Post reply'}</Button>
            </form>
          </div>

          <div className="grid g2" style={{ alignItems: 'start' }}>
            <div className="card">
              <h3>Attachments</h3>
              <p className="small mut">Attachment downloads are not available yet — metadata only.</p>
              {attachmentsQ.isLoading ? (
                <LoadingState />
              ) : attachmentsQ.isError ? (
                <ErrorState message={errorMessage(attachmentsQ.error)} onRetry={() => void attachmentsQ.refetch()} />
              ) : attachments.length === 0 ? (
                <p className="small" style={{ marginTop: 10 }}>No attachments registered yet.</p>
              ) : (
                <div className="tblwrap" style={{ marginTop: 12 }}>
                  <table>
                    <caption>Ticket attachments</caption>
                    <thead><tr><th>File</th><th>Size</th><th>Type</th><th>Uploaded by</th><th>When</th></tr></thead>
                    <tbody>
                      {attachments.map((a) => (
                        <tr key={a.id}>
                          <td>{a.file_name}</td>
                          <td className="num">{formatBytes(a.file_size)}</td>
                          <td>{a.content_type || '—'}</td>
                          <td>{a.uploaded_by_email}</td>
                          <td>{formatDateTime(a.created_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="div" />
              <p className="small mut">New uploads are unavailable until the application has a supported private-file upload flow. Existing attachment downloads remain disabled.</p>
            </div>

            <div className="card">
              <h3>Timeline</h3>
              {eventsQ.isLoading ? (
                <LoadingState />
              ) : eventsQ.isError ? (
                <ErrorState message={errorMessage(eventsQ.error)} onRetry={() => void eventsQ.refetch()} />
              ) : events.length === 0 ? (
                <p className="small mut">No timeline events recorded yet.</p>
              ) : (
                <div className="stack" style={{ marginTop: 12 }}>
                  {events.map((ev) => (
                    <div key={ev.id} className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div>
                        <span className="badge b-info">{ev.event_type.replace('_', ' ')}</span>{' '}
                        <span className="small">{ev.description || '—'}</span>
                        <p className="small mut">{ev.actor_email ? `by ${ev.actor_email}` : 'System'}</p>
                      </div>
                      <span className="small mut">{formatDateTime(ev.created_at)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      ) : null}
    </div>
  )
}
