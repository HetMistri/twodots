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

const SubadminInviteAcceptSchema = z
  .object({
    email: z.string().trim().email('Enter a valid email address'),
    otp: z.string().regex(/^\d{6}$/, 'Enter the 6-digit code from your invitation email'),
    full_name: z.string().trim(),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    password2: z.string().min(1, 'Please confirm your password'),
  })
  .refine((d) => d.password === d.password2, {
    message: 'Passwords do not match',
    path: ['password2'],
  })

const GENERIC_INVITE_ERROR =
  'That code is incorrect or has expired, or this invitation is no longer valid. Please try again.'

export default function SubadminInviteAccept() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [email, setEmail] = useState(searchParams.get('email') ?? '')
  const [otp, setOtp] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = SubadminInviteAcceptSchema.safeParse({
      email,
      otp,
      full_name: fullName,
      password,
      password2,
    })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    const trimmedName = parsed.data.full_name.trim()
    setLoading(true)
    try {
      await authFlow.inviteVerify({
        email: parsed.data.email.trim(),
        otp: parsed.data.otp,
        password: parsed.data.password,
        password2: parsed.data.password2,
        ...(trimmedName ? { full_name: trimmedName } : {}),
      })
      navigate('/login', {
        replace: true,
        state: { notice: 'Account created. Please sign in.' },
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
        for (const field of ['email', 'full_name', 'password', 'password2']) {
          const msg = firstFieldError(err, field)
          if (msg) mapped[field] = msg
        }
        if (firstFieldError(err, 'otp') || err.status === 400) {
          mapped.otp = GENERIC_INVITE_ERROR
        }
        if (Object.keys(mapped).length > 0) {
          setFieldErrors(mapped)
        } else {
          setFormError(GENERIC_INVITE_ERROR)
        }
      } else {
        setFormError(GENERIC_INVITE_ERROR)
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h1>Accept subadmin invitation</h1>
      <p className="mut small" style={{ marginBottom: 18 }}>
        Enter the code from your invitation email and set a password to activate your account.
      </p>

      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <span>{formError}</span>
        </div>
      ) : null}

      <form noValidate onSubmit={onSubmit}>
        <div className="field">
          <Label htmlFor="invite-email">
            Email <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="invite-email"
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
          <Label htmlFor="invite-otp">
            Invitation code <span className="req" aria-hidden="true">*</span>
          </Label>
          <OtpInput id="invite-otp" value={otp} onChange={setOtp} disabled={loading} />
          {fieldErrors.otp ? (
            <span className="err" id="invite-otp-error" role="alert" style={{ display: 'block' }}>
              {fieldErrors.otp}
            </span>
          ) : null}
        </div>

        <div className="field">
          <Label htmlFor="invite-full-name">Full name <span className="mut">(optional)</span></Label>
          <Input
            id="invite-full-name"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            error={fieldErrors.full_name}
            aria-invalid={fieldErrors.full_name ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="frow">
          <div className="field">
            <Label htmlFor="invite-password">
              Password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="invite-password"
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
            <Label htmlFor="invite-password2">
              Confirm password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="invite-password2"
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
          {loading ? 'Creating account…' : 'Create account'}
        </Button>
      </form>

      <p className="small mut" style={{ marginTop: 16 }}>
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </div>
  )
}
