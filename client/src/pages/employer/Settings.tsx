import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../../features/auth/api'
import { useAuth } from '../../lib/auth/AuthContext'
import { useToast } from '../../components/ui/Toast'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { Button } from '../../components/ui/Button'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import type { DeletionStatus } from '../../features/auth/types'

export default function Settings() {
  const toast = useToast()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [current, setCurrent] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [pwLoading, setPwLoading] = useState(false)
  const [pwError, setPwError] = useState<string | null>(null)

  const [deletion, setDeletion] = useState<DeletionStatus | null>(null)
  const [delLoading, setDelLoading] = useState(true)
  const [delError, setDelError] = useState<string | null>(null)
  const [requesting, setRequesting] = useState(false)
  const [cancelling, setCancelling] = useState(false)

  const loadDeletion = async () => {
    setDelLoading(true)
    setDelError(null)
    try {
      const d = await authApi.deletionStatus()
      setDeletion(d)
    } catch (e) {
      setDelError((e as Error).message || 'Failed to load deletion status')
    } finally {
      setDelLoading(false)
    }
  }

  useEffect(() => { loadDeletion() }, [])

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setPwError(null)
    if (password.length < 8) { setPwError('Password must be at least 8 characters'); return }
    if (password !== password2) { setPwError('Passwords do not match'); return }
    setPwLoading(true)
    try {
      await authApi.changePassword({ current_password: current, password, password2 })
      toast('Password changed')
      setCurrent(''); setPassword(''); setPassword2('')
    } catch (err: any) {
      const code = err?.code || err?.status
      if (code === 401 || code === 'E201' || /current/i.test(err?.message || '')) {
        setPwError('Current password incorrect')
      } else {
        setPwError(err?.message || 'Failed to change password')
      }
    } finally {
      setPwLoading(false)
    }
  }

  const exportData = async () => {
    try {
      await authApi.exportCsv()
      toast('Export started')
    } catch (e) {
      toast((e as Error).message || 'Export failed')
    }
  }

  const requestDeletion = async () => {
    setRequesting(true)
    try {
      await authApi.requestDeletion({ reason: 'user requested' })
      toast('Deletion requested')
      navigate(`/otp-verify?purpose=account_deletion&email=${encodeURIComponent(user?.email || '')}`)
    } catch (e) {
      toast((e as Error).message || 'Failed to request deletion')
    } finally {
      setRequesting(false)
    }
  }

  const cancelDeletion = async () => {
    setCancelling(true)
    try {
      await authApi.cancelDeletion({ reason: 'user cancelled' })
      toast('Deletion cancelled')
      await loadDeletion()
    } catch (e) {
      toast((e as Error).message || 'Failed to cancel deletion')
    } finally {
      setCancelling(false)
    }
  }

  return (
    <div className="page">
      <div className="pagehead"><div><h1>Settings</h1></div></div>
      <div className="grid g2">
      <div className="card">
        <h2>Security</h2>
        <p className="small mut" style={{ margin: '6px 0 12px' }}>Update the password used to sign in to your employer account.</p>
        <form onSubmit={changePassword}>
          <div className="field"><Label htmlFor="settings-current-password">Current password</Label><Input id="settings-current-password" name="settings-current-password" type="password" value={current} onChange={(e) => setCurrent(e.target.value)} required /></div>
          <div className="field"><Label htmlFor="settings-new-password">New password</Label><Input id="settings-new-password" name="settings-new-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></div>
          <div className="field"><Label htmlFor="settings-confirm-password">Confirm password</Label><Input id="settings-confirm-password" name="settings-confirm-password" type="password" value={password2} onChange={(e) => setPassword2(e.target.value)} required /></div>
          {pwError && <div className="alert a-err" role="alert">{pwError}</div>}
          <Button type="submit" disabled={pwLoading}>{pwLoading ? 'Saving…' : 'Change password'}</Button>
        </form>
      </div>
      <div className="card">
        <h2>Your data export</h2>
        <p className="small mut" style={{ margin: '6px 0 12px' }}>Request a copy of your account data. Exporting does not delete your account.</p>
        <Button variant="secondary" onClick={exportData}>Export CSV</Button>
      </div>
      <div className="card" style={{ borderColor: 'var(--danger)', gridColumn: '1 / -1' }}>
        <h2>Delete account</h2>
        <p className="small mut" style={{ margin: '6px 0 12px' }}>Deletion begins after OTP verification. You can cancel during the 31-day grace period.</p>
        {delLoading ? <LoadingState /> : delError ? <ErrorState message={delError} onRetry={loadDeletion} /> : deletion?.scheduled ? (
          <div>
            <p>Deletion scheduled for {deletion.deletion_scheduled_at ? new Date(deletion.deletion_scheduled_at).toLocaleString() : 'the end of your grace period'}. Days remaining: {deletion.days_remaining ?? '—'}.</p>
            <Button variant="secondary" onClick={cancelDeletion} disabled={cancelling}>{cancelling ? 'Cancelling…' : 'Cancel deletion'}</Button>
          </div>
        ) : (
          <div>
            <Button variant="danger" onClick={requestDeletion} disabled={requesting}>{requesting ? 'Requesting…' : 'Request deletion'}</Button>
          </div>
        )}
      </div>
      </div>
    </div>
  )
}
