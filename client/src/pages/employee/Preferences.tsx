import { useEffect, useState } from 'react'
import { Lock, AlertTriangle } from 'lucide-react'
import { employeeApi } from '../../features/employee/api'
import type { EmployeeProfile } from '../../features/employee/types'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { useToast } from '../../components/ui/Toast'
import { JOB_STATUSES } from './shared'

export default function Preferences() {
  const toast = useToast()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [visibility, setVisibility] = useState<'public' | 'private'>('public')
  const [jobStatus, setJobStatus] = useState<string>('')
  const [savedVisibility, setSavedVisibility] = useState<'public' | 'private'>('public')
  const [savedJobStatus, setSavedJobStatus] = useState('')
  const [savingVis, setSavingVis] = useState(false)
  const [savingJob, setSavingJob] = useState(false)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const p = await employeeApi.profile()
      const nextVisibility = p.visibility as 'public' | 'private'
      const nextJobStatus = p.job_status ?? ''
      setVisibility(nextVisibility)
      setSavedVisibility(nextVisibility)
      setJobStatus(nextJobStatus)
      setSavedJobStatus(nextJobStatus)
    } catch (e) {
      setError((e as Error).message || 'Failed to load preferences')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const saveVisibility = async () => {
    setSavingVis(true)
    try {
      await employeeApi.setVisibility(visibility)
      toast('Visibility updated')
      await load()
    } catch (e) {
      toast((e as Error).message || 'Failed to update visibility')
    } finally {
      setSavingVis(false)
    }
  }

  const saveJobStatus = async () => {
    setSavingJob(true)
    try {
      await employeeApi.updateProfile({ job_status: jobStatus as EmployeeProfile['job_status'] })
      toast('Job status updated')
      await load()
    } catch (e) {
      toast((e as Error).message || 'Failed to update job status')
    } finally {
      setSavingJob(false)
    }
  }

  if (loading) return <LoadingState />
  if (error) return <ErrorState message={error} onRetry={load} />

  return (
    <div className="page">
      <article>
        <div className="pagehead">
          <div><h1>Visibility &amp; job preferences</h1></div>
        </div>
        <div className="alert a-info" style={{ marginBottom: 16 }}>
          <Lock className="ic" />
          <p className="small"><b>Visibility controls discoverability only.</b> Whether you are public or private, your contact details and CV stay purchase-gated — employers unlock them only after a verified purchase.</p>
        </div>
        <div className="grid g2">
          <div className="card">
            <h3>Are you looking?</h3>
            <p className="small mut" style={{ margin: '8px 0 14px' }}>Shown to employers as availability. <span className="pcode">job_status</span></p>
            <div className="seg" role="group" aria-label="Job seeking status">
              {JOB_STATUSES.map((s) => (
                <button key={s.value} type="button" aria-pressed={jobStatus === s.value} onClick={() => setJobStatus(s.value)}>{s.label}</button>
              ))}
            </div>
            <div className="div" />
            <label className="spread" style={{ marginTop: 16 }}>
              <b style={{ color: 'var(--ink-900)' }}>Shown in search</b>
              <span className="switch">
                <input type="checkbox" checked={visibility === 'public'} onChange={(e) => setVisibility(e.target.checked ? 'public' : 'private')} aria-label="Shown in search" />
                <span className="tr" />
              </span>
            </label>
            <div className="div" />
            <div className="stack" style={{ gap: 14 }}>
              <label className="spread">
                <span><b style={{ color: 'var(--ink-900)' }}>Show exact location</b><span className="cap" style={{ display: 'block' }}>Location visibility controls are not available yet.</span></span>
                <span className="switch"><input type="checkbox" disabled aria-label="Show exact location unavailable" /><span className="tr" /></span>
              </label>
              <label className="spread">
                <span><b style={{ color: 'var(--ink-900)' }}>Available immediately</b><span className="cap" style={{ display: 'block' }}>Notice period is not stored in your profile yet.</span></span>
                <span className="switch"><input type="checkbox" disabled aria-label="Available immediately unavailable" /><span className="tr" /></span>
              </label>
            </div>
          </div>
          <div className="stack">
            <div className="card">
              <h3>Preferred roles &amp; locations</h3>
              <div className="field" style={{ marginTop: 14 }}>
                <label htmlFor="preferred-locations">Preferred locations</label>
                <input id="preferred-locations" className="inp" placeholder="Unavailable until preferences are supported" disabled />
              </div>
              <div className="field">
                <label htmlFor="notice-period">Notice period</label>
                <select id="notice-period" className="inp" disabled defaultValue="">
                  <option value="">Unavailable until preferences are supported</option>
                </select>
              </div>
              <p className="cap">These preferences are not saved by the current profile API.</p>
            </div>
            <div className="alert a-warn">
              <AlertTriangle className="ic" />
              <p><b>Private profiles are not shown in search.</b> Public or private, contact and CV access still requires a purchase.</p>
            </div>
            <div className="row" style={{ gap: 8 }}>
              <button className="btn pri" type="button" onClick={saveVisibility} disabled={savingVis || loading || visibility === savedVisibility}>{savingVis ? 'Saving…' : 'Save visibility'}</button>
              <button className="btn pri" type="button" onClick={saveJobStatus} disabled={savingJob || loading || jobStatus === savedJobStatus}>{savingJob ? 'Saving…' : 'Save job status'}</button>
            </div>
          </div>
        </div>
      </article>
    </div>
  )
}
