import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  BarChart3,
  Briefcase,
  Check,
  Eye,
  FileText,
  Lock,
  ShieldCheck,
  Sparkles,
  Upload,
  AlertTriangle,
} from 'lucide-react'
import { employeeApi } from '../../features/employee/api'
import { useAuth } from '../../lib/auth/AuthContext'
import { EmptyState } from '../../components/ui/StateViews'
import { humanize, statusBadgeClass } from './shared'

export default function Dashboard() {
  const { user } = useAuth()
  const q = useQuery({
    queryKey: ['employee', 'dashboard'],
    queryFn: () => employeeApi.dashboard(),
  })
  const profileQ = useQuery({
    queryKey: ['employee', 'profile'],
    queryFn: () => employeeApi.profile(),
  })

  if (q.isLoading)
    return (
      <div className="page">
        <article>
          <div className="pagehead">
            <div>
              <h1>Dashboard</h1>
            </div>
          </div>
          <div className="stack" style={{ gap: 10 }} aria-hidden="true">
            <div className="skel" style={{ height: 20, width: '45%' }} />
            <div className="skel" style={{ height: 76 }} />
            <div className="skel" style={{ height: 76, width: '75%' }} />
          </div>
        </article>
      </div>
    )
  if (q.isError)
    return (
      <div className="page">
        <article>
          <div className="pagehead">
            <div>
              <h1>Dashboard</h1>
            </div>
          </div>
          <div className="alert a-err">
            <AlertTriangle className="ic" />
            <p className="small">
              <b>We couldn’t load your dashboard.</b> Your saved profile is safe — try again.
            </p>
          </div>
          <button
            className="btn sec sm"
            type="button"
            style={{ marginTop: 12 }}
            onClick={() => q.refetch()}
          >
            Retry
          </button>
        </article>
      </div>
    )
  if (!q.data)
    return (
      <EmptyState title="No dashboard data yet" message="Complete your profile to get started." />
    )

  const d = q.data
  const isConfirmed = d.profile_status === 'confirmed'
  const pct = Math.min(100, Math.max(0, d.completion_percent))
  const name = user?.full_name?.trim().split(/\s+/)[0] || 'there'
  const hasCv = Boolean(d.cv_version)
  const isVisible = profileQ.data?.visibility === 'public' && isConfirmed
  const visibilityValue = !isConfirmed
    ? 'Hidden'
    : profileQ.data
      ? isVisible ? 'Visible' : 'Hidden'
      : profileQ.isLoading ? 'Loading…' : 'Unavailable'

  const nextStepAlert = () => {
    if (d.next_step === 'confirm_profile')
      return (
        <div className="alert a-info" style={{ marginBottom: 16 }}>
          <Sparkles className="ic" />
          <p className="small">
            <b>Your next step:</b> review and confirm your suggested details.{' '}
          </p>
          <Link className="btn pri sm" to="/employee/review-confirm" style={{ marginLeft: 'auto' }}>
            Review suggestion
          </Link>
        </div>
      )
    if (d.next_step === 'cv_generating')
      return (
        <div className="alert a-info" style={{ marginBottom: 16 }}>
          <FileText className="ic" />
          <p className="small">
            <b>Your next step:</b> your generated CV is being prepared.{' '}
          </p>
          <Link className="btn pri sm" to="/employee/cv-versions" style={{ marginLeft: 'auto' }}>
            Check CV versions
          </Link>
        </div>
      )
    if (d.next_step === 'cv_failed')
      return (
        <div className="alert a-err" style={{ marginBottom: 16 }}>
          <AlertTriangle className="ic" />
          <p className="small">
            <b>CV generation didn’t finish.</b> Your confirmed profile is unaffected — regenerate when ready.
          </p>
          <Link className="btn pri sm" to="/employee/upload-cv" style={{ marginLeft: 'auto' }}>
            Upload new CV
          </Link>
        </div>
      )
    if (d.next_step === 'complete')
      return (
        <div className="alert a-info" style={{ marginBottom: 16 }}>
          <Check className="ic" />
          <p className="small">
            <b>You’re all set.</b> Profile complete.{' '}
          </p>
        </div>
      )
    return (
      <div className="alert a-info" style={{ marginBottom: 16 }}>
        <Sparkles className="ic" />
        <p className="small">
          <b>Your next step:</b> {humanize(d.next_step)}
        </p>
        <Link className="btn pri sm" to="/employee/profile" style={{ marginLeft: 'auto' }}>
          Continue
        </Link>
      </div>
    )
  }

  const cvStatus = humanize(d.cv_extraction_status ?? d.cv_status ?? 'none')
  const generatedStatus = humanize(d.generated_cv_status ?? 'none')

  return (
    <div className="page">
      <article>
        <div className="pagehead">
          <div>
            <h1>Welcome back, {name}</h1>
          </div>
          <div className="acts">
            <Link className="btn sec" to="/employee/upload-cv">
              <Upload className="ic sm" /> Upload new CV
            </Link>
            <Link className="btn pri" to="/employee/review-confirm">
              Review suggestion
            </Link>
          </div>
        </div>

        {nextStepAlert()}

        <div className="kpi-grid">
          <div className="kpi heroK">
            <p className="lab">
              <BarChart3 className="ic sm" /> Profile completeness
            </p>
            <p className="val">{d.completion_percent}%</p>
            <p className="d" style={{ color: 'var(--mist)' }}>
              {d.completion_percent >= 100 ? 'Profile complete' : 'Keep completing your profile'}
            </p>
          </div>
          <div className="kpi">
            <span className="icchip">
              <Sparkles className="ic" />
            </span>
            <p className="lab">CV status</p>
            <p className="val" style={{ fontSize: 21, paddingTop: 8 }}>
              {cvStatus}
            </p>
            <p className="d">
              <span className={statusBadgeClass(d.cv_extraction_status ?? d.cv_status)}>
                <span className="cdot" /> {cvStatus}
              </span>
            </p>
          </div>
          <div className="kpi">
            <span className="icchip">
              <Eye className="ic" />
            </span>
            <p className="lab">Visibility</p>
            <p className="val" style={{ fontSize: 21, paddingTop: 8 }}>
              {visibilityValue}
            </p>
            <p className="d mut">
              {isVisible ? 'Shown in candidate search' : !isConfirmed ? 'Not shown until your profile is confirmed' : profileQ.data ? 'Not shown in candidate search' : profileQ.isLoading ? 'Checking your visibility' : 'Could not verify visibility'}
            </p>
          </div>
          <div className="kpi">
            <span className="icchip">
              <Briefcase className="ic" />
            </span>
            <p className="lab">Job status</p>
            <p className="val" style={{ fontSize: 21, paddingTop: 8 }}>
              {profileQ.data ? humanize(profileQ.data.job_status) : profileQ.isLoading ? 'Loading…' : 'Unavailable'}
            </p>
            <p className="d mut"><Link to="/employee/preferences">Update preferences</Link></p>
          </div>
        </div>

        <div className="grid g32">
          <div className="stack">
            <div className="card">
              <div className="hd">
                <div>
                  <h3>Finish these steps</h3>
                </div>
                  {hasCv && !isConfirmed ? <span className="badge b-info">CV review</span> : null}
              </div>
              <div className="stepper" role="list" aria-label="Profile setup progress">
                <div className={`stp${hasCv ? ' done' : ' now'}`}>
                  <span className="n">{hasCv ? <Check className="ic sm" /> : '1'}</span>
                  <div>
                    <h4>CV uploaded</h4>
                    <p className="cap">
                      {hasCv ? `Version ${d.cv_version}` : 'Upload a CV to begin review'}
                    </p>
                  </div>
                  <span className="bar" />
                </div>
                <div className={`stp${isConfirmed ? ' done' : hasCv ? ' now' : ''}`}>
                  <span className="n">{isConfirmed ? <Check className="ic sm" /> : '2'}</span>
                  <div>
                    <h4>Review &amp; confirm</h4>
                    <p className="cap">{isConfirmed ? 'Your profile is confirmed' : 'Review the extracted details'}</p>
                  </div>
                  <span className="bar" />
                </div>
                <div className={`stp${isVisible ? ' done' : ''}`}>
                  <span className="n">{isVisible ? <Check className="ic sm" /> : '3'}</span>
                  <div>
                    <h4>Appear in search</h4>
                    <p className="cap">{isVisible ? 'Your profile is visible' : !isConfirmed ? 'Confirm and enable visibility' : profileQ.data ? 'Enable visibility in preferences' : 'Visibility status unavailable'}</p>
                  </div>
                </div>
              </div>
              <div className="div" />
              <div className="row">
                <div className="ring" style={{ ['--p' as any]: pct }} role="img" aria-label={`Profile ${pct} percent complete`}>
                  <svg viewBox="0 0 120 120" width="100%" height="100%" aria-hidden="true">
                    <circle cx="60" cy="60" r="52" fill="none" stroke="var(--line-200)" strokeWidth="11" />
                    <circle
                      cx="60"
                      cy="60"
                      r="52"
                      fill="none"
                      stroke="var(--brand-600)"
                      strokeWidth="11"
                      strokeLinecap="round"
                      strokeDasharray={`${(pct / 100) * 326.7} ${326.7 - (pct / 100) * 326.7}`}
                    />
                  </svg>
                  <b>{pct}%</b>
                </div>
                <div style={{ flex: 1, minWidth: 220 }}>
                  <h4>What’s missing?</h4>
                  <div className="row" style={{ marginTop: 10 }}>
                    <Link className="btn pri sm" to="/employee/profile">
                      Complete profile
                    </Link>
                    <Link className="btn ghost sm" to="/employee/preferences">
                      Set visibility
                    </Link>
                  </div>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="hd">
                <div>
                  <h3>Current status</h3>
                </div>
              </div>
              <div className="stack">
                <div className="row">
                  <span className="minia">
                    <Sparkles className="ic sm" />
                  </span>
                  <div style={{ flex: 1, minWidth: 180 }}>
                    <b style={{ color: 'var(--ink-900)' }}>CV extraction</b>
                    <p className="cap">{humanize(d.cv_extraction_status ?? 'not started')}</p>
                  </div>
                  <span className={statusBadgeClass(d.cv_extraction_status ?? '')}>{humanize(d.cv_extraction_status ?? 'not started')}</span>
                </div>
                <div className="row">
                  <span className="minia">
                    <Upload className="ic sm" />
                  </span>
                  <div style={{ flex: 1, minWidth: 180 }}>
                    <b style={{ color: 'var(--ink-900)' }}>Source CV</b>
                    <p className="cap">
                      {d.cv_version ? `Version ${d.cv_version}` : 'No CV uploaded yet'}
                    </p>
                  </div>
                  <span className="cap">{d.cv_version ? 'Uploaded' : 'Not uploaded'}</span>
                </div>
                <div className="row">
                  <span className="minia">
                    <ShieldCheck className="ic sm" />
                  </span>
                  <div style={{ flex: 1, minWidth: 180 }}>
                    <b style={{ color: 'var(--ink-900)' }}>Profile status</b>
                    <p className="cap">{isConfirmed ? 'Confirmed by you' : 'Review required'}</p>
                  </div>
                  <span className={statusBadgeClass(d.profile_status)}>{humanize(d.profile_status)}</span>
                </div>
              </div>
            </div>
          </div>

          <div className="stack">
            <div className="card">
              <div className="hd">
                <div>
                  <h3>Your preview</h3>
                </div>
                <span className="badge b-neu">
                  <Lock className="ic sm" /> Locked fields hidden
                </span>
              </div>
              <div className="cand">
                <div className="top2">
                  <span className="cavatar">ME</span>
                  <div style={{ minWidth: 0 }}>
                    <h4>Candidate</h4>
                    <p className="cap">{generatedStatus}</p>
                  </div>
                  <span className="badge b-warn" style={{ marginLeft: 'auto' }}>
                    {isConfirmed ? 'Confirmed' : 'Draft'}
                  </span>
                </div>
                <div className="row">
                  <span className="chip">{humanize(d.profile_status)}</span>
                  <span className="chip">{humanize(d.cv_status ?? 'no cv')}</span>
                  <span className="chip neu">{pct}% complete</span>
                </div>
                <div className="lockbox">
                  <Lock className="ic" />
                  <p className="small" style={{ marginTop: 6 }}>
                    <b style={{ color: 'var(--ink-900)' }}>Contact &amp; CV unlock after purchase</b>
                    <br />
                    Never shown in preview — not even blurred.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </article>
    </div>
  )
}
