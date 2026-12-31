import { Link } from 'react-router-dom'
import { useAuth } from '../../lib/auth/AuthContext'
import { roleHome } from '../public/_authFlow'

export default function Forbidden() {
  const auth = useAuth()
  const authenticated = auth.status === 'authenticated' && auth.user !== null
  const home = roleHome(auth.user?.role)

  return (
    <div className="card" style={{ maxWidth: 640, margin: '48px auto', textAlign: 'center' }}>
      <div className="alert a-warn" role="alert" style={{ textAlign: 'left', marginBottom: 20 }}>
        <span>
          <b>Access denied.</b> You do not have permission to view this page.
        </span>
      </div>
      <p className="cap" style={{ marginBottom: 8 }}>
        Error 403
      </p>
      <h1 style={{ marginBottom: 10 }}>Forbidden</h1>
      <p className="mut" style={{ marginBottom: 22 }}>
        {authenticated
          ? 'Return to your home page, or sign in with an account that has the required access.'
          : 'Please sign in with an account that has the required access to continue.'}
      </p>
      <div style={{ display: 'flex', gap: 12, justifyContent: 'center', flexWrap: 'wrap' }}>
        {authenticated ? (
          <Link className="btn pri" to={home}>
            Go to your home page
          </Link>
        ) : (
          <Link className="btn pri" to="/login">
            Sign in
          </Link>
        )}
        <Link className="btn sec" to="/">
          Go to home
        </Link>
      </div>
    </div>
  )
}
