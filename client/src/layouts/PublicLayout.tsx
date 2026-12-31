import type { ReactNode } from 'react'
import { Link, Outlet } from 'react-router-dom'

export interface PublicLayoutProps {
  children?: ReactNode
  /** Full-bleed content (Landing): no .pubwrap padding column. */
  fluid?: boolean
}

export function PublicLayout({ children, fluid }: PublicLayoutProps) {
  const content = children ?? <Outlet />
  return (
    <>
      <header className="pubnav">
        <div className="pubnav-in">
          <Link to="/" className="logo" style={{ color: 'var(--ink-900)' }} aria-label="Twodots home">
            <span className="logo-mark" aria-hidden="true">2</span>
            Twodots
          </Link>
          <nav aria-label="Primary">
            <Link to="/login?next=%2Femployer%2Fsearch">Find candidates</Link>
            <Link to="/#why">Why Twodots</Link>
            <Link to="/login?next=%2Ftickets%2Fmine">Support</Link>
          </nav>
          <div className="pubnav-acts">
            <Link to="/login" className="btn sec sm">
              Log in
            </Link>
            <Link to="/register/employer" className="btn pri sm">
              Create account
            </Link>
          </div>
        </div>
      </header>
      {fluid ? <div className="fulllanding">{content}</div> : <div className="pubwrap">{content}</div>}
      <footer className="pubwrap" style={{ paddingTop: 8, paddingBottom: 24 }}>
        <p className="small mut">
          © Twodots · <Link to="/terms">Terms</Link> · <Link to="/privacy">Privacy</Link>
        </p>
      </footer>
    </>
  )
}

export default PublicLayout
