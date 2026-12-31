import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
  errorMessage,
  formatDateTime,
  PageHead,
  priorityBadgeClass,
  statusBadgeClass,
  ticketsApi,
  TICKET_PRIORITIES,
  ToastView,
  useToast,
} from '../admin/shared'
import Thread from './Thread'

export default function Mine() {
  const auth = useAuth()
  const qc = useQueryClient()
  const params = useParams()
  const { toast, show, showError } = useToast()

  const isStaffRoute = auth.hasRole('subadmin') || auth.hasRole('superadmin')

  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState('')
  const [priority, setPriority] = useState('medium')
  const [localError, setLocalError] = useState<string | null>(null)
  const [page, setPage] = useState(1)

  const listQ = useQuery({
    queryKey: ['tickets', 'mine', page],
    queryFn: () => ticketsApi.list(page),
    enabled: !params.id,
  })

  const createMut = useMutation({
    mutationFn: () =>
      ticketsApi.create({
        subject: subject.trim(),
        description: description.trim(),
        category: category.trim() || undefined,
        priority,
      }),
    onSuccess: (data) => {
      show(`Ticket #${data.id} created.`)
      setSubject('')
      setDescription('')
      setCategory('')
      setPriority('medium')
      void qc.invalidateQueries({ queryKey: ['tickets'] })
    },
    onError: (err) => showError(err),
  })

  const onCreate = (e: FormEvent) => {
    e.preventDefault()
    setLocalError(null)
    if (!subject.trim()) { setLocalError('Subject is required.'); return }
    if (!description.trim()) { setLocalError('Description is required.'); return }
    createMut.mutate()
  }

  if (params.id) {
    return <Thread staff={isStaffRoute} />
  }

  const tickets = listQ.data?.results ?? []
  const totalPages = Math.max(1, Math.ceil((listQ.data?.count ?? 0) / 20))

  return (
    <div className="page">
      <PageHead title="My tickets" sub="Support conversations you opened. Staff replies appear here; internal staff notes are never shown to you." />
      <ToastView toast={toast} />

      <div className="grid g23" style={{ alignItems: 'start' }}>
        <div>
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
                  <caption>Your support tickets</caption>
                  <thead>
                    <tr>
                      <th>Subject</th>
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
                          <Link to={`/tickets/${t.id}`}>{t.subject}</Link>
                        </td>
                        <td>{t.category || '—'}</td>
                        <td><span className={priorityBadgeClass(t.priority)}>{t.priority}</span></td>
                        <td><span className={statusBadgeClass(t.status)}>{t.status.replace('_', ' ')}</span></td>
                        <td>{t.assigned_to_email || 'Unassigned'}</td>
                        <td>{formatDateTime(t.updated_at)}</td>
                        <td>
                          <Link className="btn ghost sm" to={`/tickets/${t.id}`}>Open</Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="spread" style={{ marginTop: 12 }}>
                <p className="small mut">Page {page} of {totalPages} · {listQ.data?.count ?? 0} tickets</p>
                <div className="row">
                  <Button variant="secondary" disabled={page <= 1 || listQ.isFetching} onClick={() => setPage((p) => Math.max(1, p - 1))}>Previous</Button>
                  <Button variant="secondary" disabled={page >= totalPages || listQ.isFetching} onClick={() => setPage((p) => p + 1)}>Next</Button>
                </div>
              </div>
            </>
          )}
        </div>

        <div className="card">
          <h3>New support ticket</h3>
          <form onSubmit={onCreate} noValidate style={{ marginTop: 12 }}>
            <div className="field">
              <Label htmlFor="mine-subject">Subject *</Label>
              <Input id="mine-subject" value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Brief summary" maxLength={200} />
            </div>
            <div className="field">
              <Label htmlFor="mine-description">Description *</Label>
              <textarea id="mine-description" className="inp" value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Describe the problem, including steps and any reference IDs (never passwords or secrets)." />
            </div>
            <div className="frow">
              <div className="field">
                <Label htmlFor="mine-category">Category</Label>
                <Input id="mine-category" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="e.g. billing, account" />
              </div>
              <div className="field">
                <Label htmlFor="mine-priority">Priority</Label>
                <select id="mine-priority" className="inp" value={priority} onChange={(e) => setPriority(e.target.value)}>
                  {TICKET_PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </div>
            </div>
            {localError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{localError}</span></div> : null}
            {createMut.isError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{errorMessage(createMut.error)}</span></div> : null}
            <Button type="submit" disabled={createMut.isPending} className="w">{createMut.isPending ? 'Creating…' : 'Create ticket'}</Button>
          </form>
        </div>
      </div>
    </div>
  )
}
