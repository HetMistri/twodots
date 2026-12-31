import type { ReactNode } from 'react'
import { Link, Outlet } from 'react-router-dom'
import { Check } from 'lucide-react'

export interface AuthLayoutProps {
  children?: ReactNode
  /** Overrides the whole branded side panel content. */
  side?: ReactNode
  heading?: string
}

const FEATURES = [
  'Privacy-safe previews',
  'Razorpay-secure payments',
  'You confirm every detail',
]

function DefaultSide({ heading }: { heading?: string }) {
  return (
    <>
      <Link to="/" className="logo" aria-label="Twodots home">
        <span className="logo-mark" aria-hidden="true">2</span>
        Twodots
      </Link>
      <h1>{heading ?? 'Your talent, verified.'}</h1>
      <div className="stack" style={{ gap: 12 }}>
        {FEATURES.map((f) => (
          <p className="feat" key={f}>
            <Check className="ic" aria-hidden="true" />
            {f}
          </p>
        ))}
      </div>
    </>
  )
}

export function AuthLayout({ children, side, heading }: AuthLayoutProps) {
  return (
    <div className="authsplit">
      <aside className="authside">{side ?? <DefaultSide heading={heading} />}</aside>
      <div className="authmain">
        <div className="authmoblogo">
          <Link to="/" className="logo" style={{ color: 'var(--ink-900)' }} aria-label="Twodots home">
            <span className="logo-mark" aria-hidden="true">2</span>
            Twodots
          </Link>
        </div>
        {children ?? <Outlet />}
      </div>
    </div>
  )
}

export default AuthLayout
