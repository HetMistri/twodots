import { Link } from 'react-router-dom'

export default function SessionExpired() {
  return (
    <div className="card" style={{ maxWidth: 640, margin: '48px auto', textAlign: 'center' }}>
      <div className="alert a-info" role="status" style={{ textAlign: 'left', marginBottom: 20 }}>
        <span>
          <b>Session ended.</b> For your security, you have been signed out.
        </span>
      </div>
      <h1 style={{ marginBottom: 10 }}>Your session has ended</h1>
      <p className="mut" style={{ marginBottom: 22 }}>
        Your session has ended and you have been signed out. Please sign in again to continue where
        you left off.
      </p>
      <Link className="btn pri" to="/login">
        Sign in again
      </Link>
    </div>
  )
}
