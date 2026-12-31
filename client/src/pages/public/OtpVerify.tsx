import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { z } from 'zod'
import { useAuth } from '../../lib/auth/AuthContext'
import { firstFieldError, isApiError } from '../../lib/api/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { OtpInput } from '../../components/ui/OtpInput'
import {
  authFlow,
  isNetworkError,
  parsePurpose,
  sanitizeNext,
  settingsPath,
  throttleMessage,
  zodFieldErrors,
} from './_authFlow'

const OtpVerifySchema = z.object({
  email: z.string().trim().email('Enter a valid email address'),
  otp: z.string().regex(/^\d{6}$/, 'Enter the 6-digit code from your email'),
})

const GENERIC_CODE_ERROR = 'That code is incorrect or has expired. Please try again.'

export default function OtpVerify() {
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const auth = useAuth()

  const purpose = parsePurpose(searchParams.get('purpose'))
  const emailFromParam = searchParams.get('email') ?? ''
  const [email, setEmail] = useState(emailFromParam)
  const [otp, setOtp] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const notice = (location.state as { notice?: string } | null)?.notice
  const showEmailField = !emailFromParam

  const backLink =
    purpose === 'password_reset'
      ? { to: '/forgot-password', label: 'Back to forgot password' }
      : purpose === 'account_deletion'
        ? { to: settingsPath(auth.user?.role), label: 'Back to account settings' }
        : { to: '/register', label: 'Back to registration' }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = OtpVerifySchema.safeParse({ email, otp })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    const verifiedEmail = parsed.data.email.trim()
    setLoading(true)
    try {
      await authFlow.otpVerify({ email: verifiedEmail, otp: parsed.data.otp, purpose })

      if (purpose === 'registration') {
        navigate('/login', {
          replace: true,
          state: { notice: 'Email verified. Please sign in.' },
        })
      } else if (purpose === 'password_reset') {
        navigate(`/reset-password?email=${encodeURIComponent(verifiedEmail)}`, {
          replace: true,
          state: { notice: 'Code verified. Choose a new password to finish resetting.' },
        })
      } else {
        const next = sanitizeNext(searchParams.get('next'))
        navigate(next ?? settingsPath(auth.user?.role), {
          replace: true,
          state: { notice: 'Verification confirmed. Your account request has been recorded.' },
        })
      }
    } catch (err) {
      const throttled = throttleMessage(err)
      if (throttled) {
        setFormError(throttled)
      } else if (isNetworkError(err)) {
        setFormError('Unable to reach the server. Check your connection and try again.')
      } else if (isApiError(err)) {
        const emailError = firstFieldError(err, 'email')
        if (emailError) {
          setFieldErrors({ email: emailError })
        } else {
          setFormError(GENERIC_CODE_ERROR)
        }
      } else {
        setFormError(GENERIC_CODE_ERROR)
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h1>Verify your code</h1>
      <p className="mut small" style={{ marginBottom: 18 }}>
        Enter the 6-digit code sent to your email to continue.
      </p>

      {notice ? (
        <div className="alert a-info" role="status" style={{ marginBottom: 16 }}>
          <span>{notice}</span>
        </div>
      ) : null}

      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <span>{formError}</span>
        </div>
      ) : null}

      <form noValidate onSubmit={onSubmit}>
        {showEmailField ? (
          <div className="field">
            <Label htmlFor="otp-email">
              Email <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="otp-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              error={fieldErrors.email}
              aria-invalid={fieldErrors.email ? true : undefined}
              disabled={loading}
            />
          </div>
        ) : (
          <p className="small mut" style={{ marginBottom: 16 }}>
            Code sent to <b>{emailFromParam}</b>
          </p>
        )}

        <div className="field">
          <Label htmlFor="otp-code">
            Verification code <span className="req" aria-hidden="true">*</span>
          </Label>
          <OtpInput id="otp-code" value={otp} onChange={setOtp} disabled={loading} />
          {fieldErrors.otp ? (
            <span className="err" id="otp-code-error" role="alert" style={{ display: 'block' }}>
              {fieldErrors.otp}
            </span>
          ) : null}
        </div>

        <Button type="submit" variant="primary" loading={loading} disabled={loading} className="w">
          {loading ? 'Verifying…' : 'Verify code'}
        </Button>
      </form>

      <p className="small mut" style={{ marginTop: 16 }}>
        Check your inbox — codes expire shortly. If needed, request a new code from the previous
        step.
      </p>
      <p className="small" style={{ marginTop: 8 }}>
        <Link to={backLink.to}>{backLink.label}</Link>
      </p>
    </div>
  )
}
