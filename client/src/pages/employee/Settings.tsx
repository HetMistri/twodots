import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../../features/auth/api'
import { useAuth } from '../../lib/auth/AuthContext'
import { useToast } from '../../components/ui/Toast'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { PageHead } from './shared'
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
      <PageHead title="Settings" sub="Account and data management" />
      <div className="card">
        <h2>Change password</h2>
        <form onSubmit={changePassword}>
          <div className="field"><label htmlFor="settings-current-password">Current password</label><input id="settings-current-password" name="settings-current-password" className="inp" type="password" value={current} onChange={(e) => setCurrent(e.target.value)} required /></div>
          <div className="field"><label htmlFor="settings-new-password">New password</label><input id="settings-new-password" name="settings-new-password" className="inp" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></div>
          <div className="field"><label htmlFor="settings-confirm-password">Confirm password</label><input id="settings-confirm-password" name="settings-confirm-password" className="inp" type="password" value={password2} onChange={(e) => setPassword2(e.target.value)} required /></div>
          {pwError && <div className="alert a-err" role="alert">{pwError}</div>}
          <button className="btn pri" type="submit" disabled={pwLoading}>{pwLoading ? 'Saving…' : 'Change password'}</button>
        </form>
      </div>
      <div className="card">
        <h2>Your data</h2>
        <p>Download a copy of your data.</p>
        <button className="btn" onClick={exportData}>Export CSV</button>
      </div>
      <div className="card">
        <h2>Danger zone</h2>
        {delLoading ? <LoadingState /> : delError ? <ErrorState message={delError} onRetry={loadDeletion} /> : deletion?.scheduled ? (
          <div>
            <p>Deletion scheduled for {deletion.deletion_scheduled_at}. Days remaining: {deletion.days_remaining}.</p>
            <button className="btn" onClick={cancelDeletion} disabled={cancelling}>{cancelling ? 'Cancelling…' : 'Cancel deletion'}</button>
          </div>
        ) : (
          <div>
            <p>Requesting deletion starts a 31-day grace period after OTP verification. You can cancel during that time.</p>
            <button className="btn dng" onClick={requestDeletion} disabled={requesting}>{requesting ? 'Requesting…' : 'Request deletion'}</button>
          </div>
        )}
      </div>
    </div>
  )
}
