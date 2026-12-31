import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, BadgeCheck, Building2, EyeOff, Lock, Search, ShieldCheck, UserRound } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'

export default function Landing() {
  const navigate = useNavigate()
  const [keyword, setKeyword] = useState('')

  const onSearch = (e: FormEvent) => {
    e.preventDefault()
    const trimmed = keyword.trim()
    navigate(trimmed ? `/employer/search?keyword=${encodeURIComponent(trimmed)}` : '/employer/search')
  }

  return (
    <>
      <section className="lhero">
        <span className="badge b-info" style={{ marginBottom: 18 }}>
          <ShieldCheck className="ic sm" aria-hidden="true" />
          Verified purchases · Private CVs · Razorpay
        </span>
        <h1>Discover candidates worth your shortlist</h1>
        <p>
          Twodots helps employers find employee-confirmed profiles through privacy-safe previews —
          and pay only for the access they choose, verified securely on the backend.
        </p>

        <form className="lsearch" noValidate onSubmit={onSearch} role="search">
          <Input
            type="search"
            aria-label="Search candidates by keyword"
            placeholder="Search by role, skill, or keyword…"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
          />
          <Button type="submit" variant="primary">
            <Search className="ic sm" aria-hidden="true" />
            Search candidates
          </Button>
        </form>
        <p className="small" style={{ marginTop: 12, color: 'var(--brand-100)' }}>
          Searching is available to signed-in employers. You will be asked to sign in first if
          needed.
        </p>
      </section>

      <section id="why" aria-label="Why Twodots" style={{ marginTop: 28 }}>
        <div className="grid g3">
          <div className="card">
            <h3>
              <Lock className="ic sm" aria-hidden="true" /> Backend-verified payments
            </h3>
            <p className="small mut">
              Every purchase is created and verified server-side through Razorpay checkout. Access
              is granted only after the backend confirms a successful payment.
            </p>
          </div>
          <div className="card">
            <h3>
              <EyeOff className="ic sm" aria-hidden="true" /> Preview-safe discovery
            </h3>
            <p className="small mut">
              Employers browse privacy-safe previews first. Protected profile details and CVs stay
              locked until a valid purchase entitlement exists.
            </p>
          </div>
          <div className="card">
            <h3>
              <BadgeCheck className="ic sm" aria-hidden="true" /> Employee-confirmed profiles
            </h3>
            <p className="small mut">
              CV details are extracted as suggestions only. Employees review, correct, and confirm
              their information before it can be discovered.
            </p>
          </div>
        </div>
      </section>

      <section aria-label="Who Twodots is for" style={{ marginTop: 28 }}>
        <div className="grid g3">
          <div className="card hover">
            <h3>
              <Building2 className="ic sm" aria-hidden="true" /> For employers
            </h3>
            <p className="small mut">
              Register directly, search with filters, add candidates to your cart, and check out
              securely when you are ready to unlock a profile.
            </p>
            <p style={{ marginTop: 14 }}>
              <Link className="btn pri" to="/register/employer">
                Register as an employer <ArrowRight className="ic sm" aria-hidden="true" />
              </Link>
            </p>
          </div>

          <div className="card hover">
            <h3>
              <UserRound className="ic sm" aria-hidden="true" /> For employees
            </h3>
            <p className="small mut">
              Build your professional profile, upload your CV, and stay in control: nothing extracted
              from your CV becomes your profile until you confirm it.
            </p>
            <p style={{ marginTop: 14 }}>
              <Link className="btn pri" to="/register/employee">
                Create your profile <ArrowRight className="ic sm" aria-hidden="true" />
              </Link>
            </p>
          </div>

          <div className="card hover">
            <h3>
              <ShieldCheck className="ic sm" aria-hidden="true" /> Trusted by design
            </h3>
            <p className="small mut">
              Private CVs, permission-scoped administration, and audited access keep candidate data
              protected at every step of the journey.
            </p>
            <p style={{ marginTop: 14 }}>
              <Link className="btn sec" to="/login">
                Sign in <ArrowRight className="ic sm" aria-hidden="true" />
              </Link>
            </p>
          </div>
        </div>
      </section>

      <section aria-label="Live categories" style={{ marginTop: 28, marginBottom: 32 }}>
        <div className="card" style={{ textAlign: 'center', padding: '36px 24px' }}>
          <h2 style={{ marginBottom: 8 }}>Browse categories and prices</h2>
          <p className="mut small" style={{ maxWidth: '52ch', margin: '0 auto 18px' }}>
            Sign in to browse live categories and prices.
          </p>
          <Link className="btn pri" to="/login">
            Sign in to browse <ArrowRight className="ic sm" aria-hidden="true" />
          </Link>
        </div>
      </section>
    </>
  )
}
