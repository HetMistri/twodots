import { Link } from 'react-router-dom'
import { PageHead } from './shared'

export default function Downloads() {
  return (
    <div className="page">
      <PageHead title="Downloads" sub="CV download administration" />
      <div className="empty card">
        <span className="eic" aria-hidden="true">∅</span>
        <h3>This admin view is not available yet</h3>
        <p className="small" style={{ marginTop: 8 }}>
          Twodots has no admin endpoint for downloads, so staff cannot review CV download history here yet.
          Nothing is hidden — the backend simply has no downloads-list API for administrators.
        </p>
        <p className="small" style={{ marginTop: 8 }}>
          Employers can see their own downloads in their employer account. Platform totals are available on the
          admin dashboard.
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
