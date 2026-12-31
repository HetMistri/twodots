import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { z } from 'zod'
import { firstFieldError, isApiError } from '../../lib/api/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { OtpInput } from '../../components/ui/OtpInput'
import {
  authFlow,
  isNetworkError,
  throttleMessage,
  zodFieldErrors,
} from './_authFlow'

const ResetPasswordFormSchema = z
  .object({
    email: z.string().trim().email('Enter a valid email address'),
    otp: z.string().regex(/^\d{6}$/, 'Enter the 6-digit code from your email'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    password2: z.string().min(1, 'Please confirm your password'),
  })
  .refine((d) => d.password === d.password2, {
    message: 'Passwords do not match',
    path: ['password2'],
  })

const GENERIC_OTP_ERROR = 'That code is incorrect or has expired. Please try again.'

export default function ResetPassword() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [email, setEmail] = useState(searchParams.get('email') ?? '')
  const [otp, setOtp] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = ResetPasswordFormSchema.safeParse({ email, otp, password, password2 })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    setLoading(true)
    try {
      await authFlow.passwordResetConfirm({
        email: parsed.data.email.trim(),
        otp: parsed.data.otp,
        password: parsed.data.password,
        password2: parsed.data.password2,
      })
      navigate('/login', {
        replace: true,
        state: { notice: 'Password has been reset. Please sign in.' },
      })
    } catch (err) {
      const throttled = throttleMessage(err)
      if (throttled) {
        setFormError(throttled)
        return
      }
      if (isNetworkError(err)) {
        setFormError('Unable to reach the server. Check your connection and try again.')
        return
      }
      if (isApiError(err)) {
        const mapped: Record<string, string> = {}
        for (const field of ['email', 'password', 'password2']) {
          const msg = firstFieldError(err, field)
          if (msg) mapped[field] = msg
        }
        // OTP failures stay generic and never reveal account/code state.
        if (firstFieldError(err, 'otp') || err.status === 400) {
          mapped.otp = GENERIC_OTP_ERROR
        }
        if (Object.keys(mapped).length > 0) {
          setFieldErrors(mapped)
        } else {
          setFormError(GENERIC_OTP_ERROR)
        }
      } else {
        setFormError(GENERIC_OTP_ERROR)
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h1>Reset password</h1>
      <p className="mut small" style={{ marginBottom: 18 }}>
        Enter the code from your email and choose a new password.
      </p>

      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <span>{formError}</span>
        </div>
      ) : null}

      <form noValidate onSubmit={onSubmit}>
        <div className="field">
          <Label htmlFor="reset-email">
            Email <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="reset-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={fieldErrors.email}
            aria-invalid={fieldErrors.email ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="field">
          <Label htmlFor="reset-otp">
            Verification code <span className="req" aria-hidden="true">*</span>
          </Label>
          <OtpInput id="reset-otp" value={otp} onChange={setOtp} disabled={loading} />
          {fieldErrors.otp ? (
            <span className="err" id="reset-otp-error" role="alert" style={{ display: 'block' }}>
              {fieldErrors.otp}
            </span>
          ) : null}
        </div>

        <div className="frow">
          <div className="field">
            <Label htmlFor="reset-password">
              New password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="reset-password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={fieldErrors.password}
              aria-invalid={fieldErrors.password ? true : undefined}
              disabled={loading}
            />
          </div>
          <div className="field">
            <Label htmlFor="reset-password2">
              Confirm new password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="reset-password2"
              type="password"
              autoComplete="new-password"
              value={password2}
              onChange={(e) => setPassword2(e.target.value)}
              error={fieldErrors.password2}
              aria-invalid={fieldErrors.password2 ? true : undefined}
              disabled={loading}
            />
          </div>
        </div>

        <Button type="submit" variant="primary" loading={loading} disabled={loading} className="w">
          {loading ? 'Resetting…' : 'Reset password'}
        </Button>
      </form>

      <p className="small mut" style={{ marginTop: 16 }}>
        Need a new code? <Link to="/forgot-password">Request one from the previous step</Link>
      </p>
      <p className="small mut">
        <Link to="/login">Back to sign in</Link>
      </p>
    </div>
  )
}
