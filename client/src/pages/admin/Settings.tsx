import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
  adminApi,
  errorMessage,
  FieldError,
  firstFieldError,
  formatDateTime,
  LockedBlock,
  PageHead,
  pageResults,
  ToastView,
  useToast,
} from './shared'
import type { SettingRevision } from './shared'

const MB = 1048576

function bytesToMb(bytes: number): string {
  return (bytes / MB).toFixed(1)
}

export default function Settings() {
  const auth = useAuth()
  const qc = useQueryClient()
  const { toast, show, showError } = useToast()
  const canManage = auth.can('manage_platform_settings')

  const [supportEmail, setSupportEmail] = useState('')
  const [cvMb, setCvMb] = useState('')
  const [ticketMb, setTicketMb] = useState('')
  const [allowedTypes, setAllowedTypes] = useState<string[]>(['pdf', 'docx'])
  const [attachmentsEnabled, setAttachmentsEnabled] = useState(true)
  const [slaNote, setSlaNote] = useState('')
  const [localError, setLocalError] = useState<string | null>(null)
  const [expandedRevision, setExpandedRevision] = useState<number | null>(null)
  const [revPage, setRevPage] = useState(1)

  const settingsQ = useQuery({
    queryKey: ['admin', 'platform-settings'],
    queryFn: () => adminApi.settings(),
    enabled: canManage,
  })
  const revisionsQ = useQuery({
    queryKey: ['admin', 'platform-revisions', revPage],
    queryFn: () => adminApi.revisions(revPage),
    enabled: canManage,
  })
  const revisionDetailQ = useQuery({
    queryKey: ['admin', 'platform-revision', expandedRevision],
    queryFn: () => adminApi.revisionDetail(expandedRevision as number),
    enabled: canManage && expandedRevision !== null,
  })

  useEffect(() => {
    const d = settingsQ.data
    if (!d) return
    setSupportEmail(d.support_email ?? '')
    setCvMb(bytesToMb(d.cv_max_size_bytes))
    setTicketMb(bytesToMb(d.ticket_attachment_max_size_bytes))
    setAllowedTypes(d.allowed_cv_types ?? ['pdf'])
    setAttachmentsEnabled(Boolean(d.ticket_attachments_enabled))
    setSlaNote(d.ticket_sla_note ?? '')
  }, [settingsQ.data])

  const saveMut = useMutation({
    mutationFn: (body: {
      support_email: string
      cv_max_size_bytes: number
      ticket_attachment_max_size_bytes: number
      allowed_cv_types: string[]
      ticket_attachments_enabled: boolean
      ticket_sla_note: string
    }) => adminApi.updateSettings(body),
    onSuccess: (data) => {
      show(`Settings saved (revision ${data.revision}).`)
      void qc.invalidateQueries({ queryKey: ['admin', 'platform-settings'] })
      void qc.invalidateQueries({ queryKey: ['admin', 'platform-revisions'] })
    },
    onError: (err) => showError(err),
  })

  const onSave = (e: FormEvent) => {
    e.preventDefault()
    setLocalError(null)
    const cv = Number.parseFloat(cvMb)
    const tk = Number.parseFloat(ticketMb)
    if (!cvMb.trim() || Number.isNaN(cv) || cv < 1 || cv > 20) {
      setLocalError('CV max size must be between 1 and 20 MB.')
      return
    }
    if (!ticketMb.trim() || Number.isNaN(tk) || tk < 1 || tk > 20) {
      setLocalError('Ticket attachment max size must be between 1 and 20 MB.')
      return
    }
    if (allowedTypes.length === 0) {
      setLocalError('Select at least one allowed CV type.')
      return
    }
    if (!supportEmail.trim()) {
      setLocalError('Support email is required.')
      return
    }
    saveMut.mutate({
      support_email: supportEmail.trim(),
      cv_max_size_bytes: Math.round(cv * MB),
      ticket_attachment_max_size_bytes: Math.round(tk * MB),
      allowed_cv_types: allowedTypes,
      ticket_attachments_enabled: attachmentsEnabled,
      ticket_sla_note: slaNote.trim(),
    })
  }

  const revisions = pageResults<SettingRevision>(revisionsQ.data)
  const revTotalPages = Math.max(1, Math.ceil((revisionsQ.data?.count ?? 0) / 20))

  return (
    <div className="page">
      <PageHead title="Platform settings" sub="Operational settings only — secrets such as payment keys are never shown or edited here." />
      <ToastView toast={toast} />

      {!canManage ? (
        <LockedBlock perm="manage_platform_settings" />
      ) : settingsQ.isLoading ? (
        <LoadingState />
      ) : settingsQ.isError ? (
        <ErrorState message={errorMessage(settingsQ.error)} />
      ) : (
        <div className="grid g2" style={{ alignItems: 'start' }}>
          <div className="card">
            <h3>Lockbox settings</h3>
            <form onSubmit={onSave} noValidate style={{ marginTop: 14 }}>
              <div className="field">
                <Label htmlFor="settings-support-email">Support email *</Label>
                <Input
                  id="settings-support-email"
                  type="email"
                  value={supportEmail}
                  onChange={(e) => setSupportEmail(e.target.value)}
                  error={Boolean(firstFieldError(saveMut.error, 'support_email'))}
                />
                <FieldError text={firstFieldError(saveMut.error, 'support_email')} />
              </div>
              <div className="frow">
                <div className="field">
                  <Label htmlFor="settings-cv-mb">CV max size (MB) *</Label>
                  <Input
                    id="settings-cv-mb"
                    inputMode="decimal"
                    value={cvMb}
                    onChange={(e) => setCvMb(e.target.value)}
                    error={Boolean(firstFieldError(saveMut.error, 'cv_max_size_bytes'))}
                  />
                  <p className="hint">1–20 MB. Currently {settingsQ.data ? `${settingsQ.data.cv_max_size_bytes} bytes` : '—'}.</p>
                  <FieldError text={firstFieldError(saveMut.error, 'cv_max_size_bytes')} />
                </div>
                <div className="field">
                  <Label htmlFor="settings-ticket-mb">Ticket attachment max (MB) *</Label>
                  <Input
                    id="settings-ticket-mb"
                    inputMode="decimal"
                    value={ticketMb}
                    onChange={(e) => setTicketMb(e.target.value)}
                    error={Boolean(firstFieldError(saveMut.error, 'ticket_attachment_max_size_bytes'))}
                  />
                  <p className="hint">1–20 MB. Currently {settingsQ.data ? `${settingsQ.data.ticket_attachment_max_size_bytes} bytes` : '—'}.</p>
                  <FieldError text={firstFieldError(saveMut.error, 'ticket_attachment_max_size_bytes')} />
                </div>
              </div>
              <div className="field">
                <Label>Allowed CV types *</Label>
                <div className="row" style={{ gap: 18 }}>
                  {['pdf', 'docx'].map((t) => (
                    <label key={t} className="chk">
                      <input
                        id={`cv-type-${t}`}
                        name={`cv-type-${t}`}
                        type="checkbox"
                        checked={allowedTypes.includes(t)}
                        onChange={(e) =>
                          setAllowedTypes((prev) => (e.target.checked ? [...prev, t] : prev.filter((x) => x !== t)))
                        }
                      />
                      <span>.{t}</span>
                    </label>
                  ))}
                </div>
                <p className="hint">At least one type must stay enabled. Server stores bare extensions without dots.</p>
                <FieldError text={firstFieldError(saveMut.error, 'allowed_cv_types')} />
              </div>
              <div className="field">
                <span className="label" style={{ display: 'block', marginBottom: 8 }}>Ticket attachments</span>
                <label className="row" style={{ gap: 12 }}>
                  <span className="switch">
                    <input
                      id="settings-attachments"
                      name="settings-attachments"
                      type="checkbox"
                      checked={attachmentsEnabled}
                      onChange={(e) => setAttachmentsEnabled(e.target.checked)}
                      aria-label="Allow ticket attachments"
                    />
                    <span className="tr" />
                  </span>
                  <span>{attachmentsEnabled ? 'Enabled' : 'Disabled'}</span>
                </label>
              </div>
              <div className="field">
                <Label htmlFor="settings-sla">Ticket SLA note</Label>
                <Input id="settings-sla" value={slaNote} onChange={(e) => setSlaNote(e.target.value)} placeholder="Informational note shown with tickets" maxLength={300} />
                <p className="hint">Up to 300 characters. Informational only.</p>
                <FieldError text={firstFieldError(saveMut.error, 'ticket_sla_note')} />
              </div>
              {localError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{localError}</span></div> : null}
              {saveMut.isError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{errorMessage(saveMut.error)}</span></div> : null}
              <Button type="submit" disabled={saveMut.isPending} className="w">
                {saveMut.isPending ? 'Saving…' : 'Save settings'}
              </Button>
            </form>
          </div>

          <div className="card">
            <h3>Revision history</h3>
            <p className="small mut">Every save appends an immutable revision snapshot.</p>
            {revisionsQ.isLoading ? (
              <LoadingState />
            ) : revisionsQ.isError ? (
              <ErrorState message={errorMessage(revisionsQ.error)} />
            ) : revisions.length === 0 ? (
              <EmptyState />
            ) : (
              <>
                <div className="tblwrap" style={{ marginTop: 12 }}>
                  <table>
                    <caption>Settings revisions</caption>
                    <thead><tr><th>Revision</th><th>When</th><th>Changed by</th><th>Reason</th><th>Keys</th><th aria-label="Expand" /></tr></thead>
                    <tbody>
                      {revisions.map((r) => (
                        <tr key={r.revision}>
                          <td className="num">#{r.revision}</td>
                          <td>{formatDateTime(r.changed_at)}</td>
                          <td>{r.changed_by ?? '—'}</td>
                          <td>{r.change_reason || '—'}</td>
                          <td>
                            <span className="row" style={{ gap: 6 }}>
                              {(r.changed_keys ?? []).map((k) => <span key={k} className="chip neu">{k}</span>)}
                            </span>
                          </td>
                          <td>
                            <Button
                              variant="ghost"
                              className="sm"
                              onClick={() => setExpandedRevision(expandedRevision === r.revision ? null : r.revision)}
                            >
                              {expandedRevision === r.revision ? 'Hide' : 'Values'}
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {expandedRevision !== null ? (
                  <div style={{ marginTop: 14 }}>
                    {revisionDetailQ.isLoading ? (
                      <LoadingState />
                    ) : revisionDetailQ.isError ? (
                      <ErrorState message={errorMessage(revisionDetailQ.error)} />
                    ) : revisionDetailQ.data ? (
                      <div>
                        <p className="small"><b>Revision {revisionDetailQ.data.revision}</b> snapshot values:</p>
                        <pre style={{ marginTop: 8, fontSize: 12, overflowX: 'auto', background: 'var(--surface-100)', padding: 12, borderRadius: 10 }}>
                          {JSON.stringify(revisionDetailQ.data.values ?? {}, null, 2)}
                        </pre>
                      </div>
                    ) : null}
                  </div>
                ) : null}
                <div className="spread" style={{ marginTop: 12 }}>
                  <p className="small mut">Page {revPage} of {revTotalPages}</p>
                  <div className="row">
                    <Button variant="secondary" disabled={revPage <= 1 || revisionsQ.isFetching} onClick={() => setRevPage((p) => Math.max(1, p - 1))}>Previous</Button>
                    <Button variant="secondary" disabled={revPage >= revTotalPages || revisionsQ.isFetching} onClick={() => setRevPage((p) => p + 1)}>Next</Button>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
