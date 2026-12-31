import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ticketsApi } from '../../features/tickets/api'
import type { Ticket } from '../../features/tickets/types'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { formatDateTime } from './shared'
import { useToast } from '../../components/ui/Toast'

const CATEGORIES = ['General support', 'Payment issue', 'Refund request', 'Cancellation', 'Account update', 'Bug report']

export default function Support() {
  const toast = useToast()
  const navigate = useNavigate()
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState(CATEGORIES[0])
  const [priority, setPriority] = useState<'low' | 'medium' | 'high' | 'urgent'>('medium')
  const [creating, setCreating] = useState(false)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await ticketsApi.list()
      setTickets(data.results ?? [])
    } catch (e) {
      setError((e as Error).message || 'Failed to load tickets')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    setCreating(true)
    try {
      const t = await ticketsApi.create({ subject, description, category, priority })
      toast('Ticket created')
      setSubject(''); setDescription('')
      navigate(`/tickets/${t.id}`)
    } catch (err) {
      toast((err as Error).message || 'Failed to create ticket')
    } finally {
      setCreating(false)
      load()
    }
  }

  if (loading) return <LoadingState />
  if (error) return <ErrorState message={error} onRetry={load} />

  return (
    <div className="page">
      <h1>Support</h1>
      <div className="card">
        <h2>New ticket</h2>
        <form onSubmit={create}>
          <div className="field"><label htmlFor="support-subject">Subject</label><input id="support-subject" name="support-subject" className="inp" value={subject} onChange={(e) => setSubject(e.target.value)} required /></div>
          <div className="field"><label htmlFor="support-description">Description</label><textarea id="support-description" name="support-description" className="inp" value={description} onChange={(e) => setDescription(e.target.value)} required /></div>
          <div className="frow">
            <div className="field"><label htmlFor="support-category">Category</label>
              <select id="support-category" name="support-category" className="inp" value={category} onChange={(e) => setCategory(e.target.value)}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select>
            </div>
            <div className="field"><label htmlFor="support-priority">Priority</label>
              <select id="support-priority" name="support-priority" className="inp" value={priority} onChange={(e) => setPriority(e.target.value as any)}>
                <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
              </select>
            </div>
          </div>
          <button className="btn pri" type="submit" disabled={creating}>{creating ? 'Creating…' : 'Create ticket'}</button>
        </form>
      </div>
      {tickets.length === 0 ? <EmptyState title="No tickets" message="You haven't created any support tickets yet." /> : (
        <div className="tblwrap">
          <table className="tbl">
            <thead><tr><th>Subject</th><th>Status</th><th>Priority</th><th>Updated</th><th></th></tr></thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.id}>
                  <td>{t.subject}</td>
                  <td><span>{t.status}</span></td>
                  <td>{t.priority}</td>
                  <td>{formatDateTime(t.updated_at)}</td>
                  <td><Link to={`/tickets/${t.id}`} className="btn ghost">View</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
