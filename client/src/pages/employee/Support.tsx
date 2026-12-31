import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Plus, FileText } from 'lucide-react'
import { ticketsApi } from '../../features/tickets/api'
import type { Ticket } from '../../features/tickets/types'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { useToast } from '../../components/ui/Toast'
import { statusBadgeClass, formatDateTime } from './shared'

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
      <article>
        <div className="pagehead">
          <div><h1>Support tickets</h1></div>
          <div className="acts">
            <button className="btn pri sm" type="button" onClick={() => document.getElementById('new-ticket-subject')?.focus()}><Plus className="ic sm" /> New ticket</button>
          </div>
        </div>
        {tickets.length === 0 ? (
          <EmptyState title="No tickets yet" message="Questions about your profile, CV or privacy — we usually reply within 1 business day." />
        ) : (
          <div className="tblwrap" tabIndex={0} aria-label="Your support tickets">
            <table>
              <thead><tr><th>Ticket</th><th>Subject</th><th>Updated</th><th>Status</th><th className="r">Open</th></tr></thead>
              <tbody>
                {tickets.map((t) => (
                  <tr key={t.id}>
                    <td className="num">#{t.id}</td>
                    <td><b style={{ color: 'var(--ink-900)' }}>{t.subject}</b><p className="cap">{t.category}</p></td>
                    <td>{formatDateTime(t.updated_at)}</td>
                    <td><span className={statusBadgeClass(t.status)}>{humanizeSafe(t.status)}</span></td>
                    <td className="r"><Link to={`/tickets/${t.id}`} className="btn ghost sm">View <FileText className="ic sm" /></Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="tbl-cap"><span>Attachments stay private; staff see only what you attach.</span><span>We usually reply within 1 business day</span></div>
          </div>
        )}
        <div className="grid g2" style={{ marginTop: 16 }}>
          <div className="card">
            <h3>New ticket</h3>
            <form onSubmit={create} style={{ marginTop: 12 }}>
              <div className="frow">
                <div className="field">
                  <label>Topic</label>
                  <select className="inp" value={category} onChange={(e) => setCategory(e.target.value)}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select>
                </div>
                <div className="field">
                  <label>Priority</label>
                  <select className="inp" value={priority} onChange={(e) => setPriority(e.target.value as any)}>
                    <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
                  </select>
                </div>
              </div>
              <div className="field"><label htmlFor="new-ticket-subject">Subject</label><input id="new-ticket-subject" className="inp" placeholder="Short summary" value={subject} onChange={(e) => setSubject(e.target.value)} required /></div>
              <div className="field"><label>Details</label><textarea className="inp" placeholder="What happened? Include payment/order IDs, not card details." value={description} onChange={(e) => setDescription(e.target.value)} required /></div>
              <div className="row" style={{ justifyContent: 'flex-end' }}>
                <button className="btn pri" type="submit" disabled={creating}>{creating ? 'Creating…' : 'Create ticket'}</button>
              </div>
            </form>
          </div>
          <div className="card">
            <h3>Attachments</h3>
            <p className="cap" style={{ marginTop: 12 }}>Add attachments from a ticket thread. Files and download access are managed per ticket.</p>
          </div>
        </div>
      </article>
    </div>
  )
}

function humanizeSafe(v: string | null | undefined) {
  if (!v) return '—'
  return v.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
}
