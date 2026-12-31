import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ticketsApi } from '../../features/tickets/api'
import type { Ticket } from '../../features/tickets/types'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { Button } from '../../components/ui/Button'
import { useToast } from '../../components/ui/Toast'
import { Modal } from '../../components/ui/Modal'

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
  const [newTicketOpen, setNewTicketOpen] = useState(false)
  const closeNewTicket = useCallback(() => setNewTicketOpen(false), [])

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
      setNewTicketOpen(false)
      setSubject(''); setDescription('')
      navigate(`/tickets/${t.id}`)
    } catch (err) {
      toast((err as Error).message || 'Failed to create ticket')
    } finally {
      setCreating(false)
      load()
    }
  }

  if (loading) return <div className="page" aria-busy="true"><div className="pagehead"><div><h1>Support &amp; refunds</h1></div></div><LoadingState label="Loading support tickets…" /></div>
  if (error) return <div className="page"><div className="pagehead"><div><h1>Support &amp; refunds</h1></div></div><ErrorState message={error} onRetry={load} /></div>

  return (
    <div className="page">
      <div className="pagehead">
        <div><h1>Support &amp; refunds</h1></div>
        <div className="acts">
          <Button onClick={() => setNewTicketOpen(true)}>New ticket</Button>
        </div>
      </div>
      <div className="stack">
      {tickets.length === 0 ? (
        <EmptyState title="No tickets yet" message="Use New ticket for refunds, cancellations or payment questions." />
      ) : (
        <div className="tblwrap" tabIndex={0} aria-label="Employer tickets">
          <table>
            <thead><tr><th>Ticket</th><th>Subject</th><th>Type</th><th>Status</th><th className="r">Open</th></tr></thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.id}>
                  <td className="num">#T-{t.id}</td>
                  <td><b style={{ color: 'var(--ink-900)' }}>{t.subject}</b></td>
                  <td>{t.category}</td>
                  <td><span className="badge b-info">{t.status}</span></td>
                  <td className="r"><Link to={`/tickets/${t.id}`} className="btn ghost sm">View</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="tbl-cap"><span>Tickets never move money and never revoke an entitlement by themselves.</span></div>
        </div>
      )}
      {tickets.length > 0 && <p className="small mut">Open a ticket to read the conversation and staff replies.</p>}
      <Modal open={newTicketOpen} onClose={closeNewTicket} title="New support ticket" wide>
        <form onSubmit={create}>
          <p className="small mut" style={{ marginBottom: 14 }}>Staff reply here. Tickets never auto-move money or access. File attachments are unavailable right now.</p>
          <div className="field"><Label htmlFor="support-subject">Subject</Label><Input id="support-subject" name="support-subject" value={subject} onChange={(e) => setSubject(e.target.value)} required /></div>
          <div className="field"><Label htmlFor="support-description">Description</Label><textarea id="support-description" name="support-description" className="inp" value={description} onChange={(e) => setDescription(e.target.value)} required /></div>
          <div className="frow">
            <div className="field"><Label htmlFor="support-category">Category</Label>
              <select id="support-category" name="support-category" className="inp" value={category} onChange={(e) => setCategory(e.target.value)}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select>
            </div>
            <div className="field"><label htmlFor="support-priority">Priority</label>
              <select id="support-priority" name="support-priority" className="inp" value={priority} onChange={(e) => setPriority(e.target.value as 'low' | 'medium' | 'high' | 'urgent')}>
                <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
              </select>
            </div>
          </div>
          <div className="acts">
            <Button type="button" variant="secondary" onClick={closeNewTicket}>Cancel</Button>
            <Button type="submit" disabled={creating}>{creating ? 'Creating…' : 'Create ticket'}</Button>
          </div>
        </form>
      </Modal>
      </div>
    </div>
  )
}
