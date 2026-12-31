import { Home, LogIn } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <main className="authwrap" style={{ paddingTop: 56 }}>
      <div className="empty card">
        <p style={{ fontFamily: 'var(--fh)', fontSize: 52, fontWeight: 700, color: 'var(--brand-600)', lineHeight: 1 }}>
          404
        </p>
        <h1 style={{ fontSize: 24, marginTop: 10 }}>This page doesn't exist</h1>
        <p className="small mut" style={{ margin: '10px auto 20px', maxWidth: '44ch' }}>
          The link may be old, or the page may have moved. Nothing was changed by visiting it.
        </p>
        <div className="row" style={{ justifyContent: 'center' }}>
          <Link className="btn pri" to="/">
            <Home className="ic sm" /> Go to home
          </Link>
          <Link className="btn sec" to="/login">
            <LogIn className="ic sm" /> Log in
          </Link>
        </div>
      </div>
    </main>
  )
}
