import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ForgotPasswordSchema } from '../../features/auth/schemas'
import { isApiError } from '../../lib/api/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { authFlow, isNetworkError, throttleMessage, zodFieldErrors } from './_authFlow'

const SUCCESS_COPY = 'If an account exists for this email, a reset code is on its way.'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [sent, setSent] = useState(false)
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = ForgotPasswordSchema.safeParse({ email: email.trim() })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    setLoading(true)
    try {
      await authFlow.passwordResetRequest({ email: parsed.data.email.trim() })
      setSent(true)
    } catch (err) {
      const throttled = throttleMessage(err)
      if (throttled) {
        // Throttling is shown distinctly; it reveals nothing about the account.
        setFormError(throttled)
      } else if (isNetworkError(err)) {
        setFormError('Unable to reach the server. Check your connection and try again.')
      } else if (isApiError(err)) {
        // Enumeration-safe: any server validation response gets the same success copy.
        setSent(true)
      } else {
        setFormError('Unable to reach the server. Check your connection and try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  if (sent) {
    return (
      <div className="card">
        <h1>Check your inbox</h1>
        <div className="alert a-ok" role="status" style={{ marginBottom: 18 }}>
          <span>{SUCCESS_COPY}</span>
        </div>
        <Link
          className="btn pri w"
          to={`/reset-password?email=${encodeURIComponent(email.trim())}`}
        >
          Continue to reset password
        </Link>
        <p className="small mut" style={{ marginTop: 16 }}>
          <Link to="/login">Back to sign in</Link>
        </p>
      </div>
    )
  }

  return (
    <div className="card">
      <h1>Forgot password</h1>
      <p className="mut small" style={{ marginBottom: 18 }}>
        Enter your account email and we will send you a reset code.
      </p>

      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <span>{formError}</span>
        </div>
      ) : null}

      <form noValidate onSubmit={onSubmit}>
        <div className="field">
          <Label htmlFor="forgot-email">
            Email <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="forgot-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={fieldErrors.email}
            aria-invalid={fieldErrors.email ? true : undefined}
            disabled={loading}
          />
        </div>

        <Button type="submit" variant="primary" loading={loading} disabled={loading} className="w">
          {loading ? 'Sending…' : 'Send reset code'}
        </Button>
      </form>

      <p className="small mut" style={{ marginTop: 16 }}>
        Remembered it? <Link to="/login">Sign in</Link>
      </p>
    </div>
  )
}
