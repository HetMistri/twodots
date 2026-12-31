import { Link } from 'react-router-dom'
import { PageHead } from './shared'

export default function Purchases() {
  return (
    <div className="page">
      <PageHead title="Purchases" sub="Purchase entitlements administration" />
      <div className="empty card">
        <span className="eic" aria-hidden="true">∅</span>
        <h3>This admin view is not available yet</h3>
        <p className="small" style={{ marginTop: 8 }}>
          Twodots has no admin endpoint for purchases, so staff cannot list entitlements here yet. Nothing is
          hidden — the backend simply has no purchases-list API for administrators.
        </p>
        <p className="small" style={{ marginTop: 8 }}>
          Employers can see their own purchases in their employer account. The admin dashboard shows the total
          entitlement count.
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
