import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { errorMessage, firstFieldError } from '../../lib/api/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { authFlow, isNetworkError, throttleMessage, zodFieldErrors } from './_authFlow'

const EmployeeRegisterSchema = z
  .object({
    full_name: z.string().trim().min(1, 'Full name is required'),
    email: z.string().trim().email('Enter a valid email address'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    password2: z.string().min(1, 'Please confirm your password'),
    accept_terms: z.literal(true, { error: 'You must accept the terms to continue' }),
    headline: z.string().trim(),
    city: z.string().trim(),
    phone: z.string().trim(),
  })
  .refine((d) => d.password === d.password2, {
    message: 'Passwords do not match',
    path: ['password2'],
  })

const SERVER_FIELD_ALIASES: Record<string, string> = {
  terms: 'accept_terms',
}

export default function EmployeeRegister() {
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [acceptTerms, setAcceptTerms] = useState(false)
  const [headline, setHeadline] = useState('')
  const [city, setCity] = useState('')
  const [phone, setPhone] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = EmployeeRegisterSchema.safeParse({
      full_name: fullName,
      email,
      password,
      password2,
      accept_terms: acceptTerms,
      headline,
      city,
      phone,
    })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    const payload = {
      full_name: parsed.data.full_name.trim(),
      email: parsed.data.email.trim(),
      password: parsed.data.password,
      password2: parsed.data.password2,
      accept_terms: parsed.data.accept_terms,
      headline: parsed.data.headline.trim(),
      city: parsed.data.city.trim(),
      phone: parsed.data.phone.trim(),
    }

    setLoading(true)
    try {
      await authFlow.registerEmployee(payload)
      navigate(`/otp-verify?purpose=registration&email=${encodeURIComponent(payload.email)}`, {
        state: {
          notice:
            'If an account exists for this email, a verification code is on its way. Check your inbox to continue.',
        },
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
      const mapped: Record<string, string> = {}
      for (const serverField of ['full_name', 'email', 'password', 'password2', 'accept_terms', 'terms', 'headline', 'city', 'phone']) {
        const msg = firstFieldError(err, serverField)
        if (msg) mapped[SERVER_FIELD_ALIASES[serverField] ?? serverField] = msg
      }
      if (Object.keys(mapped).length > 0) {
        setFieldErrors(mapped)
      } else {
        setFormError(errorMessage(err))
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h1>Create employee account</h1>
      <p className="mut small" style={{ marginBottom: 18 }}>
        You will review and confirm your profile before it can be discovered by employers.
      </p>

      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <span>{formError}</span>
        </div>
      ) : null}

      <form noValidate onSubmit={onSubmit}>
        <div className="field">
          <Label htmlFor="emp-full-name">
            Full name <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="emp-full-name"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            error={fieldErrors.full_name}
            aria-invalid={fieldErrors.full_name ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="field">
          <Label htmlFor="emp-email">
            Email <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="emp-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={fieldErrors.email}
            aria-invalid={fieldErrors.email ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="frow">
          <div className="field">
            <Label htmlFor="emp-password">
              Password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="emp-password"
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
            <Label htmlFor="emp-password2">
              Confirm password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="emp-password2"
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

        <div className="field">
          <Label htmlFor="emp-headline">Headline <span className="mut">(optional)</span></Label>
          <Input
            id="emp-headline"
            type="text"
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            error={fieldErrors.headline}
            aria-invalid={fieldErrors.headline ? true : undefined}
            disabled={loading}
            placeholder="e.g. Frontend developer"
          />
        </div>

        <div className="frow">
          <div className="field">
            <Label htmlFor="emp-city">City <span className="mut">(optional)</span></Label>
            <Input
              id="emp-city"
              type="text"
              autoComplete="address-level2"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              error={fieldErrors.city}
              aria-invalid={fieldErrors.city ? true : undefined}
              disabled={loading}
            />
          </div>
          <div className="field">
            <Label htmlFor="emp-phone">Phone <span className="mut">(optional)</span></Label>
            <Input
              id="emp-phone"
              type="tel"
              autoComplete="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              error={fieldErrors.phone}
              aria-invalid={fieldErrors.phone ? true : undefined}
              disabled={loading}
            />
          </div>
        </div>

        <div className="field">
          <label className="chk" htmlFor="emp-accept-terms">
            <input
              id="emp-accept-terms"
              type="checkbox"
              checked={acceptTerms}
              onChange={(e) => setAcceptTerms(e.target.checked)}
              aria-invalid={fieldErrors.accept_terms ? true : undefined}
              aria-describedby={fieldErrors.accept_terms ? 'emp-accept-terms-error' : undefined}
              disabled={loading}
            />
            <span>
              I accept the <Link to="/terms">Terms of Service</Link> and{' '}
              <Link to="/privacy">Privacy Policy</Link>
              <span className="req" aria-hidden="true"> *</span>
            </span>
          </label>
          {fieldErrors.accept_terms ? (
            <span className="err" id="emp-accept-terms-error" role="alert">
              {fieldErrors.accept_terms}
            </span>
          ) : null}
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
