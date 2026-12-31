import { Check, Lock } from 'lucide-react'
import { useAuth } from '../../lib/auth/AuthContext'
import { SUPERADMIN_ONLY_PERMISSIONS } from '../../lib/auth/nav-builder'
import { PageHead, PERMISSION_CATALOGUE, prettifyCodename } from './shared'

export default function Access() {
  const auth = useAuth()
  const isSuperadmin = auth.hasRole('superadmin')
  // /auth/me can still contain legacy grants. Display the role-enforced
  // effective set so a Subadmin is not told they can use Superadmin-only APIs.
  const granted = new Set(auth.permissions.filter((permission) => !SUPERADMIN_ONLY_PERMISSIONS.has(permission)))
  const grantedPermissions = isSuperadmin ? PERMISSION_CATALOGUE : PERMISSION_CATALOGUE.filter((permission) => granted.has(permission))
  const missingPermissions = isSuperadmin ? [] : PERMISSION_CATALOGUE.filter((permission) => !granted.has(permission))

  return (
    <div className="page">
      <PageHead title="Your access" sub="Permissions active for your signed-in account." />
      <section className="card" style={{ marginBottom: 16 }}>
        <h2>{auth.user?.full_name || auth.user?.email || 'Signed-in account'}</h2>
        <p className="small mut" style={{ marginTop: 6 }}>Role: {prettifyCodename(auth.user?.role ?? 'unknown')}</p>
        {isSuperadmin ? <p className="small" style={{ marginTop: 10 }}>Superadmins have all assignable permissions.</p> : null}
      </section>
      <div className="grid g2" style={{ alignItems: 'start' }}>
        <section className="card" aria-labelledby="access-granted-heading">
          <h2 id="access-granted-heading">Granted</h2>
          {grantedPermissions.length === 0 ? <p className="small mut" style={{ marginTop: 10 }}>No additional permissions are assigned.</p> : (
            <ul className="stack" style={{ marginTop: 12, gap: 10, listStyle: 'none', padding: 0 }}>
              {grantedPermissions.map((permission) => (
                <li className="row" key={permission}>
                  <Check className="ic sm" aria-hidden="true" />
                  <span><b>{prettifyCodename(permission)}</b> <span className="pcode">{permission}</span></span>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="card" aria-labelledby="access-not-granted-heading">
          <h2 id="access-not-granted-heading">Not granted</h2>
          {missingPermissions.length === 0 ? <p className="small mut" style={{ marginTop: 10 }}>None.</p> : (
            <ul className="stack" style={{ marginTop: 12, gap: 10, listStyle: 'none', padding: 0 }}>
              {missingPermissions.map((permission) => (
                <li className="row" key={permission}>
                  <Lock className="ic sm" aria-hidden="true" />
                  <span><b>{prettifyCodename(permission)}</b> <span className="pcode">{permission}</span></span>
                </li>
              ))}
            </ul>
          )}
          {!isSuperadmin ? <p className="small mut" style={{ marginTop: 14 }}>Ask a superadmin to change your permission groups.</p> : null}
        </section>
      </div>
    </div>
  )
}
