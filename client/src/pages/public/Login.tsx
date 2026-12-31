import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { KeyRound, Lock, AlertCircle } from 'lucide-react'
import { LoginSchema } from '../../features/auth/schemas'
import { useAuth } from '../../lib/auth/AuthContext'
import { errorMessage, firstFieldError, isApiError } from '../../lib/api/errors'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState } from '../../components/ui/StateViews'
import {
  authFlow,
  isNetworkError,
  roleHome,
  sanitizeNext,
  throttleMessage,
  zodFieldErrors,
} from './_authFlow'

const GENERIC_CREDENTIAL_ERROR = 'Invalid email or password. Please try again.'

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const auth = useAuth()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const notice = (location.state as { notice?: string } | null)?.notice
  const next = sanitizeNext(searchParams.get('next'))

  if (auth.status === 'loading') {
    return <div className="card auth-card" id="pub-login"><LoadingState label="Checking your session…" /></div>
  }

  if (auth.status === 'authenticated' && auth.user) {
    return <Navigate to={next ?? roleHome(auth.user.role)} replace />
  }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = LoginSchema.safeParse({ email: email.trim(), password })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    setLoading(true)
    try {
      const data = await authFlow.login({ email: parsed.data.email.trim(), password: parsed.data.password })
      auth.login(data)
      navigate(next ?? roleHome(data.user.role), { replace: true })
    } catch (err) {
      const throttled = throttleMessage(err)
      if (throttled) {
        setFormError(throttled)
      } else if (isNetworkError(err)) {
        setFormError('Unable to reach the server. Check your connection and try again.')
      } else if (isApiError(err) && (err.status === 400 || err.status === 401 || err.status === 403)) {
        const emailError = firstFieldError(err, 'email')
        const passwordError = firstFieldError(err, 'password')
        if (emailError || passwordError) {
          setFieldErrors((prev) => ({
            ...prev,
            ...(emailError ? { email: emailError } : {}),
            ...(passwordError ? { password: passwordError } : {}),
          }))
        } else {
          // Enumeration-safe: identical copy for every credential failure.
          setFormError(GENERIC_CREDENTIAL_ERROR)
        }
      } else if (isApiError(err)) {
        setFormError(errorMessage(err))
      } else {
        setFormError(GENERIC_CREDENTIAL_ERROR)
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="auth-card" aria-labelledby="login-title">
        <div className="authbackrow">
          <Link to="/" className="small" style={{ fontWeight: 700, textDecoration: 'none' }}>
            ← Back to home
          </Link>
        </div>
        <div className="card" id="pub-login">
          <div className="spread">
            <div>
              <h1 id="login-title">Welcome back</h1>
            </div>
            <KeyRound className="ic lg" style={{ color: 'var(--brand-600)' }} />
          </div>
          {notice ? (
            <div className="alert a-info" role="status" style={{ marginBottom: 16 }}>
              <Lock className="ic" />
              <p className="small">
                <b>Your session expired.</b> Log in again to continue — you will return to where you were. Only work saved on the server is kept.
              </p>
            </div>
          ) : null}
          <form noValidate onSubmit={onSubmit}>
            <div className="field">
              <Label htmlFor="login-email">
                Email address <span className="req">*</span>
              </Label>
              <Input
                id="login-email"
                className="inp"
                type="email"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                error={fieldErrors.email}
                aria-invalid={fieldErrors.email ? true : undefined}
                disabled={loading}
              />
            </div>

            <div className="field">
              <Label htmlFor="login-password">
                Password <span className="req">*</span>
              </Label>
              <Input
                id="login-password"
                className="inp"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                error={fieldErrors.password}
                aria-invalid={fieldErrors.password ? true : undefined}
                disabled={loading}
              />
            </div>

            <div className="spread" style={{ marginBottom: 16 }}>
              <label className="chk">
                <input type="checkbox" defaultChecked /> Remember me on this device
              </label>
              <Link to="/forgot-password" className="small" style={{ fontWeight: 600 }}>
                Forgot password?
              </Link>
            </div>

            {formError ? (
              <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
                <AlertCircle className="ic" />
                <p className="small">
                  <b>{formError}</b>
                </p>
              </div>
            ) : null}

            <button className="btn pri w" type="submit" disabled={loading} aria-busy={loading}>
              {loading ? 'Logging in…' : 'Log in securely'}
            </button>
          </form>
          <div className="div" />
          <p className="small" style={{ textAlign: 'center' }}>
            New to Twodots?{' '}
            <Link to="/register" style={{ fontWeight: 700 }}>
              Create an account
            </Link>
          </p>
        </div>
    </section>
  )
}
