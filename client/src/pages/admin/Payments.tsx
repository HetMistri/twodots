import { Link } from 'react-router-dom'
import { PageHead } from './shared'

export default function Payments() {
  return (
    <div className="page">
      <PageHead title="Payments" sub="Payment-level administration" />
      <div className="empty card">
        <span className="eic" aria-hidden="true">∅</span>
        <h3>This admin view is not available yet</h3>
        <p className="small" style={{ marginTop: 8 }}>
          Twodots has no admin endpoint for payments, so staff cannot list or inspect payments here yet. Nothing
          is hidden — the backend simply has no payments-list API for administrators.
        </p>
        <p className="small" style={{ marginTop: 8 }}>
          Employers can see their own payments in their employer account. Platform payment totals and status
          counts are available on the admin dashboard.
        </p>
        <div className="row" style={{ justifyContent: 'center', marginTop: 16 }}>
          <Link className="btn pri" to="/admin">
            Go to admin dashboard
          </Link>
        </div>
      </div>
    </div>
  )
}
