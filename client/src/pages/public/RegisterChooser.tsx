import { Link } from 'react-router-dom'
import { UserRound, Briefcase } from 'lucide-react'

export default function RegisterChooser() {
  return (
    <section className="auth-card" aria-labelledby="register-title">
        <div className="authbackrow"><Link to="/" className="small">← Back to home</Link></div>
        <div className="card">
          <h1 id="register-title">Create your account</h1>
          <p className="small mut" style={{ margin: '6px 0 18px' }}>After you register, we email a 6-digit verification code. Enter it to activate your account — no admin approval and no payment are needed to start. Building your profile and uploading a CV happen afterwards, at your own pace.</p>
          <div className="grid g2">
            <Link className="card hover" style={{ textDecoration: 'none', padding: 20 }} to="/register/employee">
              <span className="minia" style={{ width: 46, height: 46, borderRadius: 14 }}><UserRound className="ic" aria-hidden="true" /></span>
              <h4 style={{ margin: '12px 0 6px' }}>I am an Employee</h4>
              <p className="small mut">Create your account and verify your email. Then build your profile, upload a CV if you wish, and confirm any suggestion. <b style={{ color: 'var(--brand-600)' }}>All of that can be finished later.</b></p>
              <p className="small" style={{ marginTop: 10, fontWeight: 700, color: 'var(--brand-600)' }}>Start employee registration →</p>
            </Link>
            <Link className="card hover" style={{ textDecoration: 'none', padding: 20 }} to="/register/employer">
              <span className="minia" style={{ width: 46, height: 46, borderRadius: 14, background: 'var(--brand-600)', color: 'var(--surface-0)' }}><Briefcase className="ic" aria-hidden="true" /></span>
              <h4 style={{ margin: '12px 0 6px' }}>I am an Employer</h4>
              <p className="small mut">Create your account, verify your email, then add company basics. <b style={{ color: 'var(--brand-600)' }}>Pay only for profiles you purchase.</b></p>
              <p className="small" style={{ marginTop: 10, fontWeight: 700, color: 'var(--brand-600)' }}>Start employer registration →</p>
            </Link>
          </div>
          <div className="div"></div>
          <p className="small" style={{ textAlign: 'center' }}>Already have an account? <Link to="/login" style={{ fontWeight: 700 }}>Log in</Link></p>
        </div>
    </section>
  )
}
