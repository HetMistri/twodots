import { Link } from 'react-router-dom'
import { CircleHelp } from 'lucide-react'
import { useAuth } from '../../lib/auth/AuthContext'
import { LockedBlock, PageHead } from './shared'

export interface UnavailableAdminProps {
  title: string
  permission: string
  scope: string
  destinationNote: string
}

export function UnavailableAdmin({ title, permission, scope, destinationNote }: UnavailableAdminProps) {
  const auth = useAuth()
  const canView = auth.can(permission)

  return (
    <div className="page">
      <PageHead title={title} sub={scope} />
      {!canView ? <LockedBlock perm={permission} /> : (
        <section className="empty card" aria-labelledby="admin-endpoint-unavailable">
          <CircleHelp className="ic lg" aria-hidden="true" />
          <h2 id="admin-endpoint-unavailable" style={{ marginTop: 10 }}>This admin view is not available yet</h2>
          <p className="small" style={{ marginTop: 8 }}>{title} data is not available through the current admin API.</p>
          <p className="small" style={{ marginTop: 8 }}>{destinationNote}</p>
          <Link className="btn pri" to="/admin" style={{ marginTop: 16 }}>Go to admin dashboard</Link>
        </section>
      )}
    </div>
  )
}
